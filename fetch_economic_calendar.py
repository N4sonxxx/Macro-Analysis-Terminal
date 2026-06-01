"""
fetch_economic_calendar.py
--------------------------
Pulls historical Forecast vs. Actual economic calendar data from 
Financial Modeling Prep (FMP) using the provided API key.

It extracts High-Impact USD events, calculates the Economic Surprise,
and generates cleanly formatted markdown files in the News & Events folder.
"""

import os
import requests
import datetime
from pathlib import Path

# Configuration
API_KEY = "YOCFtuXuRmGDpmKGAw1nxGa0jv3r6vUL"
VAULT_PATH = Path(__file__).parent
EVENTS_DIR = VAULT_PATH / "News & Events"
INDEX_PATH = EVENTS_DIR / "Index.md"

# Fetching the last 1.5 years of data as a baseline, and projecting 30 days into the future
START_DATE = "2023-01-01"
future_date = datetime.datetime.today() + datetime.timedelta(days=30)
END_DATE = future_date.strftime("%Y-%m-%d")

def fetch_fmp_calendar(start, end, api_key):
    print(f"[*] Fetching FMP Economic Calendar from {start} to {end}...")
    url = f"https://financialmodelingprep.com/api/v3/economic_calendar?from={start}&to={end}&apikey={api_key}"
    
    try:
        response = requests.get(url, timeout=15)
        response.raise_for_status()
        data = response.json()
        print(f"[+] Retrieved {len(data)} total global events from FMP.")
        return data
    except requests.exceptions.HTTPError as e:
        if response.status_code == 403:
            print(f"[WARNING] FMP API Key is unauthorized or expired. Returning empty historical data.")
        else:
            print(f"[ERROR] Failed to fetch data: {e}")
        return []
    except Exception as e:
        print(f"[ERROR] Failed to fetch data: {e}")
        return []

def fetch_ff_upcoming():
    print("[*] Fetching Upcoming Events from Forex Factory (Free JSON)...")
    url = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"
    try:
        headers = {'User-Agent': 'Mozilla/5.0'}
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        data = response.json()
        print(f"[+] Retrieved {len(data)} events from Forex Factory this week.")
        
        # Format it to match our pipeline
        processed = []
        target_keywords = ["CPI", "Non Farm", "Fed", "FOMC", "GDP", "Inflation"]
        
        for item in data:
            if item.get("country") != "USD":
                continue
                
            event = item.get("title", "")
            impact = item.get("impact", "")
            is_target = any(kw.lower() in event.lower() for kw in target_keywords)
            
            if impact != "High" and not is_target:
                continue
                
            processed.append({
                "date": item.get("date", "").split("T")[0],
                "datetime": item.get("date", ""),
                "event": event,
                "actual": None,
                "estimate": item.get("forecast", ""),
                "previous": item.get("previous", ""),
                "surprise": "Upcoming",
                "impact": impact
            })
        print(f"[*] Filtered down to {len(processed)} high-impact USD upcoming events.")
        return processed
    except Exception as e:
        print(f"[ERROR] Failed to fetch FF data: {e}")
        return []

def filter_and_process_events(data):
    processed = []
    
    # We only care about High Impact USD events
    # Or specifically major ones like CPI, FOMC, NFP
    target_keywords = ["CPI", "Non Farm", "Fed", "FOMC", "GDP", "Inflation"]
    
    for item in data:
        currency = item.get("currency", "")
        impact = item.get("impact", "")
        event = item.get("event", "")
        
        # Must be USD
        if currency != "USD":
            continue
            
        # Must be High impact, OR contain our target keywords
        is_target = any(kw.lower() in event.lower() for kw in target_keywords)
        if impact != "High" and not is_target:
            continue
            
        # Ensure we have actual data, or it is an upcoming event
        actual = item.get("actual")
            
        estimate = item.get("estimate")
        previous = item.get("previous")
        
        # Calculate surprise
        surprise = 0
        surprise_desc = "Upcoming"
        if actual is not None and estimate is not None:
            surprise = actual - estimate
            if surprise > 0:
                surprise_desc = f"Beat forecast by {surprise:.2f}"
            elif surprise < 0:
                surprise_desc = f"Missed forecast by {abs(surprise):.2f}"
        elif actual is not None:
            surprise_desc = "In-line with expectations"
                
        # Parse date
        date_str = item.get("date", "").split(" ")[0] # Just the YYYY-MM-DD
        
        processed.append({
            "date": date_str,
            "datetime": item.get("date", ""),
            "event": event,
            "actual": actual,
            "estimate": estimate,
            "previous": previous,
            "surprise": surprise_desc,
            "impact": impact
        })
        
    print(f"[*] Filtered down to {len(processed)} high-impact USD events.")
    return processed

