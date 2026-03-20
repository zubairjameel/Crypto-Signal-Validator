"""
csv_reporter.py - Step 5
Takes the validated results list and produces:
  1. data/results.csv  — one row per signal
  2. Console summary   — win rate, avg profit, avg loss, best/worst coins
"""
import json
import os
import pandas as pd

import config


def generate_report(results: list) -> pd.DataFrame:
    """
    Accepts a list of validated result dicts and returns a formatted DataFrame.
    Also writes results.csv to disk.
    """
    os.makedirs(config.DATA_DIR, exist_ok=True)

    df = pd.DataFrame(results, columns=[
        "date", "coin", "direction", "entry_price", "target_price", "rsi_1m",
        "res_15m", "pnl_15m", "res_20m", "pnl_20m", "res_30m", "pnl_30m", "message_id"
    ])

    # Format the date column for readability
    df["date"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d %H:%M UTC")

    # Round prices for cleaner display
    df["entry_price"]  = df["entry_price"].round(6)
    df["target_price"] = df["target_price"].round(6)
    df["pnl_15m"]      = df["pnl_15m"].round(4)
    df["pnl_20m"]      = df["pnl_20m"].round(4)
    df["pnl_30m"]      = df["pnl_30m"].round(4)

    # Rename columns for the CSV output
    df = df.rename(columns={
        "date":         "Date",
        "coin":         "Coin",
        "direction":    "Direction",
        "entry_price":  "Entry Price",
        "target_price": "Target Price",
        "rsi_1m":       "RSI (1m)",
        "res_15m":      "Result (15m)",
        "pnl_15m":      "P&L % (15m)",
        "res_20m":      "Result (20m)",
        "pnl_20m":      "P&L % (20m)",
        "res_30m":      "Result (30m)",
        "pnl_30m":      "P&L % (30m)",
        "message_id":   "Message ID"
    })

    df.to_csv(config.RESULTS_CSV_FILE, index=False)
    print(f"[Reporter] CSV saved → {config.RESULTS_CSV_FILE}")

    return df


def print_summary(df: pd.DataFrame):
    """Prints a clean summary to the console."""
    total    = len(df)
    wins     = (df["Result (30m)"] == "WIN").sum()
    losses   = (df["Result (30m)"] == "LOSS").sum()
    win_rate = round(wins / total * 100, 2) if total > 0 else 0

    avg_profit = df.loc[df["Result (30m)"] == "WIN",  "P&L % (30m)"].mean()
    avg_loss   = df.loc[df["Result (30m)"] == "LOSS", "P&L % (30m)"].mean()

    # Best and worst coins by average P&L (using 30m window)
    coin_pnl   = df.groupby("Coin")["P&L % (30m)"].mean().sort_values(ascending=False)
    best_coin  = coin_pnl.idxmax()  if not coin_pnl.empty else "N/A"
    worst_coin = coin_pnl.idxmin()  if not coin_pnl.empty else "N/A"

    # Coin win rates
    coin_wins     = df[df["Result (30m)"] == "WIN"].groupby("Coin").size()
    coin_total    = df.groupby("Coin").size()
    coin_win_rate = (coin_wins / coin_total * 100).sort_values(ascending=False)

    print("\n" + "=" * 50)
    print("         ZEVRO — SIGNAL VALIDATOR REPORT")
    print("=" * 50)
    print(f"  Total Signals Analysed : {total}")
    print(f"  Wins                   : {wins}")
    print(f"  Losses                 : {losses}")
    print(f"  Win Rate               : {win_rate}%")
    print(f"  Avg Profit (wins)      : {avg_profit:.4f}%" if pd.notna(avg_profit) else "  Avg Profit (wins)      : N/A")
    print(f"  Avg Loss   (losses)    : {avg_loss:.4f}%"  if pd.notna(avg_loss)   else "  Avg Loss   (losses)    : N/A")
    print(f"  Best Coin              : {best_coin} ({coin_pnl.get(best_coin, 0):.4f}% avg P&L)")
    print(f"  Worst Coin             : {worst_coin} ({coin_pnl.get(worst_coin, 0):.4f}% avg P&L)")
    print("-" * 50)
    print("  Win Rate by RSI (30m window):")
    # Define RSI buckets
    rsi_bins = [0, 30, 50, 70, 100]
    rsi_labels = ["Below 30 (Oversold)", "30 - 50", "50 - 70", "Above 70 (Overbought)"]
    df["RSI_Bucket"] = pd.cut(df["RSI (1m)"], bins=rsi_bins, labels=rsi_labels, right=False)
    
    rsi_group = df.groupby("RSI_Bucket", observed=False)
    for label in rsi_labels:
        group_df = df[df["RSI_Bucket"] == label]
        group_total = len(group_df)
        if group_total > 0:
            group_wins = (group_df["Result (30m)"] == "WIN").sum()
            group_win_rate = (group_wins / group_total) * 100
            print(f"    {label:<21} : {group_win_rate:5.1f}%  ({group_total} signals)")
        else:
            print(f"    {label:<21} :   N/A    (0 signals)")

    print("-" * 50)
    print("  Win Rate by Coin:")
    for coin, rate in coin_win_rate.items():
        count = coin_total.get(coin, 0)
        print(f"    {coin:<10} {rate:.1f}%  ({count} signals)")
    print("=" * 50 + "\n")


def run():
    # This is called standalone; results are passed in when called from main.py
    print("[Reporter] This module is intended to be called from main.py.")
    print("[Reporter] Run main.py to execute the full pipeline.")


if __name__ == "__main__":
    run()
