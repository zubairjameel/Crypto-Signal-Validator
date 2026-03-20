"""
config.py - Central configuration for Zevro Phase 1
All settings in one place. Edit values here or override via .env file.
"""
import os
from dotenv import load_dotenv

load_dotenv()

# ─── Telegram ────────────────────────────────────────────────────────────────
TELEGRAM_API_ID    = int(os.getenv("TELEGRAM_API_ID", 0))
TELEGRAM_API_HASH  = os.getenv("TELEGRAM_API_HASH", "")
TELEGRAM_PHONE     = os.getenv("TELEGRAM_PHONE", "")

# Group ID extracted from web.telegram.org URL (#-1003510353849)
# Format for Telethon: use the numeric ID directly (negative for supergroups)
TELEGRAM_GROUP_ID  = int(os.getenv("TELEGRAM_GROUP_ID", -1003510353849))

# Session file name (Telethon saves login session here so you don't re-login)
TELEGRAM_SESSION   = "zevro_session"

# ─── OpenAI ──────────────────────────────────────────────────────────────────
OPENAI_API_KEY     = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL       = "gpt-5-mini"    # GPT-5 mini — fast, cheap, great for signal parsing

# ─── Bybit (public REST – no API key needed for historical data) ─────────────
BYBIT_BASE_URL     = "https://api.bybit.com"
BYBIT_KLINE_URL    = f"{BYBIT_BASE_URL}/v5/market/kline"
BYBIT_CATEGORY     = "spot"             # spot market
QUOTE_ASSET        = "USDT"             # e.g. RLC → RLCUSDT

# ─── Signal Validation ───────────────────────────────────────────────────────
LOOKBACK_DAYS            = 30        # extract messages from last 1 month
VALIDATION_WINDOW_MINUTES = 30       # check if target hit within 30 minutes
KLINE_INTERVAL           = "1m"      # 1-minute candles on Binance

# ─── Output Paths ────────────────────────────────────────────────────────────
DATA_DIR             = "data"
RAW_MESSAGES_FILE    = "data/raw_messages.json"
PARSED_SIGNALS_FILE  = "data/parsed_signals.json"
RESULTS_CSV_FILE     = "data/results.csv"
