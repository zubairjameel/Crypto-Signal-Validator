"""
validator.py - Step 4
For each signal (with entry price + candles loaded), checks:
  - Did the price hit the target within VALIDATION_WINDOW_MINUTES?
  - Long  → WIN if any candle HIGH >= target_price
  - Short → WIN if any candle LOW  <= target_price
Also computes profit/loss percentage per signal.
"""
import json

import config


def validate_signal(signal: dict) -> dict:
    """
    Validates a single signal across 15, 20, and 30 minute windows.
    Returns a result dict with multiple windows and RSI.
    """
    direction    = signal["direction"]
    entry_price  = signal["entry_price"]
    target_price = signal["target_price"]
    candles      = signal.get("candles", [])
    rsi_1m       = signal.get("rsi_1m", 0.0)

    windows = [15, 20, 30]
    out = {
        "date":         signal["date"],
        "coin":         signal["coin"],
        "direction":    direction,
        "entry_price":  entry_price,
        "target_price": target_price,
        "rsi_1m":       rsi_1m,
        "message_id":   signal.get("message_id")
    }

    for window in windows:
        window_candles = candles[:window]
        hit = False
        
        for candle in window_candles:
            high  = float(candle[2])
            low   = float(candle[3])
            
            if direction == "Long" and high >= target_price:
                hit = True
                break
            elif direction == "Short" and low <= target_price:
                hit = True
                break

        if hit:
            res = "WIN"
            if direction == "Long":
                pnl = round(((target_price - entry_price) / entry_price) * 100, 4)
            else:
                pnl = round(((entry_price - target_price) / entry_price) * 100, 4)
        else:
            res = "LOSS"
            if window_candles:
                exit_price = float(window_candles[-1][4])
            else:
                exit_price = entry_price
                
            if direction == "Long":
                pnl = round(((exit_price - entry_price) / entry_price) * 100, 4)
            else:
                pnl = round(((entry_price - exit_price) / entry_price) * 100, 4)
                
        out[f"res_{window}m"] = res
        out[f"pnl_{window}m"] = pnl

    return out


def run():
    print("[Validator] Loading enriched signals...")
    with open(config.PARSED_SIGNALS_FILE, "r", encoding="utf-8") as f:
        signals = json.load(f)

    results = []
    for sig in signals:
        if "entry_price" not in sig or "candles" not in sig:
            print(f"[Validator] Skipping signal {sig.get('message_id')} — missing price data.")
            continue
        result = validate_signal(sig)
        results.append(result)

    wins   = sum(1 for r in results if r["result"] == "WIN")
    losses = sum(1 for r in results if r["result"] == "LOSS")
    total  = len(results)
    win_rate = round((wins / total * 100), 2) if total > 0 else 0

    print(f"[Validator] Done. Total: {total} | Wins: {wins} | Losses: {losses} | Win Rate: {win_rate}%")
    return results


if __name__ == "__main__":
    run()
