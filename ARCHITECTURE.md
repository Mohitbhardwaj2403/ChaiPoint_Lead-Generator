# Architecture — Chai Point Lead Generation

This repository contains **two separate pipelines** that share concepts (cities, scoring) but **different code paths**. Use this doc to know which command to run and which keys to set.

---

## 1. Sample-data pipeline (database + FastAPI + `streamlit_app`)

**Orchestrator:** `utils/pipeline.py` → `LeadGenerationPipeline`

**Agents:** `agents/lead_finder.py`, `employee_estimator.py`, `machine_predictor.py`, `contact_finder.py`, `insight_generator.py`

**Data:** Curated list in `data/sample_companies.py` (no SerpAPI required for basic runs).

**Entry points:**

| What | Command |
|------|---------|
| CLI | `python run_pipeline.py` |
| Dashboard | `streamlit run dashboard/streamlit_app.py` |
| REST API | `uvicorn api.main:app --reload` → uses `utils.pipeline` |

**Environment (typical):**

| Variable | Purpose |
|----------|---------|
| `DATABASE_URL` | SQLite or PostgreSQL connection string |
| `ANTHROPIC_API_KEY` | Claude — lead insights when `use_ai` is true |

---

## 2. Live API pipeline (SerpAPI / Hunter / LangChain)

**Orchestrator:** `agents/pipeline.py` → `LeadGenerationPipeline`

**Agents:** `lead_finder_agent.py`, `employee_estimator_agent.py`, `machine_predictor_agent.py`, `contact_finder_agent.py`, `insight_generator_agent.py`, `ai_agent.py`

**Data:** SerpAPI (Google Maps / Search), optional Hunter.io, OpenAI/LangChain as configured.

**Entry point:**

| What | Command |
|------|---------|
| Dashboard | `streamlit run dashboard/app.py` |

**Environment (in addition to the above):**

| Variable | Purpose |
|----------|---------|
| `SERPAPI_KEY` | Required for live company discovery |
| `HUNTER_API_KEY` | Contact enrichment (optional in many flows) |
| `OPENAI_API_KEY` | LangChain / GPT where used |
| `USE_LIVE_DATA` | Set to `true` with valid `SERPAPI_KEY` for live mode |

If `SERPAPI_KEY` is missing or `USE_LIVE_DATA` is false, the pipeline may fall back depending on `LeadFinderAgent` initialization.

---

## 3. Shared definitions

- **Cities:** `City` enum in `models/schemas.py`; `all_city_values()` in `models/cities.py` — use `from models.cities import all_city_values` (also re-exported from `models`).
- **Pydantic:** Prefer `Field(default_factory=...)` for list defaults to avoid shared mutable state between requests.

---

## 4. Quick mental model

```
Sample path:  run_pipeline.py / streamlit_app / FastAPI  →  utils.pipeline  →  sample companies
Live path:    streamlit app.py                          →  agents.pipeline   →  SerpAPI + agents
```

Choose the sample path for demos without external API cost; use the live path when keys are configured and you need real discovery.
