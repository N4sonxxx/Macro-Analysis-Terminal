"""
fetch_macro_layer.py
--------------------
Downloads baseline macroeconomic data directly from FRED (Federal Reserve Economic Data).
This bypasses the need for an API key by downloading the public CSV exports.

Data fetched:
- CPIAUCSL: Consumer Price Index (Inflation)
- PAYEMS: Non-Farm Payrolls (Employment)
- FEDFUNDS: Federal Funds Effective Rate (Interest Rates)
"""

import pandas as pd
from pathlib import Path
import datetime

OUTPUT_DIR = Path(__file__).parent / "Price Data"

FRED_SERIES = {
    "CPI": "CPIAUCSL",
    "NFP": "PAYEMS",
    "FEDFUNDS": "FEDFUNDS"
}

def fetch_fred_csv(series_id, name):
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"
    print(f"[*] Downloading {name} ({series_id}) from FRED...")
    
    try:
        import requests
        import io
        # Use requests with a strict timeout so it doesn't hang if FRED drops the connection
        response = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=5)
        response.raise_for_status()
        
        df = pd.read_csv(io.StringIO(response.text), parse_dates=["DATE"], index_col="DATE")
        df.rename(columns={series_id: name}, inplace=True)
        df[name] = pd.to_numeric(df[name], errors='coerce')
        print(f"    [+] {name} retrieved: {len(df)} records. Latest date: {df.index[-1].strftime('%Y-%m-%d')}")
        return df
    except Exception as e:
        print(f"    [ERROR] Failed to fetch {name}: {e}")
        return pd.DataFrame()

def main():
    print("=" * 60)
    print("  Macro Layer Data Fetcher — Macro Analysis Engine")
    print("=" * 60)
    
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    dataframes = []
    
    # Fetch all series
    for name, series_id in FRED_SERIES.items():
        df = fetch_fred_csv(series_id, name)
        if not df.empty:
            dataframes.append(df)
            
    if not dataframes:
        print("[ERROR] No data fetched. Exiting.")
        return
        
    # Merge all macro data on the DATE index
    print("\n[*] Merging macroeconomic datasets...")
    macro_df = pd.concat(dataframes, axis=1)
    
    # Forward-fill data to ensure we have values across months
    # (Since FRED data is usually reported on the 1st of the month)
    macro_df.ffill(inplace=True)
    
    # Drop rows where all data is missing (very old dates before reporting started)
    macro_df.dropna(how='all', inplace=True)
    
    # Calculate some basic momentum metrics (Month-over-Month changes)
    print("[*] Calculating Month-over-Month momentum indicators...")
    macro_df['CPI_MoM_%'] = macro_df['CPI'].pct_change() * 100
    macro_df['NFP_Change'] = macro_df['NFP'].diff() # PAYEMS is in thousands
    macro_df['FEDFUNDS_Change'] = macro_df['FEDFUNDS'].diff()
    
    # Save the dataset
    out_file = OUTPUT_DIR / "Macro_Layer_Data.csv"
    macro_df.to_csv(out_file)
    print(f"\n[DONE] Macro layer dataset saved -> {out_file}")
    
    # Print a preview
    print("\n[Preview of last 5 months]:")
    print(macro_df.tail(5).round(2))

if __name__ == "__main__":
    main()