def generate_event_notes(events):
    new_links = []
    
    # Sort events by date ascending
    events.sort(key=lambda x: x['date'])
    
    for ev in events:
        # Create safe filename
        safe_name = ev['event'].replace(" ", "_").replace("/", "-").replace(":", "")
        filename = f"{ev['date']}_{safe_name}.md"
        filepath = EVENTS_DIR / filename
        
        # Skip if already exists so we don't overwrite user analysis
        if filepath.exists():
            continue
            
        # Do not generate markdown files for upcoming events that haven't happened yet
        if ev['actual'] is None:
            continue
            
        content = f"""# {ev['event']}

**Date**: {ev['datetime']}
**Type**: Economic Release
**Impact**: {ev['impact']}
**Currency**: USD

## Data Release (Surprise Layer)
- **Actual**: {ev['actual']}
- **Forecast/Estimate**: {ev['estimate']}
- **Previous**: {ev['previous']}
- **Surprise**: {ev['surprise']}

## Description
This is a historical macroeconomic release data point retrieved from Financial Modeling Prep. 
The Surprise metric indicates how far off the actual release was from market expectations.

## Related Price Action
- Link to Price Data: [[XAUUSD_Overview]]
- Note: Check gold price reaction for T-1 to T+5 days around {ev['date']}.

## AI Analysis Prompt Context
*(If running this through an AI, feed the Surprise metric and Date to analyze Gold volatility)*
"""
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
            
        new_links.append(f"- [[{filename.replace('.md', '')}]] : {ev['event']} ({ev['surprise']})")
        
    return new_links

def update_index(new_links):
    if not new_links:
        print("[*] No new events to add to Index.md.")
        return
        
    print("[*] Updating News & Events Index.md...")
    
    if INDEX_PATH.exists():
        with open(INDEX_PATH, "r", encoding="utf-8") as f:
            existing_content = f.read()
    else:
        existing_content = "# Macro Events Timeline\n\n"
        
    with open(INDEX_PATH, "a", encoding="utf-8") as f:
        f.write("\n### Economic Calendar (Forecast vs Actual)\n")
        f.write("\n".join(new_links))
        f.write("\n")
        
    print(f"[+] Added {len(new_links)} new event entries to the index.")

def save_upcoming_events_to_csv(events):
    import csv
    upcoming = [e for e in events if e['actual'] is None]
    if not upcoming:
        print("[*] No upcoming events found.")
        return
        
    csv_path = VAULT_PATH / "Price Data" / "FMP_Upcoming_Events.csv"
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    
    print(f"[*] Saving {len(upcoming)} upcoming events to {csv_path.name}...")
    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(["DateTime", "Currency", "Impact", "Event", "Actual", "Forecast", "Previous"])
        
        for ev in upcoming:
            dt = ev['datetime'].replace(" ", "T")
            writer.writerow([
                dt,
                "USD",
                "High Impact Expected" if ev['impact'] == "High" else ev['impact'],
                ev['event'],
                "", # actual
                ev['estimate'] if ev['estimate'] is not None else "",
                ev['previous'] if ev['previous'] is not None else ""
            ])

def main():
    print("=" * 60)
    print("  Economic Calendar Fetcher — Macro Analysis Engine")
    print("=" * 60)
    
    EVENTS_DIR.mkdir(parents=True, exist_ok=True)
    
    # 1. Try fetching historical from FMP
    raw_data = fetch_fmp_calendar(START_DATE, END_DATE, API_KEY)
    if raw_data:
        processed_events = filter_and_process_events(raw_data)
        if processed_events:
            new_links = generate_event_notes(processed_events)
            update_index(new_links)
            save_upcoming_events_to_csv(processed_events)
    
    # 2. Force fetch upcoming from Forex Factory to bypass FMP restrictions
    ff_upcoming = fetch_ff_upcoming()
    if ff_upcoming:
        save_upcoming_events_to_csv(ff_upcoming)
            
    print("\n[DONE] Economic Surprise data has been integrated into the vault.")

if __name__ == "__main__":
    main()
