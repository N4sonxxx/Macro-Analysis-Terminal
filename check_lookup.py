import json
import re
from pathlib import Path

VAULT_PATH = Path('.')
ANALYSIS_DIR = VAULT_PATH / "Analysis & Predictions"

predictions_lookup = {}
if ANALYSIS_DIR.exists():
    for md_file in ANALYSIS_DIR.glob("*.md"):
        content = md_file.read_text(encoding='utf-8')
        parts = md_file.stem.replace('_Analysis', '').split('_', 1)
        if len(parts) == 2:
            event_key = parts[1].replace('_', ' ')
            pred = 'MISS' if '**MISS**' in content or 'Prediction** | **MISS' in content else \
                   'BEAT' if '**BEAT**' in content or 'Prediction** | **BEAT' in content else 'INLINE'
            conf_match = re.search(r'\*\*(\d+\.?\d*)%\*\*.*confidence', content)
            conf = conf_match.group(1) if conf_match else None
            predictions_lookup[event_key.lower()] = {
                'prediction': pred,
                'confidence': conf,
                'file': md_file.name
            }

print(json.dumps(predictions_lookup, indent=2))
