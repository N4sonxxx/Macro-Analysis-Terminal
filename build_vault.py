"""
build_vault.py
--------------
Generates the Obsidian vault structure, fetches macro events (CPI),
and creates templates and indexes for the Macro Analysis Engine.

Run: python build_vault.py
"""

import os
import json
import datetime
from pathlib import Path
VAULT_PATH = Path(__file__).parent

DIRS = [
    "Analysis",
    "News & Events",
    "Daily Reports",
    "Correlation Analysis"
]

def create_directories():
    for d in DIRS:
        (VAULT_PATH / d).mkdir(parents=True, exist_ok=True)
    print("[+] Vault directories created.")

def _generate_macro_events():
    print("[*] Generating curated macro events...")
    events = [
        {
            "date": "2024-01-31",
            "type": "FOMC Decision",
            "title": "Federal Reserve Rate Decision (Hold)",
            "description": "Fed held rates steady at 5.25-5.50%. Powell signaled March cut unlikely.",
            "impact": "HIGH",
            "sentiment_direction": "Bearish (Hawkish hold)"
        },
        {
            "date": "2023-12-13",
            "type": "FOMC Decision",
            "title": "Federal Reserve Rate Decision (Hold + Dovish Pivot)",
            "description": "Fed held rates steady. Dot plot projected 75bps of cuts in 2024.",
            "impact": "HIGH",
            "sentiment_direction": "Bullish (Dovish pivot)"
        },
        {
            "date": "2024-02-13",
            "type": "CPI Release",
            "title": "US CPI Release (Jan 2024)",
            "description": "CPI came in hotter than expected at 3.1% YoY vs 2.9% est.",
            "impact": "HIGH",
            "sentiment_direction": "Bearish (Hot inflation)"
        },
        {
            "date": "2023-10-07",
            "type": "Geopolitical",
            "title": "Middle East Conflict Escalation",
            "description": "Major escalation in the Middle East driving safe-haven flows.",
            "impact": "HIGH",
            "sentiment_direction": "Bullish (Safe-haven demand)"
        },
        {
            "date": "2024-03-08",
            "type": "NFP Release",
            "title": "US Non-Farm Payrolls (Feb 2024)",
            "description": "NFP beat expectations (275k vs 200k est) but unemployment rate ticked up to 3.9%.",
            "impact": "MEDIUM",
            "sentiment_direction": "Neutral (Mixed signals)"
        }
    ]
    print(f"[+] Generated {len(events)} macro events.")
    return events

def create_event_notes(events):
    events_dir = VAULT_PATH / "News & Events"
    
    index_links = []
    
    for ev in events:
        filename = f"{ev['date']}_{ev['type'].replace(' ', '_')}.md"
        filepath = events_dir / filename
        
        content = f"""# {ev['title']}

**Date**: {ev['date']}
**Type**: {ev['type']}
**Impact**: {ev['impact']}
**Sentiment**: {ev['sentiment_direction']}

## Description
{ev['description']}

## Related Price Action
- Link to Price Data: [[XAUUSD_Overview]]
- Note: Check gold price reaction for T-1 to T+5 days around {ev['date']}.

## Analysis Links
*(Link any correlation analysis notes here)*
"""
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
            
        index_links.append(f"- [[{filename.replace('.md', '')}]] : {ev['title']}")
        
    # Create Index.md
    index_content = "# Macro Events Timeline\n\n" + "\n".join(reversed(index_links))
    with open(events_dir / "Index.md", "w", encoding="utf-8") as f:
        f.write(index_content)
        
    print(f"[+] Created {len(events)} event notes and Index.md")

def create_templates():
    # 1. Correlation Framework
    framework = """# Correlation Analysis Framework

## The 4-Step Method

**Step 1: EVENT IDENTIFICATION**
- Find macro event in News & Events timeline
- Record: Date, type, expected direction

**Step 2: PRICE ACTION LOOKUP**
- Look up gold price on that date in [[XAUUSD_Overview]] or [[XAUUSD_Full_Data]]
- Check: T-5, T-1, T+0, T+1, T+5
- Record: Exact prices

**Step 3: PATTERN RECOGNITION**
- Find 3-5 similar events in history
- Calculate win rate and average move

**Step 4: DOCUMENTATION**
- Create analysis note in Correlation Analysis folder
- Link findings and mechanism
"""
    with open(VAULT_PATH / "Analysis" / "Correlation_Framework.md", "w", encoding="utf-8") as f:
        f.write(framework)
        
    # 2. Example Analysis Note
    example = """# [EXAMPLE] Fed Rate Hike Impact

## Hypothesis
Gold drops when the Fed hikes rates due to higher yield on risk-free assets.

## Events Analyzed
- Event 1: 2023-02-01 → -1.2%
- Event 2: 2023-03-22 → -0.8%
- Event 3: 2023-05-03 → -0.5%

## Results
- Win rate: 3/3 (100%)
- Avg move: -0.83%
- Consistency: High

## Confidence Level
HIGH

## Mechanism
Higher rates increase the opportunity cost of holding non-yielding gold, driving capital into bonds and strengthening the USD, which prices gold lower.
"""
    with open(VAULT_PATH / "Analysis" / "EXAMPLE_ANALYSIS_NOTES.md", "w", encoding="utf-8") as f:
        f.write(example)
        
    # 3. Quick Reference
    quick_ref = """# Quick Reference

- **Price Data**: Check `Price Data/XAUUSD_Overview.md`
- **Events**: Check `News & Events/Index.md`
- **New Analysis**: Copy `Analysis/EXAMPLE_ANALYSIS_NOTES.md` to `Correlation Analysis/`
"""
    with open(VAULT_PATH / "QUICK_REFERENCE.md", "w", encoding="utf-8") as f:
        f.write(quick_ref)
        
    print("[+] Templates and framework documents created.")

def main():
    print("=" * 60)
    print("  Vault Builder — Macro Analysis Engine")
    print("=" * 60)
    create_directories()
    events = _generate_macro_events()
    create_event_notes(events)
    create_templates()
    print("\n[DONE] Vault is fully seeded and ready for Obsidian!")

if __name__ == "__main__":
    main()
