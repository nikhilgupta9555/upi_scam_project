# Backend — FastAPI REST API

Lightweight Python backend powered strictly by the standard library (`sqlite3`, `csv`) plus `fastapi` and `uvicorn`. Reads from `data/upi_analytics.db` and `reports/data_quality_log.csv`.

## Run Locally
```bash
pip install -r backend/requirements.txt
uvicorn backend.api:app --reload --port 8000
```

- API root: `http://127.0.0.1:8000/`
- Swagger docs: `http://127.0.0.1:8000/docs`

## Deployment
Configured for Vercel via root `pyproject.toml` (`entrypoint = "backend.api:app"`) and `.vercelignore`.
