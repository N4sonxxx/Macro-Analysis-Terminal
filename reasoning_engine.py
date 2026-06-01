"""
reasoning_engine.py
---------------------
LAYER 4 of the Macro Analysis Engine.

Reads the output from case_matcher.py (models/last_match.json) and
sends it to NVIDIA NIM to generate a full Bloomberg-style pre-event
analysis note with prediction, reasoning, and trade invalidation signals.

Output:
  - Analysis & Predictions/<EventName>_<Date>_Analysis.md

Usage:
    python reasoning_engine.py
    python reasoning_engine.py --save-only   # skip printing, just save
"""

import sys
import json
import argparse
from pathlib import Path
from datetime import datetime

# ── dependency check ────────────────────────────────────────────────────────
def install_requirements():
    try:
        from openai import OpenAI
    except ImportError:
        import subprocess
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', 'openai'])

install_requirements()

from openai import OpenAI

# ── constants ────────────────────────────────────────────────────────────────
API_KEY  = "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"
MODEL    = "meta/llama-3.3-70b-instruct"
BASE_URL = "https://integrate.api.nvidia.com/v1"

VAULT_PATH      = Path(__file__).parent
MATCH_FILE      = VAULT_PATH / "models" / "last_match.json"
ANALYSIS_DIR    = VAULT_PATH / "Analysis & Predictions"

OUTCOME_LABEL = {1: "BEAT", -1: "MISS", 0: "INLINE"}

# ── load match data ──────────────────────────────────────────────────────────
def load_match_data():
    if not MATCH_FILE.exists():
        print("[ERROR] No match data found. Run 'python case_matcher.py --event \"...\"' first.")
        sys.exit(1)

    with open(MATCH_FILE, 'r') as f:
        return json.load(f)

# ── build the AI prompt ───────────────────────────────────────────────────────
def build_prompt(data: dict) -> str:
    situation   = data['situation']
    event_type  = data['event_type']
    matches     = data['matches']

    # ── aggregate stats ──────────────────────────────────────────────────────
    beat_patterns = [m for m in matches if m.get('top_outcome') == 1]
    miss_patterns = [m for m in matches if m.get('top_outcome') == -1]
    inline_patterns = [m for m in matches if m.get('top_outcome') == 0]

    beat_weight = sum(m['similarity_score'] * m['confidence'] for m in beat_patterns)
    miss_weight = sum(m['similarity_score'] * m['confidence'] for m in miss_patterns)
    total = beat_weight + miss_weight + 1e-9
    beat_pct = beat_weight / total * 100
    miss_pct = miss_weight / total * 100
    prediction = "BEAT" if beat_pct > miss_pct else "MISS"
    confidence = max(beat_pct, miss_pct)

    avg_t1 = sum(
        m.get('gold_reaction', {}).get('avg_t1', 0) if isinstance(m.get('gold_reaction'), dict) else 0
        for m in matches
    ) / max(len(matches), 1)

    avg_t5 = sum(
        m.get('gold_reaction', {}).get('avg_t5', 0) if isinstance(m.get('gold_reaction'), dict) else 0
        for m in matches
    ) / max(len(matches), 1)

    # ── top 3 most similar patterns as evidence ──────────────────────────────
    top_3 = matches[:3]
    pattern_evidence = ""
    for i, p in enumerate(top_3, 1):
        gold_r = p.get('gold_reaction', {})
        t1 = gold_r.get('avg_t1', 0) if isinstance(gold_r, dict) else 0
        t5 = gold_r.get('avg_t5', 0) if isinstance(gold_r, dict) else 0
        events_in_pattern = p.get('event_types', {})
        outcome_label = OUTCOME_LABEL.get(p.get('top_outcome', 0), 'UNKNOWN')
        situation_vals = p.get('situation', {})

        pattern_evidence += f"""
Pattern #{p['pattern_id']} (Similarity: {p['similarity_score']:.0%}, n={p['n_events']} historical events):
  - Top outcome: {outcome_label} with {p['confidence']:.0%} historical confidence
  - Vol regime: {p.get('vol_regime', 'unknown')}
  - Gold avg T+1: {t1:+.2f}% | Gold avg T+5: {t5:+.2f}%
  - Pre-event Gold fingerprint: 1d={situation_vals.get('pre_return_1d', 0):+.2f}%, 3d={situation_vals.get('pre_return_3d', 0):+.2f}%, RSI={situation_vals.get('rsi_14d', 0):.1f}, Dist SMA200={situation_vals.get('dist_sma200', 0):+.2f}%
  - Key event types in this cluster: {list(events_in_pattern.keys())[:3]}
"""

    prompt = f"""
You are a senior macro strategist with 15 years of experience writing Bloomberg morning notes.
You have access to a quantitative pattern-matching system that found historical analogs to the
current pre-event market setup using 18 years of Gold price data and macro event history.

=== UPCOMING EVENT ===
Event Type: {event_type}
As of Date: {situation['as_of_date']}
Gold Price: ${situation['gold_price']}

=== CURRENT GOLD SITUATION ===
1-Day Return  : {situation['pre_return_1d']:+.2f}%
3-Day Return  : {situation['pre_return_3d']:+.2f}%
5-Day Return  : {situation['pre_return_5d']:+.2f}%
ATR (14d)     : {situation['atr_14d']:.2f} (volatility regime: {situation['vol_regime']})
RSI (14d)     : {situation['rsi_14d']:.1f}
SMA200 Dist   : {situation['dist_sma200']:+.2f}%

=== QUANTITATIVE PATTERN MATCHING RESULTS ===
Total patterns matched: {len(matches)}
MISS patterns: {len(miss_patterns)} | BEAT patterns: {len(beat_patterns)} | INLINE: {len(inline_patterns)}
Aggregate Prediction: {prediction} ({confidence:.1f}% weighted confidence)
Expected Gold T+1: {avg_t1:+.2f}% | Expected Gold T+5: {avg_t5:+.2f}%

Top 3 most similar historical analog patterns:
{pattern_evidence}

=== YOUR TASK ===
Write a macro analysis note in the style of a Bloomberg pre-event preview. It must include:

1. **PREDICTION**: State beat/miss/inline with exact confidence %. Be direct.
2. **THE SETUP**: Describe what the current Gold price action is telling us (use the technical numbers provided — 1d/3d/5d returns, RSI, ATR, SMA200 distance).
3. **THE EVIDENCE**: Reference the top matching historical patterns as proof. Explain WHY these setups historically resulted in this outcome (the economic intuition, not just the numbers). What is smart money doing?
4. **THE RISK**: Describe the counter-argument. What do the minority patterns show? What market condition would invalidate your thesis?
5. **THE TELL**: Give one specific, actionable signal to watch in the hours before the release that would confirm or flip the prediction.
6. **GOLD POSITIONING**: Based on the predicted outcome, give a clear directional statement on Gold (bullish/bearish/neutral and approximate expected move).

Tone: Confident but intellectually honest. Like a 15-year veteran who has seen every cycle.
Do NOT use generic filler phrases. Every sentence must be grounded in the data provided.
Use plain English. No excessive jargon.
"""
    return prompt, prediction, confidence, avg_t1, avg_t5

