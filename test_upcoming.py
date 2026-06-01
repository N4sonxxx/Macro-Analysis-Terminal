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

upcoming_events = []
for ev_name in upcoming_event_names:
    ev_df = cal_df[cal_df['Event'] == ev_name]
    if not ev_df.empty:
        last_row = ev_df.iloc[-1]
        
        # Extract next release date
        detail = str(last_row.get('Detail', ''))
        match = re.search(r'Next Release:\s*([^|]+)', detail)
        next_date = match.group(1).strip() if match else 'Upcoming'
        
        # The previous value for the upcoming event is the actual value of the last event
        actual_val = str(last_row.get('Actual', ''))
        previous_val = actual_val if actual_val and actual_val != 'nan' else '—'
        
        upcoming_events.append({
            'date': next_date,
            'time': 'TBD',
            'currency': str(last_row.get('Currency', 'USD')),
            'impact': 'high',
            'event': ev_name,
            'actual': '—',
            'forecast': '—',
            'previous': previous_val,
            'surprise': None,
            'ai_prediction': 'Pending',
            'status': 'upcoming'
        })

print(upcoming_events)
