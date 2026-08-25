"""
Terminal UI rendering module for Blomber Terminal Stock Analyser.
Uses Rich for beautiful, colourful terminal output.
Supports arrow-key navigation for all menus.
"""

import os
import sys
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.columns import Columns
from rich.text import Text
from rich.layout import Layout
from rich.align import Align
from rich.live import Live
from rich import box
import pandas as pd
import plotext as plt

console = Console()

# ── Colour helpers ───────────────────────────────────────────────────────────

ACCENT = "cyan"
BULL = "bright_green"
BEAR = "bright_red"
NEUTRAL_C = "bright_yellow"
MUTED = "dim white"
HEADER_STYLE = "bold bright_white on grey23"
SELECTED_BG = "on grey23"
CURSOR = "►"


def _colour_change(value: float) -> str:
    if value > 0:
        return BULL
    elif value < 0:
        return BEAR
    return NEUTRAL_C


def _format_large_number(n) -> str:
    if n is None:
        return "N/A"
    n = float(n)
    if abs(n) >= 1_000_000_000_000:
        return f"{n / 1_000_000_000_000:.2f}T"
    if abs(n) >= 1_000_000_000:
        return f"{n / 1_000_000_000:.2f}B"
    if abs(n) >= 1_000_000:
        return f"{n / 1_000_000:.2f}M"
    if abs(n) >= 1_000:
        return f"{n / 1_000:.2f}K"
    return f"{n:,.2f}"


# ── Cross-platform key reading ───────────────────────────────────────────────

KEY_UP = "UP"
KEY_DOWN = "DOWN"
KEY_ENTER = "ENTER"
KEY_ESCAPE = "ESCAPE"
KEY_TAB = "TAB"
KEY_OTHER = "OTHER"


def _read_key() -> str:
    """Read a single keypress, including Tab for multi-column selectors."""
    if sys.platform == "win32":
        import msvcrt
        key = msvcrt.getch()
        if key == b"\xe0" or key == b"\x00":
            # Arrow key prefix on Windows
            key2 = msvcrt.getch()
            if key2 == b"H":
                return KEY_UP
            elif key2 == b"P":
                return KEY_DOWN
            return KEY_OTHER
        elif key == b"\r" or key == b"\n":
            return KEY_ENTER
        elif key == b"\x1b":
            return KEY_ESCAPE
        elif key == b"\t":
            return KEY_TAB
        elif key == b"q" or key == b"Q":
            return KEY_ESCAPE
        return KEY_OTHER
    else:
        # Unix / macOS
        import tty
        import termios
        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            ch = sys.stdin.read(1)
            if ch == "\x1b":
                ch2 = sys.stdin.read(1)
                if ch2 == "[":
                    ch3 = sys.stdin.read(1)
                    if ch3 == "A":
                        return KEY_UP
                    elif ch3 == "B":
                        return KEY_DOWN
                return KEY_ESCAPE
            elif ch in ("\r", "\n"):
                return KEY_ENTER
            elif ch == "\t":
                return KEY_TAB
            elif ch in ("q", "Q"):
                return KEY_ESCAPE
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
        return KEY_OTHER


# ── Interactive Menu Selector ────────────────────────────────────────────────

def interactive_menu(
    items: list[tuple[str, str]],
    title: str = "─── Menu ───",
    highlight_exit: bool = False,
) -> int:
    """
    Display an interactive arrow-key navigable menu.

    Args:
        items:          List of (label, description) tuples.
        title:          Title shown above the menu.
        highlight_exit: If True, the last item is styled as an "exit" action.

    Returns:
        The index of the selected item, or -1 if Escape was pressed.
    """
    selected = 0
    total = len(items)

    def _render_menu() -> Panel:
        content = Text()
        content.append(f"  Use ↑↓ arrows to navigate, Enter to select, Q to go back\n\n", style=MUTED)
        for i, (label, desc) in enumerate(items):
            is_selected = i == selected
            is_exit = highlight_exit and i == total - 1

            if is_selected:
                prefix = f"  {CURSOR} "
                if is_exit:
                    line_style = f"bold bright_red {SELECTED_BG}"
                else:
                    line_style = f"bold bright_white {SELECTED_BG}"
            else:
                prefix = "    "
                if is_exit:
                    line_style = "red"
                else:
                    line_style = "white"

            content.append(prefix, style=f"bold {ACCENT}" if is_selected else "")
            content.append(f"{label}", style=line_style)
            if desc:
                content.append(f"  {desc}", style=f"{MUTED} {SELECTED_BG}" if is_selected else MUTED)
            content.append("\n")

        return Panel(
            content,
            title=f"[bold {ACCENT}]{title}[/]",
            border_style=ACCENT,
            box=box.DOUBLE_EDGE,
            padding=(1, 2),
        )

    # Render loop
    with Live(_render_menu(), console=console, refresh_per_second=30, transient=True) as live:
        while True:
            key = _read_key()
            if key == KEY_UP:
                selected = (selected - 1) % total
            elif key == KEY_DOWN:
                selected = (selected + 1) % total
            elif key == KEY_ENTER:
                live.update(_render_menu())
                return selected
            elif key == KEY_ESCAPE:
                return -1
            live.update(_render_menu())


