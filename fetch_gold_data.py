"""
fetch_gold_data.py
------------------
Pulls XAUUSD (Gold Futures - GC=F) historical OHLCV data via yfinance
and saves two files to the Macro Analysis Engine directory:

  1. Price Data/XAUUSD_Full_Data.json   — complete dataset (all records)
  2. Price Data/XAUUSD_Overview.md      — markdown summary table + stats

Run:  python fetch_gold_data.py
"""

import json
import os
from datetime import datetime, timedelta
from pathlib import Path

# ── Config ──────────────────────────────────────────────────────────────────
TICKER       = "GC=F"           # Gold Futures (CMX)
FETCH_PERIOD = "max"            # Use "max" to get all data, or e.g. "1y", "5y", "10y"
VAULT_PATH   = Path(__file__).parent   # same directory as this script
OUTPUT_DIR   = VAULT_PATH / "Price Data"

# ── Imports (with friendly error) ────────────────────────────────────────────
try:
    import yfinance as yf
    import pandas as pd
except ImportError as e:
    print(f"\n[ERROR] Missing dependency: {e}")
    print("  Fix:  pip install yfinance pandas\n")
    raise SystemExit(1)

# ── Helpers ──────────────────────────────────────────────────────────────────
def fetch_ohlcv(ticker: str, period: str) -> pd.DataFrame:
    print(f"[*] Downloading {period} available history for {ticker} ...")
    raw = yf.download(ticker, period=period, progress=True, auto_adjust=True)
    if raw.empty:
        raise ValueError(f"No data returned for {ticker}. Check ticker or connection.")
    # Flatten MultiIndex columns if present (yfinance v0.2+)
    if isinstance(raw.columns, pd.MultiIndex):
        raw.columns = raw.columns.get_level_values(0)
    raw.index = pd.to_datetime(raw.index)
    raw.sort_index(inplace=True)
    print(f"[+] Retrieved {len(raw)} trading days.")
    return raw

def build_json_records(df: pd.DataFrame) -> list[dict]:
    records = []
    for date, row in df.iterrows():
        records.append({
            "Date":      date.strftime("%Y-%m-%d"),
            "Open":      round(float(row.get("Open",  0)), 2),
            "High":      round(float(row.get("High",  0)), 2),
            "Low":       round(float(row.get("Low",   0)), 2),
            "Close":     round(float(row.get("Close", 0)), 2),
            "Volume":    int(row.get("Volume", 0)),
        })
    return records

def save_json(records: list[dict], path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2)
    print(f"[+] JSON saved -> {path}  ({len(records)} records)")

def save_markdown_overview(df: pd.DataFrame, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)

    close      = df["Close"]
    latest     = df.index[-1]
    latest_px  = close.iloc[-1]
    start_px   = close.iloc[0]
    pct_change = ((latest_px - start_px) / start_px) * 100

    # Rolling stats
    high_52w   = close.tail(252).max()
    low_52w    = close.tail(252).min()
    avg_52w    = close.tail(252).mean()
    vol_30d    = close.pct_change().tail(30).std() * (252 ** 0.5) * 100  # annualised

    # ATH in dataset
    ath_date   = close.idxmax().strftime("%Y-%m-%d")
    ath_price  = close.max()

    # Recent 30-row table
    recent = df.tail(30)[["Open", "High", "Low", "Close", "Volume"]].copy()
    recent.index = recent.index.strftime("%Y-%m-%d")
    recent = recent.iloc[::-1]  # newest first

    table_rows = []
    for date, row in recent.iterrows():
        o, h, l, c, v = row["Open"], row["High"], row["Low"], row["Close"], row["Volume"]
        daily_rng = h - l
        table_rows.append(
            f"| {date} | {o:,.2f} | {h:,.2f} | {l:,.2f} | {c:,.2f} | {daily_rng:,.2f} | {int(v):,} |"
        )
    table_str = "\n".join(table_rows)

    md = f"""# XAUUSD – Gold Futures Price Overview

> **Ticker**: GC=F (CMX Gold Futures)  
> **Last Updated**: {datetime.now().strftime("%Y-%m-%d %H:%M UTC")}  
> **Data Range**: {df.index[0].strftime("%Y-%m-%d")} → {latest.strftime("%Y-%m-%d")} ({len(df)} trading days)

---

## 📊 Key Statistics

| Metric | Value |
|---|---|
| **Latest Close** | ${latest_px:,.2f} |
| **Period Return** | {pct_change:+.2f}% |
| **52-Week High** | ${high_52w:,.2f} |
| **52-Week Low** | ${low_52w:,.2f} |
| **52-Week Avg** | ${avg_52w:,.2f} |
| **30-Day Ann. Vol** | {vol_30d:.1f}% |
| **All-Time High (in dataset)** | ${ath_price:,.2f} on {ath_date} |

---

## 📅 Recent Price Action (Last 30 Trading Days)

| Date | Open | High | Low | Close | Range | Volume |
|---|---|---|---|---|---|---|
{table_str}

---

## 🔗 Related Notes

- [[XAUUSD_Full_Data]] – Complete JSON dataset
- [[Correlation_Framework]] – 4-step analysis methodology
- [[News & Events/Index]] – Macro event timeline

---

*Data source: Yahoo Finance (yfinance / GC=F). Prices in USD per troy ounce.*
"""

    with open(path, "w", encoding="utf-8") as f:
        f.write(md)
    print(f"[+] Markdown overview saved -> {path}")

# ── Main ─────────────────────────────────────────────────────────────────────
def main():
    print("=" * 60)
    print("  XAUUSD Data Fetcher — Macro Analysis Engine")
    print("=" * 60)

    df = fetch_ohlcv(TICKER, FETCH_PERIOD)

    json_path = OUTPUT_DIR / "XAUUSD_Full_Data.json"
    md_path   = OUTPUT_DIR / "XAUUSD_Overview.md"

    records = build_json_records(df)
    save_json(records, json_path)
    save_markdown_overview(df, md_path)

    print("\n[DONE] Files written:")
    print(f"   - {json_path}")
    print(f"   - {md_path}")
    print("=" * 60)

if __name__ == "__main__":
    main()
