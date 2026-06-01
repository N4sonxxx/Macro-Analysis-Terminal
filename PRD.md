# Product Requirements Document: XAUUSD Macro Correlation Analysis System

## 📋 Executive Summary

Build a system that identifies and documents correlations between macroeconomic events and XAUUSD (gold) price movements. The goal is to discover **why gold prices move** by analyzing historical data and finding repeating patterns that can predict future price action.

---

## 🎯 Problem Statement

**Current State**: Gold price moves daily, but the drivers are unclear
- Market moves, but why?
- Is it inflation data? Fed policy? Geopolitical risk?
- Which events matter? Which don't?
- How much does gold typically move?
- How fast does it respond?

**Desired State**: Clear, documented understanding of gold price drivers
- Know which macro events move gold
- Quantify the magnitude of each move
- Understand the timing (same day? next week?)
- Calculate confidence levels (how predictable?)
- Use patterns to anticipate future moves

---

## 🎬 Vision

Create a **personal intelligence system** for understanding asset price correlations:

1. **Data Collection**: Pull historical price data + macro events
2. **Pattern Discovery**: Manually analyze and find correlations
3. **Documentation**: Record findings in Obsidian vault
4. **Validation**: Test patterns against new data
5. **Iteration**: Refine understanding over time

This becomes a living, growing database of market insights.

---

## 🏗️ System Architecture

### Component 1: Data Collection Layer
**Purpose**: Gather price and event data

**Data Sources**:
- **yfinance**: Historical gold futures (GC=F ticker)
  - Time period: Flexible (default 1 year, can go back to 1979)
  - Granularity: Daily OHLCV (Open, High, Low, Close, Volume)
  - Format: Converted to JSON for analysis
  
- **GDELT**: Global macro events and news
  - Historical depth: Back to 1979
  - Coverage: 100+ countries, multiple languages
  - Sentiment data: Positive/negative event classification

**Output**: 
- Price data files (JSON for complete analysis, MD table for quick lookup)
- Event calendar (Markdown timeline)

---

### Component 2: Storage & Organization (Obsidian Vault)
**Purpose**: Organize data for analysis and discovery

**Folder Structure**:
```
Macro Analysis Engine/
├── Analysis/                    # Analysis framework and templates
│   ├── Correlation_Framework.md # Methodology guide
│   └── [User findings]
│
├── Price Data/                  # Gold price data
│   ├── XAUUSD_Overview.md      # Summary table + recent prices
│   └── XAUUSD_Full_Data.json   # Complete dataset
│
├── News & Events/              # Macro events that might move gold
│   ├── Index.md                # Timeline and links
│   └── [Individual events]
│
├── Daily Reports/              # Daily market observations
│   └── [User notes]
│
└── Correlation Analysis/       # Where user documents findings
    └── [Fed_Rate_Impact.md, CPI_Impact.md, etc.]
```

**Key Feature**: Obsidian linking (`[[Note Name]]`)
- Cross-reference between price data and events
- Build network of related findings
- Visualize connections in graph view

---

### Component 3: Analysis Framework
**Purpose**: Guide user through correlation discovery

**The 4-Step Method**:

**Step 1: EVENT IDENTIFICATION**
- Find macro event in News & Events timeline
- Examples: Fed rate hike, CPI release, geopolitical crisis
- Record: Date, type, expected direction

**Step 2: PRICE ACTION LOOKUP**
- Look up gold price on that date
- Check: T-5, T-1, T+0 (day of event), T+1, T+5
- Record: Exact prices for each day

**Step 3: PATTERN RECOGNITION**
- Find 3-5 similar events in history
- Compare price reactions across events
- Question: Did they all move the same direction?
- Calculate: Win rate (% of correct predictions)

**Step 4: DOCUMENTATION**
- Create analysis note in Correlation Analysis folder
- Record: Event dates, prices, calculations, confidence level
- Link to related findings
- Propose mechanism (why does this happen?)

---