# ── Banner ───────────────────────────────────────────────────────────────────

LOGO = r"""
 ____  _                 _               
| __ )| | ___  _ __ ___ | |__   ___ _ __ 
|  _ \| |/ _ \| '_ ` _ \| '_ \ / _ \ '__|
| |_) | | (_) | | | | | | |_) |  __/ |   
|____/|_|\___/|_| |_| |_|_.__/ \___|_|   
"""


def print_banner():
    logo_text = Text(LOGO, style="bold cyan")
    subtitle = Text("Terminal Stock Analyser", style="italic bright_white")
    version = Text("v2.0.0", style="dim")
    hint = Text("\n  Navigate with arrow keys ↑↓  •  Enter to select  •  Q to quit", style=MUTED)
    panel = Panel(
        Align.center(logo_text + Text("\n") + subtitle + Text("  ") + version + hint),
        border_style="bright_cyan",
        box=box.DOUBLE_EDGE,
        padding=(0, 2),
    )
    console.print(panel)


# ── Main Menu ────────────────────────────────────────────────────────────────

MAIN_MENU_ITEMS = [
    ("📈  Live Quote", "Get current price & change"),
    ("📊  Price History", "View historical OHLCV data"),
    ("🔬  Technical Analysis", "RSI, MACD, Bollinger & more"),
    ("🏢  Company Profile", "Key info & fundamentals"),
    ("⚖️  Compare Stocks", "Side-by-side comparison"),
    ("🔍  Search Ticker", "Find symbols by name"),
    ("🚪  Exit", "Quit Blomber"),
]


def show_main_menu() -> int:
    """Show the main menu and return the index of the selected item."""
    return interactive_menu(MAIN_MENU_ITEMS, title="─── Main Menu ───", highlight_exit=True)


# ── Period Selector ──────────────────────────────────────────────────────────

PERIOD_ITEMS = [
    ("5d", "5 Days"),
    ("1mo", "1 Month"),
    ("3mo", "3 Months"),
    ("6mo", "6 Months"),
    ("1y", "1 Year"),
    ("2y", "2 Years"),
    ("5y", "5 Years"),
    ("max", "Max"),
]


def select_period() -> str | None:
    """Show period picker. Returns period code string or None if cancelled."""
    idx = interactive_menu(PERIOD_ITEMS, title="─── Select Period ───")
    if idx < 0:
        return None
    return PERIOD_ITEMS[idx][0]


INTERVAL_ITEMS = [
    ("1m", "1 Minute"),
    ("5m", "5 Minutes"),
    ("15m", "15 Minutes"),
    ("30m", "30 Minutes"),
    ("1h", "1 Hour"),
    ("1d", "1 Day"),
    ("1wk", "1 Week"),
    ("1mo", "1 Month"),
]


def _intervals_for_period(period: str) -> list[tuple[str, str]]:
    """Return intervals supported by Yahoo Finance for the selected period."""
    if period == "5d":
        minimum_interval = 0
    elif period in ("1mo", "3mo"):
        minimum_interval = 1  # Minute data is limited to the most recent 7 days.
    elif period in ("6mo", "1y"):
        minimum_interval = 4  # Hourly data is limited to roughly 730 days.
    else:
        minimum_interval = 5
    return INTERVAL_ITEMS[minimum_interval:]


