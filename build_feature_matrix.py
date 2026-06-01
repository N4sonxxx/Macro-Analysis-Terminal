"""
build_feature_matrix.py
------------------------
LAYER 1 → LAYER 2 of the Macro Analysis Engine.

Takes the raw Gold daily data + HF Economic Calendar and builds
a comprehensive Feature Matrix, then compresses it into a Pattern
Library using KMeans clustering — exactly as described in plan.md.

Output:
  - Price Data/feature_matrix.csv   (one row per macro event, all features)
  - pattern_library.json            (compressed ~300-500 patterns)
  - models/kmeans_model.pkl         (saved KMeans model for case_matcher)
  - models/scaler.pkl               (saved StandardScaler for case_matcher)
  - models/encoded_columns.json     (column schema for consistent encoding)
"""

import os
import pickle
import sys
import json
import warnings
from pathlib import Path

warnings.filterwarnings('ignore')

# ── dependency installer ────────────────────────────────────────────────────
def install_requirements():
    required = ['pandas', 'numpy', 'scikit-learn']
    missing = []
    for pkg in required:
        try:
            __import__(pkg.replace('-', '_'))
        except ImportError:
            missing.append(pkg)
    if missing:
        print(f"[*] Installing missing libraries: {missing}")
        import subprocess
        subprocess.check_call([sys.executable, '-m', 'pip', 'install'] + missing)
        print("[+] Libraries installed.\n")

install_requirements()

import pandas as pd
import numpy as np
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

# ── paths ───────────────────────────────────────────────────────────────────
VAULT_PATH     = Path(__file__).parent
GOLD_FILE      = VAULT_PATH / "Price Data" / "XAUUSD_Full_Data.json"
CALENDAR_FILE  = VAULT_PATH / "Price Data" / "HF_Economic_Calendar.csv"
FEATURE_FILE   = VAULT_PATH / "Price Data" / "feature_matrix.csv"
PATTERN_FILE   = VAULT_PATH / "pattern_library.json"

# ── technical indicator helpers ─────────────────────────────────────────────

def calc_atr(df: pd.DataFrame, window: int = 14) -> pd.Series:
    """Average True Range over a rolling window."""
    high = df['High']
    low  = df['Low']
    prev_close = df['Close'].shift(1)
    tr = pd.concat([
        high - low,
        (high - prev_close).abs(),
        (low  - prev_close).abs()
    ], axis=1).max(axis=1)
    return tr.rolling(window=window).mean()


def calc_rsi(series: pd.Series, window: int = 14) -> pd.Series:
    """Relative Strength Index."""
    delta = series.diff()
    gain  = delta.clip(lower=0).rolling(window=window).mean()
    loss  = (-delta.clip(upper=0)).rolling(window=window).mean()
    rs    = gain / loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))


def calc_sma(series: pd.Series, window: int = 200) -> pd.Series:
    return series.rolling(window=window).mean()


# ── feature extraction ───────────────────────────────────────────────────────

