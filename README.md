# SmartGrid-X
### AI-Powered Grid Stability Analytics & Climate Stress-Testing Platform

A full-stack ML platform that helps electrical grid operators predict 
demand, identify overload risk, simulate climate scenarios, and get 
AI-assisted mitigation guidance.

> **4th year portfolio project** — Python · FastAPI · LightGBM · SHAP · 
> React · Redis · PostgreSQL · pgvector · LlamaIndex · Gemini

---

## What It Does

| Feature | Description |
|---|---|
| **Demand Forecasting** | LightGBM predicts hourly MW demand — 99.7% R² on unseen 2018 data |
| **Overload Risk** | Binary classifier with 99.96% ROC-AUC, catches 96% of real overload events |
| **Weather Simulator** | Adjust temperature/humidity sliders — instantly see grid impact |
| **Explainable AI** | Every prediction explained via SHAP — no black box |
| **AI Copilot** | RAG pipeline over grid operational documents — cited, grounded responses |

---

## Demo Screenshots

### Dashboard
![Dashboard](docs/screenshots/dashboard.png)

### Weather Simulator
![Simulator](docs/screenshots/simulator.png)

### AI Copilot
![Copilot](docs/screenshots/copilot.png)

### Forecast with Confidence Band
![Forecast](docs/screenshots/forecast.png)

---

## Architecture

React Dashboard (Vite + Tailwind + Recharts)
↓
FastAPI Backend
├── LightGBM Forecaster R² = 0.9973
├── LightGBM Classifier AUC = 0.9996
├── SHAP Explainer per-prediction attribution
├── Redis Cache simulation result caching
└── RAG Copilot pgvector + LlamaIndex + Gemini
↓
PostgreSQL + pgvector
├── 145,056 rows × 64 engineered features
├── Prediction history log
├── Simulation session history
└── Document embeddings (5 operational documents)


---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React 18, Vite, Tailwind CSS, Recharts, React Query |
| Backend | FastAPI, Uvicorn, Pydantic |
| Caching | Redis (simulation result cache, 15min TTL) |
| Database | PostgreSQL 16 + pgvector 0.8.6 |
| ML | LightGBM 4.7, SHAP 0.52, scikit-learn |
| LLM | Gemini Flash (via Google AI SDK) |
| RAG | LlamaIndex, BAAI/bge-small-en-v1.5 embeddings |
| Data | PJM Hourly Energy (Kaggle) + Open-Meteo Weather API |
| Deployment | Docker, Docker Compose |

---

## Key Results

| Model | Metric | Value |
|---|---|---|
| Demand Forecaster | Test MAE | 242.3 MW |
| Demand Forecaster | Test MAPE | 0.75% |
| Demand Forecaster | Test R² | 0.9973 |
| Risk Classifier | Test ROC-AUC | 0.9996 |
| Risk Classifier | Overload Recall | 96% (missed 9 of 234) |

---

## Project Structure

smartgrid-x/
├── backend/ FastAPI app
│ ├── core/ config, model loader
│ ├── services/ inference, simulator, cache, copilot
│ └── schemas/ Pydantic request/response models
├── frontend/ React dashboard
│ └── src/
│ ├── api/ API client
│ ├── components/ layout + UI components
│ └── pages/ Dashboard, Forecast, Simulator, Explainability, Copilot
├── scripts/
│ ├── etl/ data pipeline (4 scripts)
│ ├── ml/ model training (6 scripts)
│ └── rag/ document indexing
├── data/
│ ├── raw/ PJM + weather CSVs (not in repo — see Setup)
│ └── processed/ feature-engineered dataset (not in repo)
├── models/ trained .pkl files (not in repo — see Setup)
├── data/documents/ 5 grid operational documents for RAG
├── sql/ PostgreSQL schema
└── docs/ phase-by-phase engineering notes


---

## Setup

> ⚠️ **Note:** The trained model files and datasets are not included in 
> this repo (too large for GitHub). You need to run the data pipeline 
> and training scripts once to generate them. Full setup takes 
> approximately 2-3 hours.

### Prerequisites

- Python 3.12+
- Node.js 22+
- Docker Desktop
- A free Gemini API key → https://aistudio.google.com/apikey
- Kaggle account → https://kaggle.com (for PJM dataset)

### 1. Clone and install Python dependencies

