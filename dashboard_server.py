"""
dashboard_server.py
--------------------
Backend API server for the Macro Analysis Engine Dashboard.
Reads local files and exposes them as JSON endpoints for the
frontend to consume. Also orchestrates running the full pipeline.

Usage:
    python dashboard_server.py
    Then open http://localhost:5000 in your browser.
"""

import sys
import json
import subprocess
from pathlib import Path
from datetime import datetime

def install_requirements():
    try:
        import flask
    except ImportError:
        print("[*] Installing Flask...")
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', 'flask', 'flask-cors'])
        print("[+] Flask installed.\n")

install_requirements()

from flask import Flask, jsonify, send_from_directory, request
from flask_cors import CORS
import pandas as pd
import json

app = Flask(__name__, static_folder='dashboard_static')
CORS(app)

VAULT_PATH     = Path(__file__).parent
GOLD_FILE      = VAULT_PATH / "Price Data" / "XAUUSD_Full_Data.json"
PATTERN_FILE   = VAULT_PATH / "pattern_library.json"
MATCH_FILE     = VAULT_PATH / "models" / "last_match.json"
ANALYSIS_DIR   = VAULT_PATH / "Analysis & Predictions"
FEATURE_FILE   = VAULT_PATH / "Price Data" / "feature_matrix.csv"

# ── helpers ───────────────────────────────────────────────────────────────────

def load_gold_data(days=180):
    with open(GOLD_FILE, 'r') as f:
        data = json.load(f)
    df = pd.DataFrame(data)
    df['Date'] = pd.to_datetime(df['Date'])
    df = df.sort_values('Date').tail(days)
    return df

def load_latest_analysis():
    files = sorted(ANALYSIS_DIR.glob("*.md"), key=lambda f: f.stat().st_mtime, reverse=True)
    if not files:
        return None
    with open(files[0], 'r', encoding='utf-8') as f:
        return {"filename": files[0].name, "content": f.read()}

def load_match_data():
    if not MATCH_FILE.exists():
        return None
    with open(MATCH_FILE, 'r') as f:
        return json.load(f)

# ── API routes ────────────────────────────────────────────────────────────────

@app.route('/api/status')
def api_status():
    df = load_gold_data(5)
    latest = df.iloc[-1]
    prev   = df.iloc[-2]
    change = ((latest['Close'] - prev['Close']) / prev['Close']) * 100
    match  = load_match_data()
    analysis_files = sorted(ANALYSIS_DIR.glob("*.md"), key=lambda f: f.stat().st_mtime, reverse=True)

    return jsonify({
        'gold_price':       round(float(latest['Close']), 2),
        'gold_change_pct':  round(float(change), 2),
        'gold_date':        str(latest['Date'].date()),
        'prediction':       match['situation']['as_of_date'] if match else None,
        'last_event':       match['event_type'] if match else "None",
        'analysis_count':   len(analysis_files),
        'pattern_count':    343,
        'data_years':       18,
    })

@app.route('/api/gold-chart')
def api_gold_chart():
    days = int(request.args.get('days', 180))
    df = load_gold_data(days)
    return jsonify({
        'dates':  df['Date'].dt.strftime('%Y-%m-%d').tolist(),
        'prices': df['Close'].round(2).tolist(),
        'highs':  df['High'].round(2).tolist(),
        'lows':   df['Low'].round(2).tolist(),
    })

@app.route('/api/analysis')
def api_analysis():
    data = load_latest_analysis()
    match = load_match_data()
    if not data:
        return jsonify({'error': 'No analysis found. Run case_matcher.py + reasoning_engine.py first.'}), 404

    # Parse key fields from markdown
    content = data['content']
    prediction  = 'MISS' if 'MISS' in content[:500] else 'BEAT' if 'BEAT' in content[:500] else 'INLINE'
    confidence  = None
    for line in content.split('\n'):
        if 'Confidence' in line and '%' in line:
            try:
                confidence = float(line.split('**')[3].replace('%', '').strip().split('(')[0].strip())
            except:
                pass

    avg_t1 = match['matches'][0].get('gold_reaction', {}).get('avg_t1', 0) if match and match.get('matches') else 0
    avg_t5 = match['matches'][0].get('gold_reaction', {}).get('avg_t5', 0) if match and match.get('matches') else 0

    return jsonify({
        'filename':   data['filename'],
        'content':    data['content'],
        'prediction': prediction,
        'confidence': confidence,
        'event_type': match['event_type'] if match else 'Unknown',
        'as_of_date': match['situation']['as_of_date'] if match else None,
        'gold_price': match['situation']['gold_price'] if match else None,
        'situation':  match['situation'] if match else {},
    })

