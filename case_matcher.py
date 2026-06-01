"""
case_matcher.py
----------------
LAYER 3 of the Macro Analysis Engine.

On an upcoming event day, this script:
  1. Reads the current state of Gold from your price data (most recent trading day)
  2. Computes the same daily features used to build the pattern library
  3. Uses the saved KMeans model to find the top-K most similar historical patterns
  4. Outputs a ranked list of matching patterns with confidence scores

Usage:
    python case_matcher.py --event "Non-Farm Employment Change"
    python case_matcher.py --event "CPI y/y" --top 15
"""

import sys
import json
import pickle
import argparse
import warnings
from pathlib import Path

warnings.filterwarnings('ignore')

# ── dependency check ─────────────────────────────────────────────────────────
def install_requirements():
    required = ['pandas', 'numpy', 'scikit-learn']
    missing = []
    for pkg in required:
        try:
            __import__(pkg.replace('-', '_'))
        except ImportError:
            missing.append(pkg)
    if missing:
        import subprocess
        subprocess.check_call([sys.executable, '-m', 'pip', 'install'] + missing)

install_requirements()

import pandas as pd
import numpy as np

# ── paths ─────────────────────────────────────────────────────────────────────
VAULT_PATH    = Path(__file__).parent
GOLD_FILE     = VAULT_PATH / "Price Data" / "XAUUSD_Full_Data.json"
PATTERN_FILE  = VAULT_PATH / "pattern_library.json"
MODELS_DIR    = VAULT_PATH / "models"

# ── reuse indicator helpers from build_feature_matrix ────────────────────────
def calc_atr(df, window=14):
    high, low = df['High'], df['Low']
    prev_close = df['Close'].shift(1)
    tr = pd.concat([high - low, (high - prev_close).abs(), (low - prev_close).abs()], axis=1).max(axis=1)
    return tr.rolling(window=window).mean()

def calc_rsi(series, window=14):
    delta = series.diff()
    gain  = delta.clip(lower=0).rolling(window=window).mean()
    loss  = (-delta.clip(upper=0)).rolling(window=window).mean()
    rs    = gain / loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))

def calc_sma(series, window=200):
    return series.rolling(window=window).mean()

# ── load models ───────────────────────────────────────────────────────────────
def load_models():
    km_path      = MODELS_DIR / "kmeans_model.pkl"
    scaler_path  = MODELS_DIR / "scaler.pkl"
    cols_path    = MODELS_DIR / "encoded_columns.json"

    if not all(p.exists() for p in [km_path, scaler_path, cols_path]):
        print("[ERROR] Model files not found. Please run 'python build_feature_matrix.py' first.")
        sys.exit(1)

    with open(km_path, 'rb') as f:
        km = pickle.load(f)
    with open(scaler_path, 'rb') as f:
        scaler = pickle.load(f)
    with open(cols_path, 'r') as f:
        encoded_cols = json.load(f)

    return km, scaler, encoded_cols

# ── extract current Gold features ─────────────────────────────────────────────
def get_current_features(gold_df: pd.DataFrame, event_type: str) -> dict:
    """
    Extract daily-resolution features for the most recent trading day.
    This represents the 'current situation' right before an upcoming event.
    """
    gold_df = gold_df.sort_index()
    gold_df['ATR14']  = calc_atr(gold_df, 14)
    gold_df['RSI14']  = calc_rsi(gold_df['Close'], 14)
    gold_df['SMA200'] = calc_sma(gold_df['Close'], 200)

    # Use the last available row (most recent trading day = 'today')
    t0_idx  = len(gold_df) - 1
    price   = gold_df.iloc[t0_idx]['Close']
    atr14   = gold_df.iloc[t0_idx]['ATR14']
    rsi14   = gold_df.iloc[t0_idx]['RSI14']
    sma200  = gold_df.iloc[t0_idx]['SMA200']

    def pre_return(n):
        if t0_idx - n < 0:
            return 0.0
        return ((price - gold_df.iloc[t0_idx - n]['Close']) / gold_df.iloc[t0_idx - n]['Close']) * 100

    dist_sma200 = ((price - sma200) / sma200) * 100 if not np.isnan(sma200) else 0.0
    gold_vs_sma = 1 if dist_sma200 > 0 else -1
    extreme_rsi = 1 if (not np.isnan(rsi14) and (rsi14 < 30 or rsi14 > 70)) else 0

    # Volatility regime (approximate from ATR vs historical)
    vol_regime = 'medium'  # default; fine for daily resolution

    situation = {
        'pre_return_1d':  round(pre_return(1), 4),
        'pre_return_3d':  round(pre_return(3), 4),
        'pre_return_5d':  round(pre_return(5), 4),
        'atr_14d':        round(float(atr14),  4),
        'rsi_14d':        round(float(rsi14),  4),
        'dist_sma200':    round(float(dist_sma200), 4),
        'gold_vs_sma':    gold_vs_sma,
        'extreme_rsi':    extreme_rsi,
        'event_type':     event_type,
        'vol_regime':     vol_regime,
        'gold_price':     round(float(price), 2),
        'as_of_date':     str(gold_df.index[t0_idx].date()),
    }
    return situation

