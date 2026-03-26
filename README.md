# 🍵 ChaiPoint Lead Generation System

AI-powered B2B lead discovery for tea vending machine deployment across Indian corporate offices.

**Architecture (two pipelines, shared models):** see [ARCHITECTURE.md](ARCHITECTURE.md) for which entry points use sample data vs SerpAPI, and which environment variables each path needs.

---

## 🏗️ Repository layout

```
chaipoint_leads/
├── agents/                     # “Simple” agents + * *_agent.py (live SerpAPI path)
├── api/main.py                 # FastAPI — uses utils.pipeline
├── dashboard/
│   ├── app.py                  # Streamlit — uses agents.pipeline (live)
│   └── streamlit_app.py        # Streamlit — uses utils.pipeline + DB
├── database/models.py
├── data/sample_companies.py
├── models/                     # `schemas.py`, `cities.py` (`all_city_values`)
├── tests/                      # pytest
├── utils/pipeline.py           # Sample-data pipeline
├── run_pipeline.py
├── ARCHITECTURE.md
├── requirements.txt
└── .env.example
```

Copy `.env.example` to `.env` and keep `.env` **out of git** (see `.gitignore`).

---

## ⚙️ Installation

### Step 1: Clone & Setup

```bash
git clone <your-repo>
cd chaipoint_leads
python -m venv venv
source venv/bin/activate        # Mac/Linux
# OR
venv\Scripts\activate           # Windows
pip install -r requirements.txt
```

### Step 2: Configure Environment

```bash
cp .env.example .env
# Edit .env and add your Anthropic API key
```

Your `.env` file:
```
ANTHROPIC_API_KEY=sk-ant-...your-key-here...
DATABASE_URL=sqlite:///./chaipoint.db     # SQLite (no setup needed)
# DATABASE_URL=postgresql://postgres:password@localhost:5432/chaipoint_leads
```

---

## 🚀 How to Run

### Option A: Command Line

```bash
# Run for all cities with AI
python run_pipeline.py

# Run without AI (faster, no API cost)
python run_pipeline.py --no-ai

# Run for one city only
python run_pipeline.py --city Delhi

# Process only 5 companies (for testing)
python run_pipeline.py --limit 5 --no-ai
```

### Option B: Streamlit Dashboard

```bash
# Sample-data pipeline + database charts
streamlit run dashboard/streamlit_app.py

# Live SerpAPI / LangChain pipeline (requires keys in .env)
streamlit run dashboard/app.py
# Opens at http://localhost:8501
```

### Option C: FastAPI REST Server

```bash
uvicorn api.main:app --reload
# API at http://localhost:8000
# Docs at http://localhost:8000/docs
```

Then call the pipeline:
```bash
curl -X POST http://localhost:8000/api/run-pipeline \
  -H "Content-Type: application/json" \
  -d '{"cities": ["Delhi", "Bangalore"], "use_ai": true}'
```

---

## 📊 Sample Output

| Company | City | Employees | Machines | Contact | Role | Score |
|---|---|---|---|---|---|---|
| TCS | Mumbai | 7,843 | 98 | Priya Sharma | Admin Manager | High |
| Razorpay | Bangalore | 2,731 | 35 | Rahul Patel | HR Manager | High |
| Gartner | Gurgaon | 1,089 | 14 | Amit Gupta | Facilities Mgr | Medium |
| PwC India | Delhi | 1,156 | 15 | Sneha Singh | Admin Manager | High |

---

## 🤖 Agent Architecture

```
Input: Target Cities
       ↓
[LeadFinderAgent] ──────→ Company list (name, city, industry, website)
       ↓
[EmployeeEstimatorAgent] → Adds employee_count + source
       ↓
[MachinePredictorAgent] ─→ Adds machines_recommended (1 per 80 employees)
       ↓
[ContactFinderAgent] ────→ Adds contact_name, contact_role, contact_linkedin
       ↓
[InsightGeneratorAgent] ─→ Adds lead_score, why_good_target, sales_approach
       ↓
[Database] ──────────────→ Saves to SQLite / PostgreSQL
       ↓
Output: Lead table + Dashboard + CSV export
```

---

## 💡 Business Rules

- **Machine Ratio**: 1 vending machine per 80 employees (configurable)
- **Revenue Estimate**: ₹10/cup × 150 cups/day × 26 working days/month
- **Lead Score**:
  - **High** → 500+ employees, IT/Finance/BPO industry
  - **Medium** → 150–499 employees, any corporate sector
  - **Low** → <150 employees

---

## 🔮 Production Upgrades

To go from demo → production, replace mock data sources with:

| Component | Production Source |
|---|---|
| Company Discovery | Google Maps Places API, LinkedIn scraper |
| Employee Count | LinkedIn company pages, Clearbit API |
| Contact Discovery | Hunter.io API, LinkedIn Sales Navigator |
| Data Storage | PostgreSQL (already supported) |
| Scheduling | Celery + Redis for background jobs |

---

## 🧪 Tests

```bash
pip install -r requirements.txt
pytest tests/ -v
```

## 📦 Dependencies

| Package | Purpose |
|---|---|
| `anthropic` | Claude AI API for lead scoring |
| `langchain` | AI agent framework |
| `fastapi` | REST API backend |
| `streamlit` | Interactive dashboard |
| `sqlalchemy` | Database ORM |
| `plotly` | Charts in dashboard |
| `pandas` | Data manipulation |
| `pytest` | Unit tests |