@app.route('/api/analysis-file')
def api_analysis_file():
    filename = request.args.get('filename')
    if not filename:
        return jsonify({'error': 'Filename is required'}), 400
        
    filepath = ANALYSIS_DIR / filename
    if not filepath.exists() or not filepath.is_file():
        return jsonify({'error': 'File not found'}), 404
        
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        return jsonify({'filename': filename, 'content': content})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/patterns')
def api_patterns():
    match = load_match_data()
    if not match:
        return jsonify({'error': 'No match data. Run case_matcher.py first.'}), 404
    matches = match.get('matches', [])

    simplified = []
    for m in matches[:15]:
        gold_r = m.get('gold_reaction', {})
        simplified.append({
            'pattern_id':  m.get('pattern_id'),
            'n_events':    m.get('n_events'),
            'top_outcome': m.get('top_outcome'),
            'confidence':  round(m.get('confidence', 0) * 100, 1),
            'similarity':  round(m.get('similarity_score', 0) * 100, 1),
            'avg_t1':      round(gold_r.get('avg_t1', 0) if isinstance(gold_r, dict) else 0, 2),
            'avg_t5':      round(gold_r.get('avg_t5', 0) if isinstance(gold_r, dict) else 0, 2),
            'vol_regime':  m.get('vol_regime', '?'),
        })
    return jsonify({'patterns': simplified, 'situation': match.get('situation', {})})

@app.route('/api/run-pipeline', methods=['POST'])
def api_run_pipeline():
    """Trigger the full Case Matcher + Reasoning Engine pipeline for a given event."""
    body = request.get_json()
    event = body.get('event', 'Non-Farm Employment Change')

    try:
        # Run case_matcher
        subprocess.run(
            [sys.executable, str(VAULT_PATH / 'case_matcher.py'), '--event', event],
            cwd=str(VAULT_PATH), timeout=120, check=True
        )
        # Run reasoning_engine
        subprocess.run(
            [sys.executable, str(VAULT_PATH / 'reasoning_engine.py'), '--save-only'],
            cwd=str(VAULT_PATH), timeout=120, check=True
        )
        return jsonify({'status': 'success', 'event': event})
    except subprocess.CalledProcessError as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/sync-calendar', methods=['POST'])
def api_sync_calendar():
    try:
        subprocess.run(
            [sys.executable, str(VAULT_PATH / 'fetch_economic_calendar.py')],
            cwd=str(VAULT_PATH), timeout=120, check=True
        )
        return jsonify({'status': 'success'})
    except subprocess.CalledProcessError as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/analysis-list')
def api_analysis_list():
    files = sorted(ANALYSIS_DIR.glob("*.md"), key=lambda f: f.stat().st_mtime, reverse=True)
    items = []
    for f in files[:20]:
        items.append({'filename': f.name, 'date': datetime.fromtimestamp(f.stat().st_mtime).strftime('%Y-%m-%d %H:%M')})
    return jsonify({'analyses': items})

