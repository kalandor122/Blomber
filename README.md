# Blomber

Blomber is a terminal stock analyser that retrieves market data from Yahoo Finance and presents it in an interactive CLI.

## Features

- Live quote lookup with price and daily change
- Historical OHLCV data with candlestick and volume charts
- Selectable chart intervals from 1 minute to 1 month
- Period-aware interval selection that hides unsupported Yahoo Finance combinations
- RSI, MACD, Bollinger Bands, stochastic oscillator, and ATR analysis
- Company profile and key financial information
- Side-by-side stock comparison
- Ticker search
- Arrow-key navigation with Tab support in the period and interval selector

## Requirements

- Python 3.10 or newer
- Internet access for Yahoo Finance data
- A terminal that supports ANSI colors

## Installation

```bash
git clone https://github.com/YOUR-USERNAME/blomber.git
cd blomber
python -m venv .venv
```

Activate the virtual environment:

### Windows PowerShell

```powershell
.\.venv\Scripts\Activate.ps1
```

### macOS/Linux

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

## Usage

Start the application with:

```bash
python main.py
```

Use the arrow keys to navigate menus. Press `Enter` to select and `Q` or `Escape` to go back.

When viewing price history:

1. Select a time period in the left column.
2. Press `Tab` to move to the candlestick interval column.
3. Select an interval and press `Enter`.

Available intervals depend on Yahoo Finance's historical data limits. For example, minute-level data is only available for relatively recent periods, so it is hidden for longer selections.

## Project Structure

```text
blomber/
├── analysis.py       # Technical analysis calculations
├── data.py           # Yahoo Finance data access
├── main.py           # Application entry point and feature handlers
├── requirements.txt  # Python dependencies
└── ui.py             # Terminal menus, tables, panels, and charts
```

## Data Disclaimer

Market data is supplied by Yahoo Finance through `yfinance`. It may be delayed, incomplete, or unavailable. Blomber is for educational and informational purposes only and is not financial advice.

## License

This project is licensed under the [MIT License](LICENSE).

## Development

Run a syntax check before committing:

```bash
python -m py_compile main.py data.py analysis.py ui.py
```