def build_feature_matrix(gold_df: pd.DataFrame, cal_df: pd.DataFrame) -> pd.DataFrame:
    """For every event in cal_df, extract daily-resolution Gold features
    and calculate the post-event Gold reaction."""

    # Pre-compute full time-series indicators once
    gold_df = gold_df.sort_index()
    gold_df['ATR14']  = calc_atr(gold_df, 14)
    gold_df['RSI14']  = calc_rsi(gold_df['Close'], 14)
    gold_df['SMA200'] = calc_sma(gold_df['Close'], 200)

    rows = []

    for _, ev in cal_df.iterrows():
        ev_date = ev['Date']
        if pd.isnull(ev_date):
            continue

        # Find the nearest trading day on or before the event date
        past_days = gold_df.index[gold_df.index <= ev_date]
        if len(past_days) < 6:      # need at least 6 days of history
            continue

        t0_idx = gold_df.index.get_loc(past_days[-1])   # index position of T-0

        # ── pre-event returns ──────────────────────────────────────────────
        def pre_return(n_days_back: int) -> float:
            start_idx = t0_idx - n_days_back
            if start_idx < 0:
                return np.nan
            start_price = gold_df.iloc[start_idx]['Close']
            end_price   = gold_df.iloc[t0_idx]['Close']
            return ((end_price - start_price) / start_price) * 100

        pre_1d = pre_return(1)
        pre_3d = pre_return(3)
        pre_5d = pre_return(5)

        # ── indicators at T-0 ─────────────────────────────────────────────
        atr14  = gold_df.iloc[t0_idx]['ATR14']
        rsi14  = gold_df.iloc[t0_idx]['RSI14']
        sma200 = gold_df.iloc[t0_idx]['SMA200']
        price  = gold_df.iloc[t0_idx]['Close']

        dist_sma200  = ((price - sma200) / sma200) * 100 if not np.isnan(sma200) else np.nan
        gold_vs_sma  = 1 if dist_sma200 > 0 else -1 if not np.isnan(dist_sma200) else 0
        extreme_rsi  = 1 if (not np.isnan(rsi14) and (rsi14 < 30 or rsi14 > 70)) else 0

        # Volatility regime bucket (will be computed globally later)
        vol_raw = atr14

        # ── post-event reactions ──────────────────────────────────────────
        def post_return(n_days_fwd: int) -> float:
            end_idx = t0_idx + n_days_fwd
            if end_idx >= len(gold_df):
                return np.nan
            start_price = gold_df.iloc[t0_idx]['Close']
            end_price   = gold_df.iloc[end_idx]['Close']
            return ((end_price - start_price) / start_price) * 100

        post_1d = post_return(1)
        post_3d = post_return(3)
        post_5d = post_return(5)

        # ── surprise calculation ──────────────────────────────────────────
        def parse_num(val) -> float:
            """Strip % signs and K/M suffixes, return float."""
            if pd.isnull(val):
                return np.nan
            s = str(val).strip().replace('%', '').replace('K', '000').replace('M', '000000').replace(',', '')
            try:
                return float(s)
            except ValueError:
                return np.nan

        actual   = parse_num(ev.get('Actual'))
        forecast = parse_num(ev.get('Forecast'))

        if not np.isnan(actual) and not np.isnan(forecast):
            surprise     = actual - forecast
            if surprise > 0:
                surprise_dir = 1    # BEAT
            elif surprise < 0:
                surprise_dir = -1   # MISS
            else:
                surprise_dir = 0    # INLINE
        else:
            surprise     = np.nan
            surprise_dir = np.nan

        rows.append({
            'date':             ev_date,
            'event_type':       str(ev.get('Event', 'Unknown')),
            'actual':           actual,
            'forecast':         forecast,
            'previous':         parse_num(ev.get('Previous')),
            'surprise':         surprise,
            'surprise_direction': surprise_dir,
            'pre_return_1d':    pre_1d,
            'pre_return_3d':    pre_3d,
            'pre_return_5d':    pre_5d,
            'atr_14d':          atr14,
            'rsi_14d':          rsi14,
            'dist_sma200':      dist_sma200,
            'gold_vs_sma':      gold_vs_sma,
            'extreme_rsi':      extreme_rsi,
            'vol_raw':          vol_raw,
            'post_return_1d':   post_1d,
            'post_return_3d':   post_3d,
            'post_return_5d':   post_5d,
        })

    df = pd.DataFrame(rows)
    df.dropna(subset=['pre_return_1d', 'atr_14d', 'rsi_14d'], inplace=True)

    # ── add volatility regime label (global percentile cuts) ────────────────
    try:
        df['vol_regime'] = pd.qcut(df['vol_raw'], q=3, labels=['low', 'medium', 'high'])
    except ValueError:
        df['vol_regime'] = 'unknown'

    return df


# ── pattern library builder ──────────────────────────────────────────────────

def build_pattern_library(df: pd.DataFrame, n_clusters: int = 400) -> pd.DataFrame:
    """
    Cluster similar pre-event situations using KMeans.
    Returns a pattern library DataFrame with ~300-400 patterns.
    """

    SITUATION_COLS = [
        'pre_return_1d', 'pre_return_3d', 'pre_return_5d',
        'atr_14d', 'rsi_14d', 'dist_sma200',
        'gold_vs_sma', 'extreme_rsi',
    ]

    # One-hot encode event_type and vol_regime
    df_encoded = pd.get_dummies(df[SITUATION_COLS + ['event_type', 'vol_regime']], drop_first=True)

    # Drop any remaining NaNs
    df_encoded.dropna(inplace=True)
    df_clean = df.loc[df_encoded.index].copy()

    print(f"[*] Running KMeans on {len(df_clean)} events → {n_clusters} clusters...")
    scaler   = StandardScaler()
    X_scaled = scaler.fit_transform(df_encoded)

    km = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    df_clean['pattern_id'] = km.fit_predict(X_scaled)

    # ── summarise each pattern ───────────────────────────────────────────────
    pattern_library = []

    for pid in sorted(df_clean['pattern_id'].unique()):
        subset = df_clean[df_clean['pattern_id'] == pid]
        n_events = len(subset)
        if n_events < 5:
            continue   # skip statistically insignificant clusters

        # Most common event types in this cluster
        event_types = subset['event_type'].value_counts().head(5).to_dict()

        # Outcome distribution (surprise direction: beat/miss/inline)
        sub_with_dir = subset.dropna(subset=['surprise_direction'])
        if len(sub_with_dir) > 0:
            sd_counts = sub_with_dir['surprise_direction'].value_counts(normalize=True)
            top_outcome = int(sd_counts.idxmax())
            confidence  = round(float(sd_counts.max()), 4)
        else:
            top_outcome = 0
            confidence  = 0.0

        # Average post-event Gold reaction
        avg_post_1d = round(float(subset['post_return_1d'].mean()), 4) if 'post_return_1d' in subset else 0
        avg_post_3d = round(float(subset['post_return_3d'].mean()), 4) if 'post_return_3d' in subset else 0
        avg_post_5d = round(float(subset['post_return_5d'].mean()), 4) if 'post_return_5d' in subset else 0

        # Situation fingerprint (median values)
        situation = {col: round(float(subset[col].median()), 4) for col in SITUATION_COLS if col in subset.columns}

        # Vol regime
        top_regime = subset['vol_regime'].mode()[0] if 'vol_regime' in subset.columns else 'unknown'

        # 3 example events for the AI to use as "evidence"
        examples = subset[['date', 'event_type', 'actual', 'forecast',
                            'surprise', 'post_return_1d']].head(3).to_dict('records')
        for ex in examples:
            ex['date'] = str(ex['date'])

        pattern_library.append({
            'pattern_id':     pid,
            'n_events':       n_events,
            'event_types':    event_types,
            'top_outcome':    top_outcome,        # -1 MISS | 0 INLINE | +1 BEAT
            'confidence':     confidence,
            'vol_regime':     str(top_regime),
            'situation':      situation,
            'gold_reaction':  {
                'avg_t1': avg_post_1d,
                'avg_t3': avg_post_3d,
                'avg_t5': avg_post_5d,
            },
            'examples':       examples,
        })

    print(f"[*] {len(pattern_library)} statistically valid patterns extracted.")
    return pd.DataFrame(pattern_library), km, scaler, list(df_encoded.columns)


