"""Backwards-compatible entry point forwarding to frontend/dashboard.py.

Preferred commands:
    Frontend (Direct mode): streamlit run frontend/dashboard.py
    Backend API (optional): uvicorn backend.api:app --reload --port 8000
"""

from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from frontend.dashboard import main

if __name__ == "__main__":
    main()
