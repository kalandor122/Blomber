"""
Data fetching module for Blomber Terminal Stock Analyser.
Uses yfinance to retrieve stock market data from Yahoo Finance.
"""

import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta


def get_stock_info(ticker: str) -> dict | None:
    """Fetch general company information for a given ticker symbol."""
    try:
        stock = yf.Ticker(ticker)
        info = stock.info
        if not info or info.get("trailingPegRatio") is None and info.get("shortName") is None:
            return None
        return info
    except Exception:
        return None


def get_historical_data(
    ticker: str,
    period: str = "1mo",
    interval: str = "1d",
) -> pd.DataFrame | None:
    """
    Fetch historical OHLCV data for a ticker.

    Args:
        ticker:   Stock ticker symbol (e.g. "AAPL").
        period:   Data period – 1d,5d,1mo,3mo,6mo,1y,2y,5y,10y,ytd,max.
        interval: Data interval – 1m,2m,5m,15m,30m,60m,90m,1h,1d,5d,1wk,1mo,3mo.
    """
    try:
        stock = yf.Ticker(ticker)
        df = stock.history(period=period, interval=interval)
        if df.empty:
            return None
        return df
    except Exception:
        return None


def get_live_price(ticker: str) -> dict | None:
    """Get the latest available price snapshot for a ticker."""
    try:
        stock = yf.Ticker(ticker)
        fast = stock.fast_info
        info = stock.info

        price = getattr(fast, "last_price", None) or info.get("currentPrice") or info.get("regularMarketPrice")
        prev_close = getattr(fast, "previous_close", None) or info.get("previousClose") or info.get("regularMarketPreviousClose")

        if price is None:
            return None

        change = (price - prev_close) if prev_close else 0.0
        change_pct = (change / prev_close * 100) if prev_close else 0.0

        return {
            "symbol": ticker.upper(),
            "price": price,
            "previous_close": prev_close,
            "change": change,
            "change_pct": change_pct,
            "currency": info.get("currency", "USD"),
            "exchange": info.get("exchange", "N/A"),
            "name": info.get("shortName", ticker.upper()),
        }
    except Exception:
        return None


def get_financials(ticker: str) -> dict | None:
    """Fetch key financial statements (income, balance sheet, cash flow)."""
    try:
        stock = yf.Ticker(ticker)
        result = {}

        inc = stock.financials
        if inc is not None and not inc.empty:
            result["income_statement"] = inc

        bs = stock.balance_sheet
        if bs is not None and not bs.empty:
            result["balance_sheet"] = bs

        cf = stock.cashflow
        if cf is not None and not cf.empty:
            result["cash_flow"] = cf

        return result if result else None
    except Exception:
        return None


def search_tickers(query: str) -> list[dict]:
    """Search for ticker symbols matching a query string."""
    try:
        results = yf.Search(query)
        quotes = getattr(results, "quotes", [])
        return [
            {
                "symbol": q.get("symbol", ""),
                "name": q.get("shortname") or q.get("longname", ""),
                "exchange": q.get("exchange", ""),
                "type": q.get("quoteType", ""),
            }
            for q in quotes
            if q.get("symbol")
        ]
    except Exception:
        return []
