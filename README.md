# Macro Analysis Engine

An advanced, AI-powered macro-economic terminal and predictive reasoning engine designed to correlate global macroeconomic events with XAUUSD (Gold) price movements. 

This repository serves as a fully integrated **Personal Intelligence System**, combining historical data mining, real-time economic calendars, machine learning pattern recognition (KMeans), and large language model reasoning (Llama 3 70B via NVIDIA NIM) to generate Bloomberg-style market analysis.

## 🚀 Key Features

*   **18-Year Historical Database:** Access over 5,900 macro events and gold price reactions across 343 clustered volatility patterns.
*   **Real-time Predictive News Calendar:** A seamless, unified web dashboard that integrates historical API data with live updates from Forex Factory.
*   **Algorithmic Date Projector:** Dynamically projects economic release dates through the end of the year to accurately forecast upcoming macro events.
*   **Layer 3 - Case Matcher:** A machine learning clustering engine (`scikit-learn`) that identifies the top 15 most similar historical market conditions to an upcoming event, analyzing ATR, RSI, moving averages, and pre-event returns.
*   **Layer 4 - AI Reasoning Engine:** Automates the creation of professional pre-event analysis notes by passing the historical matches into an NVIDIA NIM endpoint (`meta/llama-3.3-70b-instruct`) for cognitive synthesis.
*   **Obsidian Integration:** All analysis reports are seamlessly parsed into Markdown and stored in a beautifully linked local Obsidian vault for knowledge mapping.

## 🛠 Architecture

The Engine is built across a robust Python pipeline:

1.  **Data Ingestion:** Scripts like `fetch_economic_calendar.py` and `fetch_gold_data.py` actively pull live market and economic data.
2.  **Pattern Library:** The vault holds `pattern_library.json`, containing highly structured historical price action clusters.
3.  **Local Dashboard Server:** `dashboard_server.py` runs a lightweight Flask server, providing a premium frontend UI built with HTML/Tailwind CSS, including interactive tables and date filtering.
4.  **AI Pipeline:** `case_matcher.py` (KMeans similarities) hands off data to `reasoning_engine.py` (LLM Generation), feeding directly into the UI dashboard's markdown rendering engine.

## ⚙️ Quick Start

**1. Install Dependencies**
```bash
pip install -r requirements.txt
# (Pandas, Numpy, Scikit-Learn, Flask)
```

**2. Boot the Dashboard**
Launch the local web terminal to view the predictive calendar and interact with the AI logic.
```bash
python dashboard_server.py
```
Then navigate to `http://localhost:5000` in your web browser.

**3. Run an Analysis**
Click the "⚡ Analyze Event" button on the UI, or run it headless from the terminal:
```bash
python case_matcher.py --event "CPI y/y"
python reasoning_engine.py
```

## 📝 Configuration

Ensure your API keys (like the NVIDIA NIM key and FMP Key) are stored in your environment or within the `.env` file to enable the automated analysis pipelines and historical data syncs.