```bash
git clone https://github.com/YOURUSERNAME/smartgrid-x.git
cd smartgrid-x
python -m venv venv
source venv/Scripts/activate   # Windows Git Bash
# source venv/bin/activate     # Mac/Linux
pip install -r requirements.txt
```

### 2. Start databases with Docker

```bash
# PostgreSQL with pgvector
docker run -d --name smartgrid-postgres \
  -e POSTGRES_USER=smartgrid \
  -e POSTGRES_PASSWORD=smartgrid \
  -e POSTGRES_DB=smartgridx \
  -p 5433:5432 \
  -v smartgrid-pgdata:/var/lib/postgresql/data \
  pgvector/pgvector:pg16

# Redis
docker run -d --name smartgrid-redis \
  -p 6379:6379 redis:7-alpine

# Enable pgvector
docker exec -it smartgrid-postgres psql -U smartgrid -d smartgridx \
  -c "CREATE EXTENSION IF NOT EXISTS vector;"
```

### 3. Configure environment

Create a `.env` file in the project root:

DATABASE_URL=postgresql://smartgrid:smartgrid@127.0.0.1:5433/smartgridx
REDIS_URL=redis://127.0.0.1:6379
GEMINI_API_KEY=your_gemini_api_key_here
LLM_PROVIDER=gemini


### 4. Download the PJM dataset

Go to https://www.kaggle.com/datasets/robikscube/hourly-energy-consumption

Download and place `PJME_hourly.csv` in `data/raw/`

### 5. Run the data pipeline

```bash
python scripts/etl/01_fetch_weather.py     # ~3 min — fetches weather data
python scripts/etl/02_clean_merge.py       # ~1 min — cleans and joins
python scripts/etl/03_feature_engineering.py  # ~2 min — builds 64 features
python scripts/etl/04_load_to_postgres.py  # ~3 min — loads to PostgreSQL
```

### 6. Train the models

```bash
python scripts/ml/03_train_forecaster.py   # ~5 min
python scripts/ml/04_train_classifier.py   # ~2 min
python scripts/ml/05_shap.py              # ~3 min
python scripts/ml/06_save_model_info.py   # <1 min
```

### 7. Build the RAG index

```bash
python scripts/rag/01_build_index.py      # ~2 min
```

### 8. Start the backend

```bash
uvicorn backend.main:app --reload --port 8000
```

Visit **http://127.0.0.1:8000/docs** to see the auto-generated API docs.

### 9. Start the frontend

Open a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Visit **http://localhost:5173**

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | System status — models, DB, Redis |
| POST | `/api/forecast` | Demand + overload prediction with SHAP |
| POST | `/api/simulate` | Weather what-if simulation (Redis cached) |
| GET | `/api/explain/{type}` | Global SHAP feature importance |
| POST | `/api/copilot` | RAG-powered operational guidance |
| GET | `/api/history` | Recent prediction log |

---

## Engineering Notes

Detailed phase-by-phase documentation in `/docs`:

- [`PHASE1_NOTES.md`](docs/PHASE1_NOTES.md) — Data engineering, DST bug fix, feature decisions
- [`PHASE2_NOTES.md`](docs/PHASE2_NOTES.md) — ML modeling, evaluation, SHAP analysis
- [`PHASE3_NOTES.md`](docs/PHASE3_NOTES.md) — FastAPI backend, Redis caching design
- [`PHASE4_NOTES.md`](docs/PHASE4_NOTES.md) — RAG copilot, pgvector, prompt engineering
- [`PHASE5_NOTES.md`](docs/PHASE5_NOTES.md) — React frontend, design system

---

## Why These Specific Choices

**LightGBM over XGBoost** — faster training on tabular time-series data, native quantile regression support for confidence intervals.

**pgvector over Chroma/Pinecone** — we already have PostgreSQL running; adding a separate vector database for 25 document chunks would be overengineering.

**Redis for simulation caching only** — scoped to one clear job (cache simulation results by input hash + model version). Not used as a general-purpose queue or session store.

**p95 overload threshold** — the PJM dataset has no stated capacity limit. Using the 95th percentile of actual demand is more defensible than an arbitrary fixed number.

**Gemini Flash over GPT-4** — free tier provides 1M tokens/day, no credit card required, 1-3 second response time vs 25 seconds with local CPU inference.