### Component 4: Data Generation Script
**Purpose**: Automate vault creation with fresh data

**Python Script (`gold_data_to_obsidian.py`)**

**Inputs**:
- Number of days to fetch (default: 365)
- Vault output path
- List of macro events to track

**Processing**:
1. Download yfinance data (GC=F futures)
2. Generate price overview (statistics, recent action)
3. Identify macro events (FOMC, CPI, geopolitical)
4. Create individual event markdown files
5. Generate analysis framework template
6. Save full dataset as JSON

**Outputs**:
- Complete vault structure
- All markdown files
- JSON data file
- Ready to open in Obsidian

**Customization**:
- `DAYS_TO_FETCH`: Change lookback period
- `_generate_macro_events()`: Add custom events
- `VAULT_PATH`: Change output location

---

## 📊 Data Specifications

### Price Data Structure
```json
{
  "Date": "2025-05-29",
  "Open": 2090.02,
  "High": 2098.88,
  "Low": 2077.37,
  "Close": 2093.51,
  "Adj Close": 2093.51,
  "Volume": 297960
}
```

### Event Data Structure
```json
{
  "date": "2024-01-31",
  "type": "FOMC Decision",
  "title": "Federal Reserve Rate Decision",
  "description": "Fed decides on interest rates and monetary policy",
  "impact": "HIGH",
  "sentiment_direction": "variable"
}
```

### Analysis Note Structure
```markdown
# [Correlation Title]

## Hypothesis
[Your prediction]

## Events Analyzed
- Event 1: [Date] → [Price change]
- Event 2: [Date] → [Price change]
- Event 3: [Date] → [Price change]

## Results
- Win rate: X/Y
- Avg move: ±XX%
- Consistency: High/Medium/Low

## Confidence Level
[HIGH/MEDIUM/LOW]

## Mechanism
[Why does this correlation exist?]
```

---

## 🎯 Key Features

### Feature 1: Historical Price Data
- **What**: Complete gold futures price history
- **How**: yfinance API pulls data
- **Why**: Enables backward-looking pattern identification
- **Value**: Can analyze 10+ years of patterns

### Feature 2: Macro Event Calendar
- **What**: Curated list of economically-significant events
- **How**: GDELT + manual event tracking
- **Why**: Provides "X-axis" to correlate against price (Y-axis)
- **Value**: Know what happened on any date in history

### Feature 3: Organized Vault Structure
- **What**: Folder hierarchy for data, events, analysis
- **How**: Markdown files in Obsidian
- **Why**: Keeps analysis organized and discoverable
- **Value**: Build institutional knowledge over time

### Feature 4: Analysis Templates
- **What**: Example notes showing proper documentation
- **How**: Pre-written templates with annotations
- **Why**: Lower barrier to starting first analysis
- **Value**: Consistency in methodology

### Feature 5: Cross-Linking
- **What**: Connect price data ↔ events ↔ findings
- **How**: Obsidian `[[Note Name]]` syntax
- **Why**: Reveals relationships between correlations
- **Value**: Builds network of insights

---

## 📈 Success Criteria

### Phase 1: Setup (Week 1)
- ✅ Vault opens in Obsidian
- ✅ Price data is accessible
- ✅ Event calendar is populated
- ✅ Analysis framework is clear

### Phase 2: Discovery (Week 2-3)
- ✅ User identifies 5+ macro events
- ✅ User records prices for each event
- ✅ User finds 3+ correlations
- ✅ User documents findings in vault

### Phase 3: Validation (Week 4+)
- ✅ Patterns appear consistent (80%+ win rate on 10+ samples)
- ✅ Predictions match real-world outcomes
- ✅ User has quantified confidence levels
- ✅ System becomes actionable intelligence

---

## 📝 Deliverables

### Deliverable 1: Obsidian Vault
- Complete folder structure
- Sample data included
- Ready to open immediately
- Customizable for different assets

### Deliverable 2: Python Script
- Downloads yfinance data
- Generates markdown automatically
- Fully commented/customizable
- Error handling for network issues

