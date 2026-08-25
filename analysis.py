"""
Technical analysis module for Blomber Terminal Stock Analyser.
Computes common technical indicators from OHLCV DataFrames.
"""

import pandas as pd
import numpy as np


# ── Moving Averages ──────────────────────────────────────────────────────────

def sma(df: pd.DataFrame, column: str = "Close", window: int = 20) -> pd.Series:
    """Simple Moving Average."""
    return df[column].rolling(window=window).mean()


def ema(df: pd.DataFrame, column: str = "Close", span: int = 20) -> pd.Series:
    """Exponential Moving Average."""
    return df[column].ewm(span=span, adjust=False).mean()


# ── Momentum / Oscillators ───────────────────────────────────────────────────

def rsi(df: pd.DataFrame, column: str = "Close", period: int = 14) -> pd.Series:
    """Relative Strength Index (Wilder's smoothing)."""
    delta = df[column].diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()

    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def macd(
    df: pd.DataFrame,
    column: str = "Close",
    fast: int = 12,
    slow: int = 26,
    signal: int = 9,
) -> pd.DataFrame:
    """MACD line, Signal line, and Histogram."""
    ema_fast = df[column].ewm(span=fast, adjust=False).mean()
    ema_slow = df[column].ewm(span=slow, adjust=False).mean()
    macd_line = ema_fast - ema_slow
    signal_line = macd_line.ewm(span=signal, adjust=False).mean()
    histogram = macd_line - signal_line
    return pd.DataFrame(
        {"MACD": macd_line, "Signal": signal_line, "Histogram": histogram}
    )


def stochastic_oscillator(
    df: pd.DataFrame, k_period: int = 14, d_period: int = 3
) -> pd.DataFrame:
    """Stochastic Oscillator (%K and %D)."""
    low_min = df["Low"].rolling(window=k_period).min()
    high_max = df["High"].rolling(window=k_period).max()
    k = 100 * (df["Close"] - low_min) / (high_max - low_min)
    d = k.rolling(window=d_period).mean()
    return pd.DataFrame({"%K": k, "%D": d})


# ── Volatility ───────────────────────────────────────────────────────────────

def bollinger_bands(
    df: pd.DataFrame, column: str = "Close", window: int = 20, num_std: float = 2.0
) -> pd.DataFrame:
    """Bollinger Bands (upper, middle, lower)."""
    middle = df[column].rolling(window=window).mean()
    std = df[column].rolling(window=window).std()
    upper = middle + num_std * std
    lower = middle - num_std * std
    return pd.DataFrame({"Upper": upper, "Middle": middle, "Lower": lower})


def atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """Average True Range."""
    high_low = df["High"] - df["Low"]
    high_close = (df["High"] - df["Close"].shift()).abs()
    low_close = (df["Low"] - df["Close"].shift()).abs()
    true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    return true_range.rolling(window=period).mean()


# ── Volume ───────────────────────────────────────────────────────────────────

def vwap(df: pd.DataFrame) -> pd.Series:
    """Volume-Weighted Average Price (intraday approximation)."""
    typical_price = (df["High"] + df["Low"] + df["Close"]) / 3
    cum_vol = df["Volume"].cumsum()
    cum_tp_vol = (typical_price * df["Volume"]).cumsum()
    return cum_tp_vol / cum_vol


def obv(df: pd.DataFrame) -> pd.Series:
    """On-Balance Volume."""
    direction = np.sign(df["Close"].diff()).fillna(0)
    return (direction * df["Volume"]).cumsum()


# ── Summary ──────────────────────────────────────────────────────────────────

def compute_summary(df: pd.DataFrame) -> dict:
    """
    Compute a full suite of indicators and return a summary dict
    with the most recent values.
    """
    latest = df.iloc[-1]

    rsi_series = rsi(df)
    macd_df = macd(df)
    bb = bollinger_bands(df)
    stoch = stochastic_oscillator(df)
    atr_series = atr(df)
    obv_series = obv(df)

    sma_20 = sma(df, window=20)
    sma_50 = sma(df, window=50)
    ema_12 = ema(df, span=12)
    ema_26 = ema(df, span=26)

    def _safe(series, idx=-1):
        try:
            val = series.iloc[idx]
            return round(float(val), 4) if pd.notna(val) else None
        except (IndexError, TypeError):
            return None

    summary = {
        "close": round(float(latest["Close"]), 2),
        "open": round(float(latest["Open"]), 2),
        "high": round(float(latest["High"]), 2),
        "low": round(float(latest["Low"]), 2),
        "volume": int(latest["Volume"]),
        # Moving Averages
        "sma_20": _safe(sma_20),
        "sma_50": _safe(sma_50),
        "ema_12": _safe(ema_12),
        "ema_26": _safe(ema_26),
        # Momentum
        "rsi_14": _safe(rsi_series),
        "macd": _safe(macd_df["MACD"]),
        "macd_signal": _safe(macd_df["Signal"]),
        "macd_histogram": _safe(macd_df["Histogram"]),
        "stoch_k": _safe(stoch["%K"]),
        "stoch_d": _safe(stoch["%D"]),
        # Volatility
        "bb_upper": _safe(bb["Upper"]),
        "bb_middle": _safe(bb["Middle"]),
        "bb_lower": _safe(bb["Lower"]),
        "atr_14": _safe(atr_series),
        # Volume
        "obv": _safe(obv_series),
    }

    # Simple signal heuristic
    signals = []
    if summary["rsi_14"] is not None:
        if summary["rsi_14"] > 70:
            signals.append(("RSI", "OVERBOUGHT", "bearish"))
        elif summary["rsi_14"] < 30:
            signals.append(("RSI", "OVERSOLD", "bullish"))
        else:
            signals.append(("RSI", "NEUTRAL", "neutral"))

    if summary["macd"] is not None and summary["macd_signal"] is not None:
        if summary["macd"] > summary["macd_signal"]:
            signals.append(("MACD", "BULLISH CROSSOVER", "bullish"))
        else:
            signals.append(("MACD", "BEARISH CROSSOVER", "bearish"))

    if summary["close"] and summary["sma_20"]:
        if summary["close"] > summary["sma_20"]:
            signals.append(("SMA 20", "PRICE ABOVE", "bullish"))
        else:
            signals.append(("SMA 20", "PRICE BELOW", "bearish"))

    if summary["close"] and summary["sma_50"]:
        if summary["close"] > summary["sma_50"]:
            signals.append(("SMA 50", "PRICE ABOVE", "bullish"))
        else:
            signals.append(("SMA 50", "PRICE BELOW", "bearish"))

    if summary["close"] and summary["bb_upper"] and summary["bb_lower"]:
        if summary["close"] >= summary["bb_upper"]:
            signals.append(("Bollinger", "AT UPPER BAND", "bearish"))
        elif summary["close"] <= summary["bb_lower"]:
            signals.append(("Bollinger", "AT LOWER BAND", "bullish"))
        else:
            signals.append(("Bollinger", "WITHIN BANDS", "neutral"))

    summary["signals"] = signals
    return summary
