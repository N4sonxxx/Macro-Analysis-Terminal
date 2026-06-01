import json
import pandas as pd

# Check encoded columns for event names
with open('models/encoded_columns.json', 'r') as f:
    cols = json.load(f)

print("=== Event type columns in model ===")
event_cols = [c for c in cols if c.startswith('event_type_')]
for c in sorted(event_cols):
    print(" ", c)

print("\n=== Event names in CSV ===")
df = pd.read_csv('Price Data/HF_Economic_Calendar.csv', low_memory=False)
print(df['Event'].value_counts().head(30).to_string())