# ── encode situation to match training schema ─────────────────────────────────
def encode_situation(situation: dict, encoded_cols: list) -> np.ndarray:
    """One-hot encode the current situation using the same columns as training."""

    SITUATION_COLS = [
        'pre_return_1d', 'pre_return_3d', 'pre_return_5d',
        'atr_14d', 'rsi_14d', 'dist_sma200',
        'gold_vs_sma', 'extreme_rsi',
    ]

    row = {col: situation.get(col, 0.0) for col in SITUATION_COLS}
    row['event_type'] = situation.get('event_type', 'Unknown')
    row['vol_regime'] = situation.get('vol_regime', 'medium')

    df_row = pd.DataFrame([row])

    # Build a dummy DataFrame using all categories seen during training
    # so that get_dummies produces a consistent column set
    event_col = 'event_type_' + str(row['event_type'])
    vol_col   = 'vol_regime_' + str(row['vol_regime'])

    # Start with a zero-filled frame matching the full training schema
    result = pd.DataFrame(0.0, index=[0], columns=encoded_cols)

    # Fill numeric cols
    for col in SITUATION_COLS:
        if col in encoded_cols:
            result.at[0, col] = float(row.get(col, 0.0))

    # Fill one-hot cols (only if the event/vol was seen during training)
    if event_col in encoded_cols:
        result.at[0, event_col] = 1.0

    if vol_col in encoded_cols:
        result.at[0, vol_col] = 1.0

    return result[encoded_cols].values

# ── match patterns ─────────────────────────────────────────────────────────────
def find_matching_patterns(situation: dict, pattern_df: pd.DataFrame,
                           km, scaler, encoded_cols: list, top_k: int = 15) -> pd.DataFrame:
    """Find the top-K most similar historical patterns using KMeans distance."""

    X = encode_situation(situation, encoded_cols)
    X_scaled = scaler.transform(X)

    # Compute distance to every cluster centroid
    distances = km.transform(X_scaled)[0]

    # Get the nearest cluster IDs
    nearest_cluster_ids = np.argsort(distances)[:top_k]

    # Map cluster IDs back to pattern rows
    matches = pattern_df[pattern_df['pattern_id'].isin(nearest_cluster_ids)].copy()

    # Compute similarity scores (invert and normalise distances)
    dist_dict = {cid: distances[cid] for cid in nearest_cluster_ids}
    max_dist = max(dist_dict.values()) + 1e-9
    matches['similarity_score'] = matches['pattern_id'].apply(
        lambda pid: round(1 - (dist_dict.get(pid, max_dist) / max_dist), 4)
    )

    return matches.sort_values('similarity_score', ascending=False)