# ── call NIM API ─────────────────────────────────────────────────────────────
def call_nim(prompt: str) -> str:
    client = OpenAI(base_url=BASE_URL, api_key=API_KEY)

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": "You are a senior macro strategist. Write clear, grounded, data-driven analysis notes. Do not hallucinate. Only use information provided in the prompt."},
            {"role": "user",   "content": prompt}
        ],
        temperature=0.4,
        max_tokens=2048,
    )
    return response.choices[0].message.content.strip()

# ── save to Obsidian vault ────────────────────────────────────────────────────
def save_to_vault(event_type: str, date_str: str, prediction: str,
                  confidence: float, avg_t1: float, avg_t5: float,
                  ai_analysis: str) -> Path:

    ANALYSIS_DIR.mkdir(parents=True, exist_ok=True)

    safe_name = event_type.replace(' ', '_').replace('/', '-')
    filename  = f"{date_str}_{safe_name}_Analysis.md"
    filepath  = ANALYSIS_DIR / filename

    direction = "🟢 BULLISH on Gold" if (prediction == "MISS" and avg_t1 < 0) or (prediction == "BEAT" and avg_t1 > 0) else "🔴 BEARISH on Gold"

    content = f"""# {event_type} — Pre-Event Analysis
**Date**: {date_str}
**Model**: `{MODEL}` via NVIDIA NIM
**Pattern Matches**: {18} years of historical data

---

## ⚡ Quantitative Summary
| Metric | Value |
|---|---|
| **Prediction** | **{prediction}** |
| **Confidence** | **{confidence:.1f}%** (weighted pattern confidence) |
| **Expected Gold T+1** | {avg_t1:+.2f}% |
| **Expected Gold T+5** | {avg_t5:+.2f}% |
| **Direction** | {direction} |

---

## 🧠 AI Reasoning Note

{ai_analysis}

---

*Generated by Macro Analysis Engine — Layer 4 Reasoning Engine*
*Data source: 18-year Forex Factory Calendar × XAUUSD Daily Data*
"""

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)

    return filepath

# ── main ──────────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description="Reasoning Engine — Layer 4 of the Macro Analysis Engine")
    parser.add_argument('--save-only', action='store_true',
                        help="Save the analysis to vault without printing to terminal")
    args = parser.parse_args()

    print("=" * 60)
    print("  Macro Analysis Engine — Reasoning Engine (Layer 4)")
    print("=" * 60)

    print("[*] Loading case matcher results...")
    data = load_match_data()

    print("[*] Building AI prompt from 343 patterns...")
    prompt, prediction, confidence, avg_t1, avg_t5 = build_prompt(data)

    print(f"[*] Querying NVIDIA NIM ({MODEL})...")
    print("    (Generating Bloomberg-style analysis note...)\n")

    ai_analysis = call_nim(prompt)

    event_type = data['event_type']
    date_str   = data['situation']['as_of_date']

    # Save to vault
    filepath = save_to_vault(event_type, date_str, prediction, confidence, avg_t1, avg_t5, ai_analysis)
    print(f"[+] Analysis saved -> {filepath.name}")

    if not args.save_only:
        print("\n" + "=" * 60)
        print(f"  {event_type.upper()} — PRE-EVENT ANALYSIS")
        print(f"  Prediction: {prediction} | Confidence: {confidence:.1f}%")
        print("=" * 60)
        print(ai_analysis)
        print("=" * 60)

    print(f"\n[DONE] Full analysis written to: Analysis & Predictions/{filepath.name}")


if __name__ == '__main__':
    main()
