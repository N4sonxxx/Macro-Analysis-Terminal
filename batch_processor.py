import os
import sys
import pandas as pd
from pathlib import Path
import time
from correlation_engine import analyze_event

VAULT_PATH = Path(__file__).parent
CALENDAR_FILE = VAULT_PATH / "Price Data" / "HF_Economic_Calendar.csv"
CORRELATION_DIR = VAULT_PATH / "Correlation Database"

def run_batch():
    if not CALENDAR_FILE.exists():
        print("[ERROR] HF_Economic_Calendar.csv not found.")
        return
        
    print("="*60)
    print("  Quantitative Categorical Batch Processor (ALL DATA)")
    print("="*60)
    
    # 1. Load the dataset
    df = pd.read_csv(CALENDAR_FILE, low_memory=False)
    total_events = len(df)
    
    # 2. Group by Event Name to find all unique categories
    event_counts = df['Event'].value_counts()
    
    # Filter out statistically insignificant events (e.g., events that only happened 1-3 times in 18 years)
    # Machine learning requires a decent sample size to find real patterns. 
    # We will process every event that has occurred at least 5 times.
    valid_events = event_counts[event_counts >= 5]
    
    print(f"[*] Total raw events: {total_events}")
    print(f"[*] Total unique event categories: {len(event_counts)}")
    print(f"[*] Processing {len(valid_events)} statistically significant categories (>= 5 occurrences)...")
    
    CORRELATION_DIR.mkdir(parents=True, exist_ok=True)
    
    # 3. Loop through every single valid event and build the Correlation Database
    success_count = 0
    
    for event_name, count in valid_events.items():
        safe_name = str(event_name).replace(" ", "_").replace("/", "-")
        out_path = CORRELATION_DIR / f"{safe_name}_Correlation.md"
        
        # Skip if already processed (allows pausing and resuming the batch)
        if out_path.exists():
            print(f"[-] Skipping '{event_name}' (already processed).")
            continue
            
        print(f"\n[>>] Processing: {event_name} ({count} historical occurrences)")
        try:
            # We pass a high limit to ensure it feeds all occurrences to the AI
            analyze_event(event_name, history_limit=500) 
            success_count += 1
            # Sleep briefly to respect API rate limits (avoid getting blocked)
            time.sleep(2) 
        except Exception as e:
            print(f"[ERROR] Failed to process {event_name}: {e}")
            
    print("\n" + "="*60)
    print(f"[+] BATCH COMPLETE! Successfully built {success_count} new correlation models.")
    print(f"    Check the '{CORRELATION_DIR.name}' folder!")

if __name__ == "__main__":
    run_batch()
