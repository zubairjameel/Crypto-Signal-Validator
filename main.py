"""
main.py - Zevro Phase 1 Orchestrator
Runs all 5 steps in sequence. Can also run individual steps via CLI flags.

Usage:
  python main.py                  → run full pipeline
  python main.py --step extract   → only extract Telegram messages
  python main.py --step parse     → only parse extracted messages
  python main.py --step prices    → only fetch Binance prices
  python main.py --step validate  → only validate and export CSV
  python main.py --step report    → only print report from existing results
"""
import argparse
import json
import sys
import os

# Make sure the project directory is in the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import config
from telegram_extractor import run as step_extract
from signal_parser       import run as step_parse
from price_fetcher       import run as step_prices, fetch_prices_for_signals
from validator           import run as step_validate, validate_signal
from csv_reporter        import generate_report, print_summary


def validate_config():
    """Check required credentials are set before starting."""
    errors = []
    if not config.TELEGRAM_API_ID:
        errors.append("TELEGRAM_API_ID is not set in .env")
    if not config.TELEGRAM_API_HASH:
        errors.append("TELEGRAM_API_HASH is not set in .env")
    if not config.TELEGRAM_PHONE:
        errors.append("TELEGRAM_PHONE is not set in .env")
    if not config.OPENAI_API_KEY:
        errors.append("OPENAI_API_KEY is not set in .env")
    if errors:
        print("\n[Config] ❌ Missing credentials:")
        for e in errors:
            print(f"   → {e}")
        print("\n   Copy .env.example → .env and fill in your keys.")
        print("   Get Telegram credentials at: https://my.telegram.org/apps\n")
        sys.exit(1)


def run_full_pipeline():
    """Runs all 5 steps end-to-end."""
    print("\n" + "=" * 50)
    print("  ZEVRO — Phase 1 Signal Validator")
    print("  Starting full pipeline...")
    print("=" * 50 + "\n")

    # ── Step 1: Extract Telegram messages ─────────────────────────────────────
    print("\n[Step 1/5] Extracting Telegram messages...")
    step_extract()

    if not os.path.exists(config.RAW_MESSAGES_FILE):
        print("\n❌ Step 1 failed — no messages were saved. Check errors above.")
        print("   Make sure your account is a member of the ByBit Godzilla group.")
        return

    # ── Step 2: Parse signals with GPT ────────────────────────────────────────
    print("\n[Step 2/5] Parsing signals with GPT...")
    step_parse()

    if not os.path.exists(config.PARSED_SIGNALS_FILE):
        print("\n❌ Step 2 failed — no parsed signals file found. Check errors above.")
        return

    # ── Step 3: Fetch Binance prices ──────────────────────────────────────────
    print("\n[Step 3/5] Fetching entry prices from Binance...")
    step_prices()

    # ── Step 4 & 5: Validate + Report ─────────────────────────────────────────
    print("\n[Step 4/5] Validating signals...")
    with open(config.PARSED_SIGNALS_FILE, "r", encoding="utf-8") as f:
        signals = json.load(f)

    results = []
    for sig in signals:
        if "entry_price" not in sig or "candles" not in sig:
            continue
        results.append(validate_signal(sig))

    if not results:
        print("❌ No signals could be validated. Check that Binance returned price data.")
        return

    wins = sum(1 for r in results if r["result"] == "WIN")
    total = len(results)
    print(f"[Validator] {total} signals validated — {wins} wins ({round(wins/total*100, 1) if total else 0}% win rate)")

    print("\n[Step 5/5] Generating CSV report...")
    df = generate_report(results)
    print_summary(df)

    print(f"✅ Done! Open your results: {os.path.abspath(config.RESULTS_CSV_FILE)}\n")



def main():
    parser = argparse.ArgumentParser(description="Zevro Phase 1 Signal Validator")
    parser.add_argument(
        "--step",
        choices=["extract", "parse", "prices", "validate", "report"],
        help="Run only a specific step instead of the full pipeline"
    )
    args = parser.parse_args()

    validate_config()
    os.makedirs(config.DATA_DIR, exist_ok=True)

    if args.step == "extract":
        print("[Step] Running: Telegram Extractor")
        step_extract()
    elif args.step == "parse":
        print("[Step] Running: Signal Parser")
        step_parse()
    elif args.step == "prices":
        print("[Step] Running: Price Fetcher")
        step_prices()
    elif args.step == "validate":
        print("[Step] Running: Validator + CSV Reporter")
        with open(config.PARSED_SIGNALS_FILE, "r", encoding="utf-8") as f:
            signals = json.load(f)
        results = [validate_signal(s) for s in signals if "entry_price" in s and "candles" in s]
        df = generate_report(results)
        print_summary(df)
    elif args.step == "report":
        # Just re-print from existing results.csv
        import pandas as pd
        if not os.path.exists(config.RESULTS_CSV_FILE):
            print("[Report] No results.csv found. Run the full pipeline first.")
            sys.exit(1)
        df = pd.read_csv(config.RESULTS_CSV_FILE)
        print_summary(df)
    else:
        run_full_pipeline()


if __name__ == "__main__":
    main()
