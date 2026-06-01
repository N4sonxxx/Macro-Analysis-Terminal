import os
import sys
import json
import argparse
from pathlib import Path
from datetime import datetime, timedelta

def install_requirements():
    try:
        import openai
        import pandas as pd
        import pydantic
    except ImportError:
        print("[*] Missing required libraries. Installing 'openai', 'pandas', and 'pydantic'...")
        import subprocess
        subprocess.check_call([sys.executable, "-m", "pip", "install", "openai", "pandas", "pydantic"])
        print("[+] Libraries installed successfully.\n")

install_requirements()

import pandas as pd
from openai import OpenAI

# Constants
API_KEY = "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"
MODEL = "meta/llama-3.3-70b-instruct"
BASE_URL = "https://integrate.api.nvidia.com/v1"

VAULT_PATH = Path(__file__).parent
PRICE_FILE = VAULT_PATH / "Price Data" / "XAUUSD_Full_Data.json"
CALENDAR_FILE = VAULT_PATH / "Price Data" / "HF_Economic_Calendar.csv"
CORRELATION_DIR = VAULT_PATH / "Correlation Database"

def load_data():
    if not PRICE_FILE.exists() or not CALENDAR_FILE.exists():
        print("[ERROR] Required data files not found in 'Price Data/' directory.")
        sys.exit(1)
        
    print("[*] Loading historical data...")
    # Load Gold Data
    with open(PRICE_FILE, 'r') as f:
        gold_raw = json.load(f)
    gold_df = pd.DataFrame(gold_raw)
    gold_df['Date'] = pd.to_datetime(gold_df['Date'])
    gold_df.set_index('Date', inplace=True)
    
    # Load Calendar Data
    cal_df = pd.read_csv(CALENDAR_FILE, low_memory=False)
    
    # HF Dataset uses DateTime column. E.g. "2007-01-03T18:30:00+03:30"
    if 'DateTime' in cal_df.columns:
        cal_df['DateRaw'] = cal_df['DateTime'].apply(lambda x: str(x).split("T")[0] if isinstance(x, str) else x)
    elif 'Date' in cal_df.columns:
        cal_df['DateRaw'] = cal_df['Date']
    else:
        print("[ERROR] No Date or DateTime column in calendar CSV.")
        sys.exit(1)
        
    cal_df['Date'] = pd.to_datetime(cal_df['DateRaw'], errors='coerce')
    
    return gold_df, cal_df

def get_price_reaction(gold_df, target_date, window_days=5):
    # Find the closest trading day on or after the event
    mask = gold_df.index >= target_date
    future_data = gold_df[mask]
    
    if len(future_data) == 0:
        return None
        
    # T0 is the day of the event (or next trading day)
    t0_date = future_data.index[0]
    t0_price = future_data.iloc[0]['Close']
    
    reactions = {"T0_Price": t0_price}
    
    # Get T+1 to T+5
    for i in range(1, window_days + 1):
        if i < len(future_data):
            t_price = future_data.iloc[i]['Close']
            pct_change = ((t_price - t0_price) / t0_price) * 100
            reactions[f"T+{i}_Change_%"] = round(pct_change, 2)
        else:
            reactions[f"T+{i}_Change_%"] = "N/A"
            
    return reactions