@app.route('/api/calendar-events')
def api_calendar_events():
    """
    Returns a Forex Factory-style calendar combining:
    - Recent historical events from the HF dataset (last 60 days) with real Actual data
    - Upcoming known USD events marked as PENDING with AI predictions if available
    """
    import re

    CALENDAR_FILE = VAULT_PATH / "Price Data" / "HF_Economic_Calendar.csv"
    cal_df = pd.read_csv(CALENDAR_FILE, low_memory=False)

    # Parse dates
    if 'DateTime' in cal_df.columns:
        cal_df['ParsedDate'] = pd.to_datetime(
            cal_df['DateTime'].str.split('T').str[0], errors='coerce'
        )
    else:
        cal_df['ParsedDate'] = pd.to_datetime(cal_df.get('Date', ''), errors='coerce')

    # Get last 90 days of events from the latest available data
    if not cal_df.empty and 'ParsedDate' in cal_df.columns:
        latest_date = cal_df['ParsedDate'].max()
        if pd.isnull(latest_date):
            latest_date = pd.Timestamp.now()
    else:
        latest_date = pd.Timestamp.now()
        
    cutoff = latest_date - pd.Timedelta(days=90)
    recent = cal_df[cal_df['ParsedDate'] >= cutoff].copy()
    recent = recent.sort_values('ParsedDate', ascending=False)

    # Build a lookup of AI predictions from saved analysis markdown files
    predictions_lookup = {}
    if ANALYSIS_DIR.exists():
        for md_file in ANALYSIS_DIR.glob("*.md"):
            content = md_file.read_text(encoding='utf-8')
            # Extract event name from filename: YYYY-MM-DD_Event_Name_Analysis.md
            parts = md_file.stem.replace('_Analysis', '').split('_', 1)
            if len(parts) == 2:
                safe_key = parts[1].lower()
                pred = 'MISS' if '**MISS**' in content or 'Prediction** | **MISS' in content else \
                       'BEAT' if '**BEAT**' in content or 'Prediction** | **BEAT' in content else 'INLINE'
                conf_match = re.search(r'\*\*(\d+\.?\d*)%\*\*.*confidence', content)
                conf = conf_match.group(1) if conf_match else None
                predictions_lookup[safe_key] = {
                    'prediction': pred,
                    'confidence': conf,
                    'file': md_file.name
                }

    events = []
    for _, row in recent.head(200).iterrows():
        event_name = str(row.get('Event', ''))
        actual = str(row.get('Actual', ''))
        forecast = str(row.get('Forecast', ''))
        previous = str(row.get('Previous', ''))
        date_val = row['ParsedDate']

        # Determine impact colour
        impact_raw = str(row.get('Impact', '')).lower()
        impact = 'high' if 'high' in impact_raw else 'medium' if 'medium' in impact_raw else 'low'

        # Surprise direction
        surprise = None
        try:
            a = float(str(actual).replace('%','').replace('K','000').replace('M','000000').replace(',',''))
            f = float(str(forecast).replace('%','').replace('K','000').replace('M','000000').replace(',',''))
            surprise = 'beat' if a > f else 'miss' if a < f else 'inline'
        except:
            pass

        # Look up AI prediction
        safe_key = event_name.replace(' ', '_').replace('/', '-').lower()
        ai_pred = predictions_lookup.get(safe_key, None)

        # Gold reaction from feature_matrix if available
        gold_t1 = None
        gold_t5 = None

        events.append({
            'date':       date_val.strftime('%b %d, %Y') if not pd.isnull(date_val) else '—',
            'time':       str(row.get('DateTime', '')).split('T')[1][:5] if 'T' in str(row.get('DateTime','')) else '—',
            'currency':   str(row.get('Currency', 'USD')),
            'impact':     impact,
            'event':      event_name,
            'actual':     actual if actual not in ['nan', 'None', ''] else '—',
            'forecast':   forecast if forecast not in ['nan', 'None', ''] else '—',
            'previous':   previous if previous not in ['nan', 'None', ''] else '—',
            'surprise':   surprise,
            'ai_prediction': ai_pred['prediction'] if ai_pred else None,
            'ai_confidence': ai_pred['confidence'] if ai_pred else None,
            'analysis_file': ai_pred['file'] if ai_pred else None,
            'status':     'released',
        })

    # Load real upcoming events from the FMP API output if available
    upcoming_csv_path = VAULT_PATH / "Price Data" / "FMP_Upcoming_Events.csv"
    if upcoming_csv_path.exists():
        try:
            up_df = pd.read_csv(upcoming_csv_path, low_memory=False)
            
            up_events_to_add = []
            for _, row in up_df.iterrows():
                ev_name = str(row.get('Event', ''))
                safe_key = ev_name.replace(' ', '_').replace('/', '-').lower()
                ai_pred = predictions_lookup.get(safe_key, None)
                
                raw_dt = str(row.get('DateTime', ''))
                if 'T' in raw_dt:
                    date_part = raw_dt.split('T')[0]
                    time_part = raw_dt.split('T')[1][:5]
                else:
                    date_part = raw_dt
                    time_part = '—'
                
                try:
                    display_date = pd.to_datetime(date_part).strftime('%b %d, %Y')
                except:
                    display_date = date_part
                
                forecast = str(row.get('Forecast', ''))
                previous = str(row.get('Previous', ''))
                
                impact_raw = str(row.get('Impact', '')).lower()
                impact = 'high' if 'high' in impact_raw else 'medium' if 'medium' in impact_raw else 'low'
                
                up_events_to_add.append({
                    'date':           display_date,
                    'time':           time_part,
                    'currency':       str(row.get('Currency', 'USD')),
                    'impact':         impact,
                    'event':          ev_name,
                    'actual':         '—',
                    'forecast':       forecast if forecast not in ['nan', 'None', ''] else '—',
                    'previous':       previous if previous not in ['nan', 'None', ''] else '—',
                    'surprise':       None,
                    'ai_prediction':  ai_pred['prediction'] if ai_pred else 'Pending',
                    'ai_confidence':  ai_pred['confidence'] if ai_pred else None,
                    'analysis_file':  ai_pred['file'] if ai_pred else None,
                    'status':         'upcoming'
                })
            # Project the 8 major events forward to fill the rest of the year up to Dec 31, 2026
            end_of_year = pd.to_datetime('2026-12-31')
            upcoming_event_names = [
                'Non-Farm Employment Change', 'CPI y/y', 'Core CPI m/m', 
                'Federal Funds Rate', 'PPI m/m', 'Retail Sales m/m', 
                'Unemployment Rate', 'Core PCE Price Index m/m'
            ]
            
            projected_events = []
            ff_events_dates = {}
            for ev in up_events_to_add:
                try:
                    dt_month = pd.to_datetime(ev['date']).strftime('%Y-%m')
                    ff_events_dates[(ev['event'], dt_month)] = True
                except:
                    pass
                    
            for ev_name in upcoming_event_names:
                ev_df = cal_df[cal_df['Event'] == ev_name]
                if not ev_df.empty:
                    last_row = ev_df.iloc[-1]
                    detail = str(last_row.get('Detail', ''))
                    
                    # Extract last known values to populate the future projected rows
                    actual_val = str(last_row.get('Actual', ''))
                    forecast_val = str(last_row.get('Forecast', ''))
                    prev_placeholder = actual_val if actual_val not in ['nan', 'None', ''] else '—'
                    fcst_placeholder = forecast_val if forecast_val not in ['nan', 'None', ''] else '—'
                    time_val = str(last_row.get('DateTime', '')).split('T')[1][:5] if 'T' in str(last_row.get('DateTime','')) else '—'
                    
                    match = re.search(r'Next Release:\s*([^|]+)', detail)
                    if match:
                        past_date_str = match.group(1).strip()
                        try:
                            dt = pd.to_datetime(past_date_str)
                            now = pd.Timestamp.now()
                            occurrences_found = 0
                            
                            while dt <= end_of_year:
                                if dt.date() >= now.date():
                                    proj_dt = dt
                                    if proj_dt.weekday() == 5: proj_dt += pd.DateOffset(days=2)
                                    elif proj_dt.weekday() == 6: proj_dt += pd.DateOffset(days=1)
                                    
                                    month_key = proj_dt.strftime('%Y-%m')
                                    
                                    if ff_events_dates.get((ev_name, month_key)):
                                        occurrences_found += 1
                                    else:
                                        safe_key = ev_name.replace(' ', '_').replace('/', '-').lower()
                                        ai_pred = predictions_lookup.get(safe_key, None)
                                        
                                        if occurrences_found == 0:
                                            use_prev = prev_placeholder
                                            use_fcst = fcst_placeholder
                                            use_ai_pred = ai_pred['prediction'] if ai_pred else 'Pending'
                                            use_ai_conf = ai_pred['confidence'] if ai_pred else None
                                            use_ai_file = ai_pred['file'] if ai_pred else None
                                        else:
                                            use_prev = '—'
                                            use_fcst = '—'
                                            use_ai_pred = '—'
                                            use_ai_conf = None
                                            use_ai_file = None
                                        
                                        projected_events.append({
                                            'date':           proj_dt.strftime('%b %d, %Y'),
                                            'time':           time_val,
                                            'currency':       str(last_row.get('Currency', 'USD')),
                                            'impact':         'high',
                                            'event':          ev_name,
                                            'actual':         '—',
                                            'forecast':       use_fcst,
                                            'previous':       use_prev,
                                            'surprise':       None,
                                            'ai_prediction':  use_ai_pred,
                                            'ai_confidence':  use_ai_conf,
                                            'analysis_file':  use_ai_file,
                                            'status':         'upcoming',
                                            'sort_date':      proj_dt
                                        })
                                        occurrences_found += 1
                                dt += pd.DateOffset(months=1)
                        except:
                            pass

            projected_events = sorted(projected_events, key=lambda x: x['sort_date'])
            for pe in projected_events:
                del pe['sort_date']

            # Combine all events
            events = up_events_to_add + projected_events + events
            
        except Exception as e:
            print(f"Error loading upcoming events: {e}")

    # Global sort: furthest into the future at the top, going backwards in time
    def parse_event_datetime(ev):
        try:
            dt_str = ev.get('date', '')
            time_str = ev.get('time', '')
            if time_str and time_str != '—':
                return pd.to_datetime(dt_str + ' ' + time_str)
            return pd.to_datetime(dt_str)
        except:
            return pd.Timestamp.min

    events.sort(key=parse_event_datetime, reverse=True)

    return jsonify({'events': events})

@app.route('/')
def index():
    return send_from_directory('dashboard_static', 'index.html')

if __name__ == '__main__':
    print("=" * 55)
    print("  Macro Analysis Engine - Dashboard Server")
    print("  Open -> http://localhost:5000")
    print("=" * 55)
    app.run(debug=False, port=5000)
