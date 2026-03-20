"""
price_fetcher.py - Step 3
Fetches Bybit 1-minute candles for each signal using 10 parallel workers.
This reduces fetch time from ~2 hours to ~10-15 minutes.

For each signal:
  1. Entry price  — OPEN of the 1-minute candle at signal time
  2. Next N candles — to check if target was hit within validation window

Bybit returns candles in DESCENDING order (newest first), so we reverse them.
Candle format: [startTime, open, high, low, close, volume, turnover]
"""
import json
import time
import requests
from datetime import datetime, timezone
import config

def _to_ms(dt_str: str) -> int:
    dt = datetime.fromisoformat(dt_str)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return int(dt.timestamp() * 1000)

def calculate_rsi(closes: list, period: int = 14) -> float:
    if len(closes) <= period:
        return 0.0

    gains, losses = [], []
    for i in range(1, len(closes)):
        diff = closes[i] - closes[i - 1]
        if diff >= 0:
            gains.append(diff)
            losses.append(0.0)
        else:
            gains.append(0.0)
            losses.append(abs(diff))

    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period

    if avg_loss == 0:
        return 100.0

    for i in range(period, len(gains)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period

    if avg_loss == 0:
        return 100.0

    rs = avg_gain / avg_loss
    return round(100.0 - (100.0 / (1.0 + rs)), 2)

def _get_klines(symbol: str, start_ms: int, limit: int) -> list:
    end_ms = start_ms + (limit * 60 * 1000)
    with requests.Session() as session:
        for category in ["spot", "linear"]:
            params = {"category": category, "symbol": symbol, "interval": "1", "start": start_ms, "end": end_ms, "limit": limit}
            try:
                resp = session.get(config.BYBIT_KLINE_URL, params=params, timeout=5)
                resp.raise_for_status()
                data = resp.json()

                if data.get("retCode") == 0 and data.get("result", {}).get("list"):
                    return list(reversed(data["result"]["list"]))
            except requests.exceptions.RequestException:
                pass
    return []

def fetch_prices_for_signals(signals: list) -> list:
    total = len(signals)
    enriched = []
    skipped = 0

    print(f"[PriceFetcher] Starting fetch for {total} signals (Sequential, stable).")

    for i, sig in enumerate(signals):
        symbol = sig["coin"] + config.QUOTE_ASSET
        start_ms = _to_ms(sig["date"]) - (15 * 60 * 1000)
        limit = 15 + config.VALIDATION_WINDOW_MINUTES + 5

        candles = _get_klines(symbol, start_ms, limit=limit)

        if not candles or len(candles) < 16:
            skipped += 1
        else:
            entry_idx = 15
            entry_price = float(candles[entry_idx][1])
            
            rsi_closes = [float(c[4]) for c in candles[:entry_idx]]
            rsi_closes.append(entry_price)
            
            sig["entry_price"] = entry_price
            sig["rsi_1m"]      = calculate_rsi(rsi_closes, period=14)
            sig["candles"]     = candles[entry_idx:]
            enriched.append(sig)

        if (i + 1) % 100 == 0:
            print(f"[PriceFetcher] Progress: {i + 1}/{total} | Saved: {len(enriched)} | Skipped: {skipped}")
            
    print(f"[PriceFetcher] Done. Total grabbed: {len(enriched)}")
    return enriched

def run():
    print("[PriceFetcher] Loading parsed signals...")
    with open(config.PARSED_SIGNALS_FILE, "r", encoding="utf-8") as f:
        signals = json.load(f)

    enriched = fetch_prices_for_signals(signals)

    with open(config.PARSED_SIGNALS_FILE, "w", encoding="utf-8") as f:
        json.dump(enriched, f, indent=2, ensure_ascii=False)

    print(f"[PriceFetcher] Saved enriched signals to {config.PARSED_SIGNALS_FILE}")

if __name__ == "__main__":
    run()