def analyze_event(event_name, history_limit=20):
    gold_df, cal_df = load_data()
    
    # Filter for event
    event_history = cal_df[cal_df['Event'].astype(str).str.contains(event_name, case=False, na=False)].copy()
    
    if len(event_history) == 0:
        print(f"[-] No events found matching: {event_name}")
        return
        
    event_history.sort_values(by='Date', ascending=False, inplace=True)
    recent_events = event_history.head(history_limit)
    
    print(f"[*] Found {len(event_history)} total occurrences. Assembling context for the {len(recent_events)} most recent...")
    
    analysis_payload = []
    
    for _, row in recent_events.iterrows():
        date_obj = row['Date']
        if pd.isnull(date_obj):
            continue
            
        reaction = get_price_reaction(gold_df, date_obj)
        
        event_data = {
            "Date": str(date_obj.date()),
            "Actual": str(row.get('Actual', 'N/A')),
            "Forecast": str(row.get('Forecast', 'N/A')),
            "Previous": str(row.get('Previous', 'N/A')),
            "Gold_Reaction": reaction
        }
        analysis_payload.append(event_data)
        
    if not analysis_payload:
        print("[-] Could not map any events to Gold price history.")
        return
        
    print(f"[*] Requesting pattern recognition from NVIDIA NIM ({MODEL})...")
    
    client = OpenAI(
        base_url=BASE_URL,
        api_key=API_KEY
    )
    
    prompt = f"""
    You are an expert quantitative macro analyst. Your job is to analyze the historical relationship between macroeconomic data prints and Gold (XAUUSD) prices.
    
    Event Name: {event_name}
    
    Below is a batch of historical data for this event. For each date, you are provided the Actual, Forecast, and Previous data points, along with the percentage change in the price of Gold over the subsequent 5 trading days (T+1 to T+5).
    
    Historical Data:
    {json.dumps(analysis_payload, indent=2)}
    
    Analyze the patterns deeply. Does Gold consistently drop when Actual > Forecast? Is the reaction immediate (T+1) or delayed? What is the predictive mathematical edge?
    """
    
    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": "You are a quantitative AI. You must respond strictly in valid JSON matching the requested schema. DO NOT output any reasoning, chain of thought, or introductory text. Output ONLY the raw JSON object."},
                {"role": "user", "content": prompt + "\n\nCRITICAL: You must output ONLY a raw, valid JSON object containing strictly these keys: 'event_name', 'historical_edge', 'volatility_profile', 'predictive_mechanics'. Do not include any text before or after the JSON."}
            ],
            temperature=0.1,
            max_tokens=4096,
            response_format={"type": "json_object"}
        )
        
        result_text = response.choices[0].message.content.strip()
        
        # Clean up any potential markdown formatting the AI might still inject
        import re
        
        # Try to find a JSON block using regex if the model output conversational text
        json_match = re.search(r'\{[\s\S]*\}', result_text)
        if json_match:
            result_text = json_match.group(0)
            
        try:
            result_json = json.loads(result_text)
        except json.JSONDecodeError:
            print(f"[ERROR] Failed to parse JSON. Raw API response was:\n{result_text}")
            return
            
        # Save to Markdown
        CORRELATION_DIR.mkdir(parents=True, exist_ok=True)
        safe_name = event_name.replace(" ", "_").replace("/", "-")
        out_path = CORRELATION_DIR / f"{safe_name}_Correlation.md"
        
        md_content = f"# AI Correlation Analysis: {event_name}\n\n"
        md_content += f"**Model Used**: `{MODEL}`\n"
        md_content += f"**Events Analyzed**: {len(analysis_payload)} historical prints\n\n"
        
        md_content += f"## Historical Edge\n{result_json.get('historical_edge', 'N/A')}\n\n"
        md_content += f"## Volatility Profile\n{result_json.get('volatility_profile', 'N/A')}\n\n"
        md_content += f"## Predictive Mechanics\n{result_json.get('predictive_mechanics', 'N/A')}\n\n"
        
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(md_content)
            
        print(f"[+] SUCCESS! Analysis saved to: {out_path.name}")
        
    except Exception as e:
        print(f"[ERROR] NIM API Request failed: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Correlation Engine: Analyze Macro Events vs Gold Price.")
    parser.add_argument("--event", type=str, default="Non-Farm Employment Change", help="The name of the event to analyze (e.g. 'CPI', 'ISM').")
    parser.add_argument("--limit", type=int, default=20, help="Number of recent historical events to feed the AI.")
    args = parser.parse_args()
    
    analyze_event(args.event, args.limit)