### Deliverable 3: Documentation
- **README.md**: Full setup guide
- **QUICK_REFERENCE.md**: 2-page methodology cheat sheet
- **EXAMPLE_ANALYSIS_NOTES.md**: Template examples
- **FILE_MANIFEST.md**: What everything does

### Deliverable 4: Analysis Framework
- 4-step methodology
- Confidence scale
- Success criteria
- Pattern validation rules

---

## 🔍 Use Cases

### Use Case 1: Finding Inflation Sensitivity
**Goal**: Understand how gold reacts to CPI data

**Process**:
1. Identify all CPI release dates in history
2. Look up gold price 5 days before/after each release
3. Calculate average move: +1.2%?
4. Test: Does higher-than-expected CPI = bigger move?
5. Outcome: "Gold rally +0.5-1.5% on hot CPI data"

### Use Case 2: Fed Policy Impact
**Goal**: Quantify gold's response to rate hikes

**Process**:
1. Find all FOMC meeting dates
2. Separate into: rate hikes, holds, cuts
3. Compare price action for each category
4. Calculate: Hikes → -0.5%, Cuts → +1.2%
5. Outcome: "Clear inverse relationship to Fed tightening"

### Use Case 3: Safe-Haven Flows
**Goal**: Identify when gold spikes on risk-off events

**Process**:
1. Find major crisis dates (stock crashes, wars)
2. Check gold price reaction
3. Compare to normal volatility
4. Measure persistence (how long does rally last?)
5. Outcome: "Geopolitical shocks → 3-day gold rally average"

### Use Case 4: Predictive Trading
**Goal**: Use patterns to anticipate moves

**Process**:
1. Set alert for CPI release tomorrow
2. Check: Is it expected to beat?
3. If yes: Position for +0.8% gold move
4. If no: Expect neutral/negative move
5. Outcome: "Actionable predictions with quantified edge"

---

## 🚀 Implementation Phases

### Phase 1: MVP 
- ✅ Obsidian vault structure
- ✅ Sample gold price data (1 year)
- ✅ Analysis framework template
- ✅ Python script for data generation
- ✅ Documentation/guides

### Phase 2: Enhancement (Optional)
- Multi-asset analysis (silver, oil, crypto)
- Cross-asset correlation tracking
- Obsidian plugin for automated analysis
- Statistical significance testing

### Phase 3: Scaling (Future)
- Cloud backup of vault
- Collaborative analysis (share findings)
- Machine learning to detect patterns automatically
- Trading system integration
- API to pull your findings

---

## 🎓 Learning Outcomes

After completing analysis, user understands:

1. **Gold Price Drivers**: Which events actually move gold
2. **Magnitude**: How much typical moves are
3. **Timing**: How quickly price responds
4. **Confidence**: Which patterns are reliable
5. **Mechanism**: Why correlations exist
6. **Prediction**: How to anticipate future moves

---

## 🛠️ Technical Stack

| Component | Technology | Why |
|-----------|-----------|-----|
| **Price Data** | yfinance | Free, reliable, easy API |
| **Macro Events** | GDELT | Free, comprehensive, historical |
| **Vault** | Obsidian | Markdown-based, cross-linking, free |
| **Analysis** | Python + Pandas | Data processing, automation |
| **Format** | Markdown | Human-readable, version-controllable |
| **Linking** | Obsidian links | Build knowledge networks |

---

## 📊 Metrics & KPIs

### Vault Health
- Number of documented correlations
- Breadth of events tracked
- Consistency of analysis quality
- Completeness of finding documentation

### Correlation Quality
- Win rate on historical samples
- Number of samples per correlation
- Confidence level distribution
- Pattern consistency across time

### User Activity
- Frequency of analysis additions
- Breadth of correlations discovered
- Accuracy of predictions going forward
- Refinement iterations

---

## ⚠️ Assumptions & Constraints

