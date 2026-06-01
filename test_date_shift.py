import pandas as pd
import re

cal_df = pd.read_csv('Price Data/HF_Economic_Calendar.csv', low_memory=False)

upcoming_event_names = [
    'Non-Farm Employment Change',
    'CPI y/y',
    'Core CPI m/m',
    'Federal Funds Rate',
    'PPI m/m',
    'Retail Sales m/m',
    'Unemployment Rate',
    'Core PCE Price Index m/m'
]

now = pd.Timestamp.now()
print(f"Current Date: {now.date()}")

for ev_name in upcoming_event_names:
    ev_df = cal_df[cal_df['Event'] == ev_name]
    if not ev_df.empty:
        last_row = ev_df.iloc[-1]
        detail = str(last_row.get('Detail', ''))
        match = re.search(r'Next Release:\s*([^|]+)', detail)
        if match:
            past_date_str = match.group(1).strip()
            try:
                dt = pd.to_datetime(past_date_str)
                while dt.date() < now.date():
                    # For GDP (quarterly) we would add 3 months, but none of the 8 events are GDP.
                    dt += pd.DateOffset(months=1)
                
                # Shift weekends to Monday
                if dt.weekday() == 5: dt += pd.DateOffset(days=2)
                elif dt.weekday() == 6: dt += pd.DateOffset(days=1)
                
                next_date = dt.strftime('%b %d, %Y')
            except:
                next_date = past_date_str
        else:
            next_date = 'Upcoming'
            
        print(f"{ev_name}: Extracted='{match.group(1).strip() if match else None}' -> Projected='{next_date}'")
