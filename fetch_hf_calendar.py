"""
fetch_hf_calendar.py
--------------------
Downloads the complete historical Forex Factory Economic Calendar (2007-2025)
from the open-source Hugging Face dataset: ehsanrs2/Forex_Factory_Calendar.

It filters for High-Impact USD events and structures them into the Obsidian vault.
"""

import os
import sys
import subprocess
from pathlib import Path

# Ensure dependencies are installed
def install_requirements():
    try:
        import pandas as pd
        import datasets
    except ImportError:
        print("[*] Missing required libraries. Installing 'pandas' and 'datasets'...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pandas", "datasets", "pyarrow"])
        print("[+] Libraries installed successfully.\n")

install_requirements()

import pandas as pd
from datasets import load_dataset

VAULT_PATH = Path(__file__).parent
EVENTS_DIR = VAULT_PATH / "News & Events"
INDEX_PATH = EVENTS_DIR / "Index.md"
PRICE_DATA_DIR = VAULT_PATH / "Price Data"

def fetch_and_process_calendar():
    print("=" * 60)
    print("  Hugging Face Economic Calendar Fetcher (2007 - Present)")
    print("=" * 60)
    
    print("[*] Downloading dataset from Hugging Face (ehsanrs2/Forex_Factory_Calendar)...")
    try:
        # Load the dataset
        dataset = load_dataset("ehsanrs2/Forex_Factory_Calendar")
        df = dataset['train'].to_pandas()
        print(f"[+] Downloaded {len(df)} total historical events.")
    except Exception as e:
        print(f"[ERROR] Failed to download dataset: {e}")
        return None
        
    # Standardize column names if needed
    # Expected columns: Date, Time, Currency, Impact, Event, Actual, Forecast, Previous
    
    # Filter for USD
    if 'Currency' in df.columns:
        df = df[df['Currency'] == 'USD'].copy()
    elif 'currency' in df.columns:
        df = df[df['currency'] == 'USD'].copy()
    else:
        print("[ERROR] Could not find 'Currency' column in dataset.")
        return None
        
    print(f"[*] Filtered to {len(df)} USD events.")
    
    # Filter for High Impact
    # Forex factory usually uses 'high', 'Low', 'Medium', 'Non-Economic' or similar string/color codes.
    # The ehsanrs2 dataset uses strings for impact.
    if 'Impact' in df.columns:
        df = df[df['Impact'].astype(str).str.contains('High|high|red', case=False, na=False)].copy()
    
    print(f"[*] Filtered to {len(df)} High-Impact USD events.")
    
    # Save the raw CSV for the AI
    PRICE_DATA_DIR.mkdir(parents=True, exist_ok=True)
    csv_path = PRICE_DATA_DIR / "HF_Economic_Calendar.csv"
    df.to_csv(csv_path, index=False)
    print(f"[+] Saved raw High-Impact USD dataset to: {csv_path.name}")
    
    return df

def clean_value(val):
    if pd.isna(val) or val is None:
        return "N/A"
    return str(val)

def generate_obsidian_notes(df):
    if df is None or df.empty:
        return
        
    EVENTS_DIR.mkdir(parents=True, exist_ok=True)
    
    print("[*] Generating Markdown files for Obsidian (This may take a moment for thousands of files)...")
    new_links = []
    
    # Convert to dictionary records for iteration
    records = df.to_dict('records')
    
    # Sort by date
    if 'DateTime' in df.columns:
        records.sort(key=lambda x: str(x.get('DateTime', '')))
        
    count = 0
    for row in records:
        datetime_raw = str(row.get('DateTime', 'Unknown'))
        date_raw = datetime_raw.split("T")[0] if "T" in datetime_raw else datetime_raw[:10]
        time_raw = datetime_raw.split("T")[1][:8] if "T" in datetime_raw else ""
        
        # Try to standardize date format to YYYY-MM-DD if possible
        try:
            date_safe = date_raw.replace("/", "-").replace(":", "")[:10]
        except:
            date_safe = "UnknownDate"
            
        event_name = str(row.get('Event', 'Unnamed Event'))
        safe_name = event_name.replace(" ", "_").replace("/", "-").replace(":", "").replace('"', '').replace("'", "")
        
        filename = f"{date_safe}_{safe_name}.md"
        filepath = EVENTS_DIR / filename
        
        actual = clean_value(row.get('Actual'))
        forecast = clean_value(row.get('Forecast'))
        previous = clean_value(row.get('Previous'))
        
        # We write every file to ensure the vault has the timeline
        content = f"""# {event_name}

**Date**: {date_raw} {time_raw}
**Type**: Economic Release
**Impact**: High
**Currency**: USD

## Data Release (Surprise Layer)
- **Actual**: {actual}
- **Forecast/Estimate**: {forecast}
- **Previous**: {previous}

## Description
This is a historical macroeconomic release retrieved from the Forex Factory Historical Dataset (2007-2025).

## Related Price Action
- Link to Price Data: [[XAUUSD_Overview]]
- Note: Check gold price reaction for T-1 to T+5 days around {date_raw}.

## AI Analysis Prompt Context
*(Feed this Forecast vs Actual data into NIM AI to analyze Gold volatility)*
"""
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
            
        new_links.append(f"- [[{filename.replace('.md', '')}]] : {event_name} (Actual: {actual} | Forecast: {forecast})")
        count += 1
            
    # Update Index
    print("[*] Updating Index.md...")
    if INDEX_PATH.exists():
        with open(INDEX_PATH, "r", encoding="utf-8") as f:
            existing = f.read()
    else:
        existing = "# Macro Events Timeline\n\n"
        
    with open(INDEX_PATH, "a", encoding="utf-8") as f:
        f.write("\n### Forex Factory Historical Events (USD High-Impact)\n")
        f.write("\n".join(new_links))
        f.write("\n")
        
    print(f"[+] Added {count} new event entries to the Index.")

def main():
    df = fetch_and_process_calendar()
    generate_obsidian_notes(df)
    print("\n[DONE] Historical Forex Factory data successfully integrated into the Macro Analysis Engine!")

if __name__ == "__main__":
    main()