# -- print readable report -----------------------------------------------------
def print_report(situation: dict, matches: pd.DataFrame, event_type: str):

    OUTCOME_LABEL = {1: 'BEAT [+]', -1: 'MISS [-]', 0: 'INLINE [=]'}

    print("\n" + "=" * 65)
    print("  CASE MATCHER REPORT")
    print(f"  Upcoming Event : {event_type}")
    print(f"  As of Date     : {situation['as_of_date']}")
    print(f"  Gold Price     : ${situation['gold_price']}")
    print("=" * 65)
    print(f"\n  Current Gold Situation:")
    print(f"    1-Day Return  : {situation['pre_return_1d']:+.2f}%")
    print(f"    3-Day Return  : {situation['pre_return_3d']:+.2f}%")
    print(f"    5-Day Return  : {situation['pre_return_5d']:+.2f}%")
    print(f"    ATR (14d)     : {situation['atr_14d']:.2f}")
    print(f"    RSI (14d)     : {situation['rsi_14d']:.1f}")
    print(f"    SMA200 Dist   : {situation['dist_sma200']:+.2f}%")
    print(f"    Vol Regime    : {situation['vol_regime']}")

    print(f"\n  Top {len(matches)} Matching Historical Patterns:")
    print(f"  {'ID':>4}  {'N':>5}  {'Outcome':>10}  {'Conf':>6}  {'Sim':>6}  {'Avg T+1':>8}  {'Avg T+5':>8}  Vol")
    print(f"  {'----':>4}  {'-----':>5}  {'----------':>10}  {'------':>6}  {'------':>6}  {'--------':>8}  {'--------':>8}  {'------':>6}")

    for _, row in matches.iterrows():
        outcome = OUTCOME_LABEL.get(row.get('top_outcome', 0), '?')
        gold_r  = row.get('gold_reaction', {})
        t1      = gold_r.get('avg_t1', 0) if isinstance(gold_r, dict) else 0
        t5      = gold_r.get('avg_t5', 0) if isinstance(gold_r, dict) else 0
        print(
            f"  {int(row['pattern_id']):>4}  "
            f"{int(row['n_events']):>5}  "
            f"{outcome:>10}  "
            f"{row['confidence']:>5.0%}  "
            f"{row['similarity_score']:>5.0%}  "
            f"{t1:>+7.2f}%  "
            f"{t5:>+7.2f}%  "
            f"{str(row.get('vol_regime','?')):<6}"
        )

    # Aggregate prediction
    beat_weight = sum(
        r['similarity_score'] * r['confidence']
        for _, r in matches.iterrows() if r.get('top_outcome') == 1
    )
    miss_weight = sum(
        r['similarity_score'] * r['confidence']
        for _, r in matches.iterrows() if r.get('top_outcome') == -1
    )
    total = beat_weight + miss_weight + 1e-9
    beat_pct = beat_weight / total * 100
    miss_pct = miss_weight / total * 100

    prediction = "BEAT" if beat_pct > miss_pct else "MISS"
    confidence = max(beat_pct, miss_pct)

    avg_t1_all = matches['gold_reaction'].apply(lambda x: x.get('avg_t1', 0) if isinstance(x, dict) else 0).mean()
    avg_t5_all = matches['gold_reaction'].apply(lambda x: x.get('avg_t5', 0) if isinstance(x, dict) else 0).mean()

    print("\n" + "-" * 65)
    print(f"  AGGREGATE PREDICTION : {prediction}  ({confidence:.1f}% weighted confidence)")
    print(f"  Expected Gold T+1    : {avg_t1_all:+.2f}%  |  T+5: {avg_t5_all:+.2f}%")
    print("-" * 65)
    print("\n  Next Step: Run 'python reasoning_engine.py' to generate the")
    print("  full AI-powered Bloomberg-style analysis note.\n")

# -- main ----------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="Case Matcher — Layer 3 of the Macro Analysis Engine")
    parser.add_argument('--event', type=str, default="Non-Farm Employment Change",
                        help="The name of the upcoming event (must match event names in pattern library)")
    parser.add_argument('--top',   type=int, default=15,
                        help="Number of top matching patterns to display (default: 15)")
    args = parser.parse_args()

    print("[*] Loading Gold price data...")
    with open(GOLD_FILE, 'r') as f:
        gold_raw = json.load(f)
    gold_df = pd.DataFrame(gold_raw)
    gold_df['Date'] = pd.to_datetime(gold_df['Date'])
    gold_df.set_index('Date', inplace=True)

    print("[*] Loading pattern library...")
    pattern_df = pd.read_json(PATTERN_FILE, orient='records')

    print("[*] Loading trained models...")
    km, scaler, encoded_cols = load_models()

    print(f"[*] Extracting current Gold features for: '{args.event}'...")
    situation = get_current_features(gold_df, args.event)

    print("[*] Finding matching patterns...")
    matches = find_matching_patterns(situation, pattern_df, km, scaler, encoded_cols, top_k=args.top)

    print_report(situation, matches, args.event)

    # Save the match results for Layer 4 (reasoning_engine.py)
    output = {
        'situation': situation,
        'event_type': args.event,
        'matches': matches.to_dict('records'),
    }
    out_path = VAULT_PATH / "models" / "last_match.json"
    with open(out_path, 'w') as f:
        json.dump(output, f, indent=2)
    print(f"  [+] Match data saved -> models/last_match.json\n")


if __name__ == '__main__':
    main()