def select_period_and_interval() -> tuple[str, str] | None:
    """Select a history period and a compatible candlestick interval."""
    period_index = 0
    interval_index = 0
    active_column = 0

    def _render_selector() -> Columns:
        period_content = Text()
        period_content.append("  ↑↓ Select period\n\n", style=MUTED)
        for i, (code, description) in enumerate(PERIOD_ITEMS):
            selected = i == period_index
            style = f"bold bright_white {SELECTED_BG}" if selected else "white"
            prefix = f"  {CURSOR} " if selected else "    "
            period_content.append(prefix + f"{code:<5} {description}\n", style=style)

        intervals = _intervals_for_period(PERIOD_ITEMS[period_index][0])
        interval_content = Text()
        interval_content.append("  ↑↓ Select interval\n\n", style=MUTED)
        for i, (code, description) in enumerate(intervals):
            selected = i == interval_index
            style = f"bold bright_white {SELECTED_BG}" if selected else "white"
            prefix = f"  {CURSOR} " if selected else "    "
            interval_content.append(prefix + f"{code:<5} {description}\n", style=style)

        period_border = ACCENT if active_column == 0 else "grey50"
        interval_border = ACCENT if active_column == 1 else "grey50"
        return Columns([
            Panel(period_content, title=f"[bold {period_border}]Period[/]", border_style=period_border, padding=(1, 1)),
            Panel(interval_content, title=f"[bold {interval_border}]Candlestick Interval[/]", border_style=interval_border, padding=(1, 1)),
        ], expand=True, equal=True)

    with Live(_render_selector(), console=console, refresh_per_second=30, transient=True) as live:
        while True:
            key = _read_key()
            intervals = _intervals_for_period(PERIOD_ITEMS[period_index][0])
            if key == KEY_UP:
                if active_column == 0:
                    period_index = (period_index - 1) % len(PERIOD_ITEMS)
                else:
                    interval_index = (interval_index - 1) % len(intervals)
            elif key == KEY_DOWN:
                if active_column == 0:
                    period_index = (period_index + 1) % len(PERIOD_ITEMS)
                else:
                    interval_index = (interval_index + 1) % len(intervals)
            elif key == KEY_TAB:
                active_column = 1 - active_column
            elif key == KEY_ENTER:
                period = PERIOD_ITEMS[period_index][0]
                interval = _intervals_for_period(period)[interval_index][0]
                return period, interval
            elif key == KEY_ESCAPE:
                return None

            new_intervals = _intervals_for_period(PERIOD_ITEMS[period_index][0])
            interval_index = min(interval_index, len(new_intervals) - 1)
            live.update(_render_selector())


# ── Live Quote ───────────────────────────────────────────────────────────────

def display_live_quote(data: dict):
    change_colour = _colour_change(data["change"])
    arrow = "▲" if data["change"] >= 0 else "▼"

    price_text = Text()
    price_text.append(f"  {data['name']}", style="bold bright_white")
    price_text.append(f"  ({data['symbol']})\n", style=MUTED)
    price_text.append(f"\n  {data['currency']} ", style=MUTED)
    price_text.append(f"{data['price']:.2f}", style=f"bold {change_colour}")
    price_text.append(f"  {arrow} {data['change']:+.2f} ({data['change_pct']:+.2f}%)", style=change_colour)
    price_text.append(f"\n\n  Prev Close: ", style=MUTED)
    price_text.append(f"{data['previous_close']:.2f}" if data["previous_close"] else "N/A", style="white")
    price_text.append(f"    Exchange: ", style=MUTED)
    price_text.append(f"{data['exchange']}", style="white")

    panel = Panel(
        price_text,
        title=f"[bold {ACCENT}]Live Quote[/]",
        border_style=change_colour,
        box=box.HEAVY,
        padding=(1, 1),
    )
    console.print(panel)
    _wait_for_continue()


# ── Price Chart (plotext candlestick + volume) ──────────────────────────────