# ── main ─────────────────────────────────────────────────────────────────────

def main():
    print("=" * 60)
    print("  Macro Analysis Engine — Feature Matrix Builder")
    print("  (Layer 1 → Layer 2 of plan.md)")
    print("=" * 60)

    # ── 1. Load data ─────────────────────────────────────────────────────────
    if not GOLD_FILE.exists() or not CALENDAR_FILE.exists():
        print("[ERROR] Required data files not found in 'Price Data/'.")
        sys.exit(1)

    print("[*] Loading Gold price data...")
    with open(GOLD_FILE, 'r') as f:
        gold_raw = json.load(f)
    gold_df = pd.DataFrame(gold_raw)
    gold_df['Date'] = pd.to_datetime(gold_df['Date'])
    gold_df.set_index('Date', inplace=True)

    print("[*] Loading economic calendar data...")
    cal_df = pd.read_csv(CALENDAR_FILE, low_memory=False)

    # Parse the DateTime column from the HF dataset
    if 'DateTime' in cal_df.columns:
        cal_df['Date'] = pd.to_datetime(
            cal_df['DateTime'].str.split('T').str[0], errors='coerce'
        )
    elif 'Date' in cal_df.columns:
        cal_df['Date'] = pd.to_datetime(cal_df['Date'], errors='coerce')
    else:
        print("[ERROR] No Date column found in calendar CSV.")
        sys.exit(1)

    # ── 2. Build feature matrix ───────────────────────────────────────────────
    print(f"\n[*] Building feature matrix for {len(cal_df)} events...")
    print("    (This processes 18 years of data — takes ~30-60 seconds)\n")

    feature_df = build_feature_matrix(gold_df, cal_df)

    print(f"[+] Feature matrix complete: {len(feature_df)} events with full features.")
    feature_df.to_csv(FEATURE_FILE, index=False)
    print(f"[+] Saved → {FEATURE_FILE.name}")

    # ── 3. Build pattern library ──────────────────────────────────────────────
    print("\n[*] Clustering into pattern library...")
    pattern_df, km_model, scaler_model, encoded_cols = build_pattern_library(feature_df, n_clusters=400)

    # Save as JSON for Layer 3 (case matcher) + Layer 4 (AI reasoning)
    pattern_df.to_json(PATTERN_FILE, orient='records', indent=2)
    print(f"[+] Saved → {PATTERN_FILE.name}")

    # Save the trained models so case_matcher.py can reuse them without re-training
    MODELS_DIR = VAULT_PATH / "models"
    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    with open(MODELS_DIR / "kmeans_model.pkl", 'wb') as f:
        pickle.dump(km_model, f)
    with open(MODELS_DIR / "scaler.pkl", 'wb') as f:
        pickle.dump(scaler_model, f)
    with open(MODELS_DIR / "encoded_columns.json", 'w') as f:
        json.dump(encoded_cols, f)

    print(f"[+] Saved → models/kmeans_model.pkl")
    print(f"[+] Saved → models/scaler.pkl")
    print(f"[+] Saved → models/encoded_columns.json")

    # Quick summary
    print("\n" + "=" * 60)
    print(f"  [DONE] Feature Matrix: {len(feature_df)} events processed")
    print(f"  [DONE] Pattern Library: {len(pattern_df)} patterns ready")
    print(f"\n  Your data is now compressed and ready for Layer 3.")
    print(f"  Run 'python case_matcher.py' next!")
    print("=" * 60)


if __name__ == '__main__':
    main()
