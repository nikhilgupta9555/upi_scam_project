# Frontend — Streamlit Dashboard

Standalone UI layer that communicates **exclusively via HTTP** with the FastAPI backend (`backend/api.py`). It has zero Python imports from `backend/`.

## Run Locally
```bash
pip install -r frontend/requirements.txt
streamlit run frontend/dashboard.py
```

By default, the dashboard connects to the live Vercel backend (`https://upi-scam-project-omega.vercel.app`). Switch to **Local API (`127.0.0.1:8000`)** or **Custom URL** in the sidebar, or set the `BACKEND_API_URL` environment variable.
