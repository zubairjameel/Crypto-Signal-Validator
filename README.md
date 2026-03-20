# Zevro — Phase 1: Telegram Signal Validator

Automatically extracts 3 months of trading signals from a private Telegram group,
validates them against real Binance price data, and exports a clean CSV report.

---

## Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Set Up Your Credentials
```bash
copy .env.example .env
```
Then open `.env` and fill in:
| Key | Where to get it |
|-----|----------------|
| `TELEGRAM_API_ID` | https://my.telegram.org/apps |
| `TELEGRAM_API_HASH` | https://my.telegram.org/apps |
| `TELEGRAM_PHONE` | Your phone number with country code e.g. `+92...` |
| `OPENAI_API_KEY` | https://platform.openai.com/api-keys |

### 3. Run the Full Pipeline
```bash
python main.py
```

That's it. Results will be in `data/results.csv`.

---

## What Each Step Does

| Step | File | What it does |
|------|------|-------------|
| 1 | `telegram_extractor.py` | Connects to ByBit Godzilla group, pulls last 3 months of messages → `data/raw_messages.json` |
| 2 | `signal_parser.py` | Sends each message to GPT — extracts coin, target price, direction → `data/parsed_signals.json` |
| 3 | `price_fetcher.py` | Gets 1-min Binance candles at each signal's time → entry price + validation window |
| 4 | `validator.py` | Checks if target hit within 20 minutes → WIN or LOSS with P&L% |
| 5 | `csv_reporter.py` | Builds `data/results.csv` + prints win rate, best/worst coins |

## Run a Single Step
```bash
python main.py --step extract    # Step 1 only
python main.py --step parse      # Step 2 only
python main.py --step prices     # Step 3 only
python main.py --step validate   # Steps 4+5 only
python main.py --step report     # Re-print summary from existing CSV
```

## Output CSV Columns
`Date | Coin | Direction | Entry Price | Target Price | Result | P&L % | Message ID`

---

## First Run — Telegram Login
The first time you run, Telethon will ask for your **phone number** and a **verification code**
sent to your Telegram app. After that it saves a session file (`zevro_session.session`)
so you won't need to log in again.
