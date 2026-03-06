# ⚔️ Competitor Ad War Room

Live competitive intelligence dashboard tracking Meta ads for **Bebodywise**, **Man Matters**, and **Little Joys**.

## What It Does

- Collects competitor Meta ads from 12 brands across 3 target brand verticals
- Detects creative format trends, messaging patterns, and longevity signals
- Identifies **Creative Gaps** — opportunities competitors aren't exploiting
- Generates **AI-powered strategic reports** with 5 Monday Morning Actions

## Competitors Tracked

| Target Brand | Competitors |
|---|---|
| Bebodywise | Nykaa Beauty, Plum Goodness, Dot & Key, Minimalist, Wellbeing Nutrition |
| Man Matters | The Man Company, Traya Health, Ustraa, Beardo |
| Little Joys | Zingavita, OZiva Kids, Himalaya Baby, Wellbeing Nutrition |

## Setup

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. (Optional) Install Playwright browsers for live scraping
playwright install chromium

# 3. (Optional) Set Anthropic API key for AI insights
export ANTHROPIC_API_KEY=your_key_here

# 4. Run the dashboard
streamlit run app.py
```

## Project Structure

```
project/
├── app.py           # Streamlit dashboard
├── scraper.py       # Meta Ad Library scraper (Playwright)
├── database.py      # SQLite storage layer
├── analysis.py      # AI insight engine
├── requirements.txt
└── ads_database.db  # Created automatically on first run
```

## Running the Scraper Separately

```bash
python scraper.py
```

This will attempt live scraping from Meta Ad Library. If scraping fails (network/auth issues), it auto-generates realistic sample data.

## AI Insights

The **Suggest Strategy** button uses Claude (Anthropic API) to analyze competitor patterns. Without an API key, it falls back to rule-based analysis using the same dataset.

Set your key:
```bash
export ANTHROPIC_API_KEY=sk-ant-...
```

## Dashboard Sections

1. **Metrics Bar** — Total ads, new campaigns, proven creatives
2. **Format Distribution** — Video / Static / Carousel breakdown
3. **Theme Analysis** — Which messaging strategies dominate
4. **Brand Activity** — Stacked bar by competitor brand
5. **Monitoring Table** — Full filterable ad inventory
6. **Long Running Ads** — 60+ day creatives (validated winners)
7. **New Campaigns** — ≤14 day launches (fresh activity)
8. **Creative Gap Detector** — Market opportunity signals
9. **Strategy Engine** — AI-generated Monday Morning Actions

## Cloud Deployment

**Streamlit Cloud:**
1. Push to GitHub
2. Connect at share.streamlit.io
3. Set `ANTHROPIC_API_KEY` in secrets

**Docker:**
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY . .
RUN pip install -r requirements.txt
RUN playwright install chromium --with-deps
CMD ["streamlit", "run", "app.py", "--server.port=8501"]
```