### Assumptions
- User has 1-2 hours/week for analysis
- User understands basic financial concepts
- Correlations repeat with reasonable consistency
- Historical patterns inform future behavior

### Constraints
- yfinance data goes back to ~1979
- GDELT free tier has limitations
- Market regime changes reduce pattern reliability
- User must manually verify findings

### Limitations
- This is NOT algorithmic trading (requires judgment)
- Correlations break in market dislocations
- Causation ≠ correlation
- Macro events are sometimes priced in advance

---

## 🎯 Out of Scope

**Not Included**:
- Automated trading signals
- Machine learning for pattern detection
- Real-time market alerts
- Sentiment analysis of news
- Factor model/multi-regression analysis
- Portfolio optimization
- Risk management rules

**Why**: 
- These add complexity
- User can layer them on later
- MVP focuses on discovery & documentation
- Manual analysis builds understanding

---

## 🔄 Iterative Improvement

### User Feedback Loop
1. User finds correlation
2. Tests it on new events
3. Documents accuracy
4. Refines mechanism understanding
5. Updates confidence level
6. Repeats with new events

### System Improvement
1. User identifies gaps in event calendar
2. Adds custom events to script
3. Generates updated vault
4. Analyzes with fresh data
5. Tests refined hypotheses
6. Updates documentation

---

## 📚 Related Systems

### Complement With:
- News aggregator (stay on top of macro events)
- Calendar app (alerts for economic releases)
- Trading journal (record predictions)
- Market data terminal (cross-asset analysis)

### Feed Into:
- Trading strategy (use patterns for entry/exit)
- Risk management (position sizing based on confidence)
- Portfolio construction (gold allocation decisions)
- Market intelligence (understanding dynamics)

---

## 🎁 Value Proposition

**For Researchers**: 
Build a documented understanding of price drivers systematically

**For Traders**: 
Develop edge through pattern recognition and quantified confidence

**For Learners**: 
Understand markets deeply through hands-on analysis

**For Investors**: 
Know when gold is likely to move (defensive positioning)

---

## 📞 Support & Maintenance

### Setup Support
- Installation guide (README.md)
- Quick reference (QUICK_REFERENCE.md)
- Example templates (EXAMPLE_ANALYSIS_NOTES.md)
- Troubleshooting section (README.md)

### Ongoing Support
- Script is fully commented
- Customizable event calendar
- Template examples included
- External resource links provided

---

## ✅ Definition of Done

System is complete when:

1. ✅ Vault opens cleanly in Obsidian
2. ✅ Price data is accurate and complete
3. ✅ Event calendar is populated
4. ✅ Analysis framework is clear
5. ✅ Python script runs successfully
6. ✅ Documentation is comprehensive
7. ✅ Examples are complete
8. ✅ User can complete first analysis in <1 hour
9. ✅ System is customizable for other assets
10. ✅ Vault grows with user findings over time

---

## 🚀 Deployment

### Initial Deployment
- Package all files (vault + script + docs)
- Provide one-click Obsidian setup
- Include example analysis
- Test with sample data

### User Onboarding
1. Read START_HERE.md (5 min)
2. Read README.md (15 min)
3. Open vault in Obsidian (2 min)
4. Explore sample data (10 min)
5. Complete first analysis (45 min)
6. Total: ~1.5 hours to full capability

---

## 📊 Success Metrics (Post-Launch)

- User completes first correlation analysis
- User identifies 5+ distinct patterns
- User's predictions match actual price moves
- User continues adding findings month-to-month
- User extends system to other assets
- User reports "eureka moments" about market dynamics

---

## 🎯 Mission

Enable individuals to systematically discover and document correlations between macro events and asset prices, building personal intelligence systems that improve decision-making and understanding of market mechanics.

**End Goal**: Create a thinking tool that helps you understand why markets move, not just predict that they will.

---

**Document Version**: 1.0  
**Last Updated**: 2026-05-29  
**Status**: Complete & Ready for Use  
**Target User**: Traders, investors, researchers interested in macro correlations