def display_price_chart(df: pd.DataFrame, ticker: str, period: str, interval: str = "1d"):
    """Render a full candlestick chart with volume bars below."""
    chart_df = df.copy()
    opens = chart_df["Open"].tolist()
    highs = chart_df["High"].tolist()
    lows = chart_df["Low"].tolist()
    closes = chart_df["Close"].tolist()
    volumes = chart_df["Volume"].tolist()
    dates = [d.strftime("%d/%m/%Y") if hasattr(d, "strftime") else str(d) for d in chart_df.index]

    # ── Summary stats panel ──
    first_close = closes[0]
    last_close = closes[-1]
    period_change = last_close - first_close
    period_change_pct = (period_change / first_close * 100) if first_close else 0
    period_high = max(highs)
    period_low = min(lows)
    avg_volume = sum(volumes) / len(volumes) if volumes else 0
    colour = _colour_change(period_change)
    arrow = "▲" if period_change >= 0 else "▼"

    stats = Text()
    stats.append(f"  {ticker.upper()} ", style="bold bright_white")
    stats.append(f"({period}, {interval})  ", style=MUTED)
    stats.append(f"{last_close:.2f} ", style=f"bold {colour}")
    stats.append(f"{arrow} {period_change:+.2f} ({period_change_pct:+.2f}%)\n", style=colour)
    stats.append(f"  High: ", style=MUTED)
    stats.append(f"{period_high:.2f}  ", style=BULL)
    stats.append(f"Low: ", style=MUTED)
    stats.append(f"{period_low:.2f}  ", style=BEAR)
    stats.append(f"Avg Vol: ", style=MUTED)
    stats.append(f"{_format_large_number(avg_volume)}", style="white")

    console.print(Panel(
        stats,
        title=f"[bold {ACCENT}]Price Summary[/]",
        border_style=colour,
        box=box.HEAVY,
        padding=(0, 1),
    ))

    # ── Candlestick chart ──
    term_w = console.width or 120
    # Leave room for the Rich panel border and padding so plotext does not wrap.
    chart_w = max(60, term_w - 8)

    # Limit to last 60 data points for readability
    max_points = 60
    if len(dates) > max_points:
        dates = dates[-max_points:]
        opens = opens[-max_points:]
        highs = highs[-max_points:]
        lows = lows[-max_points:]
        closes = closes[-max_points:]
        volumes = volumes[-max_points:]

    # Use evenly spaced trading-session indices. Plotext's date axis can place
    # candles incorrectly when the input skips weekends and market holidays.
    x = list(range(len(dates)))
    tick_step = max(1, len(dates) // 8)
    tick_positions = x[::tick_step]
    tick_labels = [dates[i] for i in tick_positions]

    plt.clf()
    plt.theme("dark")
    plt.plot_size(chart_w, 22)
    plt.title(f"{ticker.upper()} — Candlestick Chart")
    plt.ylabel("Price")

    plt.candlestick(x, {"Open": opens, "Close": closes, "High": highs, "Low": lows})
    plt.xticks(tick_positions, tick_labels)

    chart_str = plt.build()
    console.print(Panel(
        Text.from_ansi(chart_str),
        border_style=ACCENT,
        box=box.ROUNDED,
        padding=(0, 1),
    ))

    # ── Volume bar chart ──
    plt.clf()
    plt.theme("dark")
    plt.plot_size(chart_w, 10)
    plt.title("Volume")

    # Colour volume bars by close vs open
    vol_colours = []
    for o, c in zip(opens, closes):
        vol_colours.append("green+" if c >= o else "red+")

    plt.bar(x, volumes, color=vol_colours)
    plt.xticks(tick_positions, tick_labels)

    vol_str = plt.build()
    console.print(Panel(
        Text.from_ansi(vol_str),
        border_style=ACCENT,
        box=box.ROUNDED,
        padding=(0, 1),
    ))


# ── Historical Data Table ────────────────────────────────────────────────────

def display_history_table(df: pd.DataFrame, ticker: str, period: str, interval: str = "1d"):
    """Show the OHLCV data table (last 30 rows)."""
    table = Table(
        title=f"[bold {ACCENT}]{ticker.upper()} — OHLCV Data ({period}, {interval})[/]",
        box=box.SIMPLE_HEAVY,
        border_style="bright_cyan",
        header_style=HEADER_STYLE,
        row_styles=["", "on grey7"],
        padding=(0, 1),
    )
    table.add_column("Date", style="cyan", min_width=12)
    table.add_column("Open", justify="right", style="white")
    table.add_column("High", justify="right", style=BULL)
    table.add_column("Low", justify="right", style=BEAR)
    table.add_column("Close", justify="right", style="bold white")
    table.add_column("Volume", justify="right", style=MUTED)
    table.add_column("Change", justify="right")

    display_df = df.tail(30)

    prev_close = None
    for date, row in display_df.iterrows():
        date_str = date.strftime("%d-%m-%Y") if hasattr(date, "strftime") else str(date)
        close = row["Close"]
        change = close - prev_close if prev_close is not None else 0
        change_str = f"{change:+.2f}"
        change_style = _colour_change(change)

        table.add_row(
            date_str,
            f"{row['Open']:.2f}",
            f"{row['High']:.2f}",
            f"{row['Low']:.2f}",
            f"{close:.2f}",
            _format_large_number(row["Volume"]),
            f"[{change_style}]{change_str}[/]",
        )
        prev_close = close

    console.print(table)


# ── Sparkline (compact mini-chart for other views) ───────────────────────────

def _sparkline(values, width=50) -> str:
    bars = "▁▂▃▄▅▆▇█"
    if not values or len(values) == 0:
        return ""
    mn, mx = min(values), max(values)
    rng = mx - mn if mx != mn else 1
    scaled = [int((v - mn) / rng * (len(bars) - 1)) for v in values]
    return "".join(bars[s] for s in scaled[-width:])


def display_sparkline(df: pd.DataFrame, ticker: str):
    closes = df["Close"].dropna().tolist()
    spark = _sparkline(closes)
    mn = min(closes)
    mx = max(closes)
    latest = closes[-1]
    change = latest - closes[0]
    colour = _colour_change(change)

    spark_text = Text()
    spark_text.append(f"  {ticker.upper()} Price Trend\n\n", style="bold bright_white")
    spark_text.append(f"  {spark}\n", style=colour)
    spark_text.append(f"  Low: {mn:.2f}  ", style=BEAR)
    spark_text.append(f"  High: {mx:.2f}  ", style=BULL)
    spark_text.append(f"  Latest: {latest:.2f}", style=f"bold {colour}")

    panel = Panel(
        spark_text,
        border_style=ACCENT,
        box=box.ROUNDED,
        padding=(1, 1),
    )
    console.print(panel)


# ── Technical Analysis ───────────────────────────────────────────────────────

def display_technical_analysis(summary: dict, ticker: str):
    # --- Indicators Table ---
    ind_table = Table(
        title=f"[bold {ACCENT}]{ticker.upper()} — Technical Indicators[/]",
        box=box.SIMPLE_HEAVY,
        border_style="bright_cyan",
        header_style=HEADER_STYLE,
        padding=(0, 1),
    )
    ind_table.add_column("Indicator", style="bold white", min_width=18)
    ind_table.add_column("Value", justify="right", style="cyan", min_width=12)

    indicators = [
        ("Close", summary.get("close")),
        ("Open", summary.get("open")),
        ("High", summary.get("high")),
        ("Low", summary.get("low")),
        ("Volume", summary.get("volume")),
        ("─" * 20, "─" * 10),
        ("SMA (20)", summary.get("sma_20")),
        ("SMA (50)", summary.get("sma_50")),
        ("EMA (12)", summary.get("ema_12")),
        ("EMA (26)", summary.get("ema_26")),
        ("─" * 20, "─" * 10),
        ("RSI (14)", summary.get("rsi_14")),
        ("MACD", summary.get("macd")),
        ("MACD Signal", summary.get("macd_signal")),
        ("MACD Histogram", summary.get("macd_histogram")),
        ("Stoch %K", summary.get("stoch_k")),
        ("Stoch %D", summary.get("stoch_d")),
        ("─" * 20, "─" * 10),
        ("BB Upper", summary.get("bb_upper")),
        ("BB Middle", summary.get("bb_middle")),
        ("BB Lower", summary.get("bb_lower")),
        ("ATR (14)", summary.get("atr_14")),
        ("─" * 20, "─" * 10),
        ("OBV", summary.get("obv")),
    ]

    for name, val in indicators:
        if val is None:
            val_str = "N/A"
        elif isinstance(val, str):
            val_str = val
        elif isinstance(val, int) and not isinstance(val, bool):
            val_str = _format_large_number(val)
        else:
            val_str = f"{val:.4f}"
        ind_table.add_row(name, val_str)

    console.print(ind_table)

    # --- Signals Table ---
    signals = summary.get("signals", [])
    if signals:
        sig_table = Table(
            title=f"[bold {ACCENT}]Trading Signals[/]",
            box=box.ROUNDED,
            border_style="bright_cyan",
            header_style=HEADER_STYLE,
            padding=(0, 2),
        )
        sig_table.add_column("Indicator", style="white", min_width=14)
        sig_table.add_column("Signal", style="bold", min_width=20)
        sig_table.add_column("Bias", justify="center", min_width=10)

        for ind_name, sig, bias in signals:
            if bias == "bullish":
                bias_style = BULL
                bias_icon = "🟢"
            elif bias == "bearish":
                bias_style = BEAR
                bias_icon = "🔴"
            else:
                bias_style = NEUTRAL_C
                bias_icon = "🟡"
            sig_table.add_row(ind_name, f"[{bias_style}]{sig}[/]", f"{bias_icon} [{bias_style}]{bias.upper()}[/]")

        console.print(sig_table)

        # Overall bias
        bullish = sum(1 for _, _, b in signals if b == "bullish")
        bearish = sum(1 for _, _, b in signals if b == "bearish")
        if bullish > bearish:
            overall = f"[{BULL}]▲ OVERALL BULLISH ({bullish}/{len(signals)} signals)[/]"
        elif bearish > bullish:
            overall = f"[{BEAR}]▼ OVERALL BEARISH ({bearish}/{len(signals)} signals)[/]"
        else:
            overall = f"[{NEUTRAL_C}]◆ OVERALL NEUTRAL[/]"

        console.print(Panel(
            Align.center(Text.from_markup(overall)),
            border_style=ACCENT,
            box=box.HEAVY,
            padding=(0, 2),
        ))

    _wait_for_continue()


# ── Company Profile ──────────────────────────────────────────────────────────

def display_company_profile(info: dict):
    name = info.get("shortName") or info.get("longName", "N/A")
    sector = info.get("sector", "N/A")
    industry = info.get("industry", "N/A")
    country = info.get("country", "N/A")
    website = info.get("website", "N/A")
    employees = info.get("fullTimeEmployees")
    summary_text = info.get("longBusinessSummary", "No description available.")

    # Profile card
    profile = Text()
    profile.append(f"  {name}\n", style="bold bright_white")
    profile.append(f"  Sector:    ", style=MUTED)
    profile.append(f"{sector}\n", style="white")
    profile.append(f"  Industry:  ", style=MUTED)
    profile.append(f"{industry}\n", style="white")
    profile.append(f"  Country:   ", style=MUTED)
    profile.append(f"{country}\n", style="white")
    profile.append(f"  Website:   ", style=MUTED)
    profile.append(f"{website}\n", style="bright_blue underline")
    if employees:
        profile.append(f"  Employees: ", style=MUTED)
        profile.append(f"{employees:,}\n", style="white")

    console.print(Panel(profile, title=f"[bold {ACCENT}]Company Profile[/]", border_style=ACCENT, box=box.HEAVY, padding=(1, 1)))

    # Business summary
    if summary_text != "No description available.":
        wrapped = summary_text[:500] + ("..." if len(summary_text) > 500 else "")
        console.print(Panel(wrapped, title="[bold]Business Summary[/]", border_style=MUTED, box=box.ROUNDED, padding=(1, 2)))

    # Key financials
    fin_table = Table(
        title=f"[bold {ACCENT}]Key Financials[/]",
        box=box.SIMPLE_HEAVY,
        border_style="bright_cyan",
        header_style=HEADER_STYLE,
        padding=(0, 2),
    )
    fin_table.add_column("Metric", style="white", min_width=22)
    fin_table.add_column("Value", justify="right", style="cyan", min_width=16)

    metrics = [
        ("Market Cap", info.get("marketCap")),
        ("Enterprise Value", info.get("enterpriseValue")),
        ("Trailing P/E", info.get("trailingPE")),
        ("Forward P/E", info.get("forwardPE")),
        ("PEG Ratio", info.get("pegRatio")),
        ("Price/Book", info.get("priceToBook")),
        ("EPS (TTM)", info.get("trailingEps")),
        ("Dividend Yield", info.get("dividendYield")),
        ("Beta", info.get("beta")),
        ("52w High", info.get("fiftyTwoWeekHigh")),
        ("52w Low", info.get("fiftyTwoWeekLow")),
        ("Avg Volume", info.get("averageVolume")),
        ("Revenue", info.get("totalRevenue")),
        ("Gross Margins", info.get("grossMargins")),
        ("Profit Margins", info.get("profitMargins")),
    ]

    for metric, val in metrics:
        if val is None:
            val_str = "N/A"
        elif metric in ("Dividend Yield", "Gross Margins", "Profit Margins") and val is not None:
            val_str = f"{val * 100:.2f}%"
        elif metric in ("Market Cap", "Enterprise Value", "Revenue", "Avg Volume"):
            val_str = _format_large_number(val)
        else:
            val_str = f"{val:.2f}" if isinstance(val, float) else str(val)
        fin_table.add_row(metric, val_str)

    console.print(fin_table)
    _wait_for_continue()


# ── Compare Stocks ───────────────────────────────────────────────────────────

def display_comparison(stocks: list[dict]):
    table = Table(
        title=f"[bold {ACCENT}]Stock Comparison[/]",
        box=box.HEAVY,
        border_style="bright_cyan",
        header_style=HEADER_STYLE,
        padding=(0, 2),
    )
    table.add_column("Metric", style="bold white", min_width=18)
    for s in stocks:
        table.add_column(s["symbol"], justify="right", style="cyan", min_width=14)

    rows = [
        ("Price", "price", False),
        ("Change", "change", True),
        ("Change %", "change_pct", True),
        ("Prev Close", "previous_close", False),
    ]

    for label, key, colour in rows:
        row_vals = []
        for s in stocks:
            val = s.get(key)
            if val is None:
                row_vals.append("N/A")
            elif colour:
                c = _colour_change(val)
                row_vals.append(f"[{c}]{val:+.2f}{'%' if 'pct' in key else ''}[/]")
            else:
                row_vals.append(f"{val:.2f}")
        table.add_row(label, *row_vals)

    console.print(table)
    _wait_for_continue()


# ── Search Results ───────────────────────────────────────────────────────────

def display_search_results(results: list[dict]):
    if not results:
        console.print(f"[{BEAR}]  No results found.[/]")
        _wait_for_continue()
        return

    table = Table(
        title=f"[bold {ACCENT}]Search Results[/]",
        box=box.ROUNDED,
        border_style="bright_cyan",
        header_style=HEADER_STYLE,
        padding=(0, 2),
    )
    table.add_column("#", style="bold cyan", width=4, justify="center")
    table.add_column("Symbol", style="bold white", min_width=10)
    table.add_column("Name", style="white", min_width=25)
    table.add_column("Exchange", style=MUTED, min_width=10)
    table.add_column("Type", style=MUTED, min_width=10)

    for i, r in enumerate(results[:15], 1):
        table.add_row(str(i), r["symbol"], r["name"], r["exchange"], r["type"])

    console.print(table)
    _wait_for_continue()


# ── Utility Prints ───────────────────────────────────────────────────────────

def print_error(message: str):
    console.print(f"\n  [bold {BEAR}]✗ Error:[/] {message}\n")
    _wait_for_continue()


def print_success(message: str):
    console.print(f"\n  [bold {BULL}]✓[/] {message}\n")


def print_info(message: str):
    console.print(f"\n  [bold {ACCENT}]ℹ[/] {message}\n")


def print_loading(message: str = "Fetching data..."):
    console.print(f"\n  [bold {ACCENT}]⟳ {message}[/]")


def prompt(message: str = "blomber") -> str:
    """Text input prompt (used for ticker entry, etc.)."""
    try:
        return console.input(f"\n  [bold bright_cyan]>{message}>[/] ").strip()
    except (EOFError, KeyboardInterrupt):
        return ""


def _wait_for_continue():
    """Pause until the user presses any key to return to the menu."""
    console.print(f"\n  [{MUTED}]Press any key to continue...[/]", end="")
    _read_key()
    console.print()
