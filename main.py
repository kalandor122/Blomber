"""
Blomber — Terminal Stock Analyser
Main entry point with interactive arrow-key menu loop.
"""

import sys
from rich.console import Console

import data
import analysis
import ui

console = Console()


# ── Helpers ──────────────────────────────────────────────────────────────────

def _ask_ticker() -> str:
    return ui.prompt("ticker").upper()


def _ask_period() -> str | None:
    """Let the user pick a time period via arrow keys. Returns period code or None."""
    return ui.select_period()


def _ask_history_settings() -> tuple[str, str] | None:
    """Let the user choose both the history period and candle interval."""
    return ui.select_period_and_interval()


# ── Feature handlers ─────────────────────────────────────────────────────────

def handle_live_quote():
    ticker = _ask_ticker()
    if not ticker:
        return
    ui.print_loading(f"Fetching live quote for {ticker}...")
    quote = data.get_live_price(ticker)
    if quote is None:
        ui.print_error(f"Could not fetch data for '{ticker}'. Check the symbol and try again.")
        return
    ui.display_live_quote(quote)


def handle_price_history():
    ticker = _ask_ticker()
    if not ticker:
        return
    settings = _ask_history_settings()
    if settings is None:
        return
    period, interval = settings
    ui.print_loading(f"Fetching {period} history for {ticker} at {interval} intervals...")
    df = data.get_historical_data(ticker, period=period, interval=interval)
    if df is None or df.empty:
        ui.print_error(f"No historical data found for '{ticker}'.")
        return

    # Sub-menu: what to view
    VIEW_ITEMS = [
        ("📊  Full View", "Chart + Volume + Table"),
        ("🕯️   Candlestick Chart", "Price chart only"),
        ("📋  Data Table", "OHLCV table only"),
    ]
    choice = ui.interactive_menu(VIEW_ITEMS, title="─── View Mode ───")
    if choice < 0:
        return

    if choice in (0, 1):
        ui.display_price_chart(df, ticker, period, interval)
    if choice in (0, 2):
        ui.display_history_table(df, ticker, period, interval)
    ui._wait_for_continue()


def handle_technical_analysis():
    ticker = _ask_ticker()
    if not ticker:
        return
    period = _ask_period()
    if period is None:
        return
    ui.print_loading(f"Running technical analysis on {ticker} ({period})...")
    df = data.get_historical_data(ticker, period=period)
    if df is None or df.empty:
        ui.print_error(f"No data available for '{ticker}'.")
        return
    if len(df) < 2:
        ui.print_error("Not enough data points for analysis. Try a longer period.")
        return
    ui.display_sparkline(df, ticker)
    summary = analysis.compute_summary(df)
    ui.display_technical_analysis(summary, ticker)


def handle_company_profile():
    ticker = _ask_ticker()
    if not ticker:
        return
    ui.print_loading(f"Fetching profile for {ticker}...")
    info = data.get_stock_info(ticker)
    if info is None:
        ui.print_error(f"Could not load company information for '{ticker}'.")
        return
    ui.display_company_profile(info)


def handle_compare():
    ui.print_info("Enter ticker symbols separated by spaces (e.g. AAPL MSFT GOOGL):")
    raw = ui.prompt("compare")
    tickers = raw.upper().split()
    if len(tickers) < 2:
        ui.print_error("Please enter at least 2 ticker symbols to compare.")
        return
    ui.print_loading("Fetching comparison data...")
    stocks = []
    for t in tickers:
        quote = data.get_live_price(t)
        if quote:
            stocks.append(quote)
        else:
            ui.print_error(f"Skipping '{t}' — could not fetch data.")
    if len(stocks) < 2:
        ui.print_error("Need at least 2 valid stocks to compare.")
        return
    ui.display_comparison(stocks)


def handle_search():
    ui.print_info("Enter a company or ticker name to search:")
    query = ui.prompt("search")
    if not query:
        return
    ui.print_loading(f"Searching for '{query}'...")
    results = data.search_tickers(query)
    ui.display_search_results(results)


# ── Main Loop ────────────────────────────────────────────────────────────────

HANDLERS = [
    handle_live_quote,       # index 0
    handle_price_history,    # index 1
    handle_technical_analysis,  # index 2
    handle_company_profile,  # index 3
    handle_compare,          # index 4
    handle_search,           # index 5
    # index 6 = Exit
]


def main():
    ui.print_banner()

    while True:
        choice = ui.show_main_menu()

        # Exit: last item (index 6) or Escape (-1)
        if choice == len(HANDLERS) or choice < 0:
            ui.print_success("Goodbye! Happy trading. 📈")
            break

        handler = HANDLERS[choice]
        try:
            handler()
        except KeyboardInterrupt:
            ui.print_info("Operation cancelled.")
        except Exception as e:
            ui.print_error(f"Unexpected error: {e}")


if __name__ == "__main__":
    main()
