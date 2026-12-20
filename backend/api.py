"""FastAPI REST Backend for UPI Payment Failures & Fraud Risk Analytics.

Run locally:
    uvicorn backend.api:app --reload --port 8000

Deploy on Vercel:
    Configured via pyproject.toml -> [tool.vercel] entrypoint = "backend.api:app"

Interactive API docs:
    /docs
"""

from typing import Optional
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

from backend import analytics_service as svc

app = FastAPI(
    title="UPI Payment Failures & Fraud Risk API",
    description="SQLite star-schema backend serving KPIs, trends, bank reliability (16 banks), and fraud insights.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _split_csv_param(raw: Optional[str]) -> Optional[list[str]]:
    if not raw:
        return None
    items = [x.strip() for x in raw.split(",") if x.strip()]
    return items or None


@app.get("/")
def root() -> dict:
    return {
        "name": "UPI Payment Failures & Fraud Risk Analytics API",
        "status": "ok",
        "docs": "/docs",
        "endpoints": [
            "/api/health",
            "/api/filters",
            "/api/kpis",
            "/api/monthly-trend",
            "/api/regions",
            "/api/categories",
            "/api/banks",
            "/api/devices",
            "/api/root-causes",
            "/api/transactions?limit=50",
            "/api/data-quality",
        ],
    }


@app.get("/api/health")
def health() -> dict:
    db_exists = svc.DB_PATH.exists()
    options = svc.get_filter_options() if db_exists else {"banks": []}
    return {
        "status": "ok" if db_exists else "missing_database",
        "database_path": str(svc.DB_PATH),
        "bank_count": len(options.get("banks", [])),
    }


@app.get("/api/filters")
def filters() -> dict:
    return svc.get_filter_options()


@app.get("/api/kpis")
def kpis(
    months: Optional[str] = Query(None, description="Comma-separated YYYY-MM values"),
    regions: Optional[str] = Query(None),
    categories: Optional[str] = Query(None),
    banks: Optional[str] = Query(None),
    bank_types: Optional[str] = Query(None),
    devices: Optional[str] = Query(None),
) -> dict:
    return svc.get_kpis(
        months=_split_csv_param(months),
        regions=_split_csv_param(regions),
        categories=_split_csv_param(categories),
        banks=_split_csv_param(banks),
        bank_types=_split_csv_param(bank_types),
        devices=_split_csv_param(devices),
    )


@app.get("/api/monthly-trend")
def monthly_trend(
    months: Optional[str] = None,
    regions: Optional[str] = None,
    categories: Optional[str] = None,
    banks: Optional[str] = None,
    bank_types: Optional[str] = None,
    devices: Optional[str] = None,
) -> list[dict]:
    return svc.get_monthly_trend(
        months=_split_csv_param(months),
        regions=_split_csv_param(regions),
        categories=_split_csv_param(categories),
        banks=_split_csv_param(banks),
        bank_types=_split_csv_param(bank_types),
        devices=_split_csv_param(devices),
    )


@app.get("/api/regions")
def regions_summary(
    months: Optional[str] = None,
    regions: Optional[str] = None,
    categories: Optional[str] = None,
    banks: Optional[str] = None,
    bank_types: Optional[str] = None,
    devices: Optional[str] = None,
) -> list[dict]:
    return svc.get_region_summary(
        months=_split_csv_param(months),
        regions=_split_csv_param(regions),
        categories=_split_csv_param(categories),
        banks=_split_csv_param(banks),
        bank_types=_split_csv_param(bank_types),
        devices=_split_csv_param(devices),
    )


@app.get("/api/categories")
def categories_summary(
    months: Optional[str] = None,
    regions: Optional[str] = None,
    categories: Optional[str] = None,
    banks: Optional[str] = None,
    bank_types: Optional[str] = None,
    devices: Optional[str] = None,
) -> list[dict]:
    return svc.get_category_summary(
        months=_split_csv_param(months),
        regions=_split_csv_param(regions),
        categories=_split_csv_param(categories),
        banks=_split_csv_param(banks),
        bank_types=_split_csv_param(bank_types),
        devices=_split_csv_param(devices),
    )


@app.get("/api/banks")
def banks_summary(
    months: Optional[str] = None,
    regions: Optional[str] = None,
    categories: Optional[str] = None,
    banks: Optional[str] = None,
    bank_types: Optional[str] = None,
    devices: Optional[str] = None,
) -> list[dict]:
    return svc.get_bank_summary(
        months=_split_csv_param(months),
        regions=_split_csv_param(regions),
        categories=_split_csv_param(categories),
        banks=_split_csv_param(banks),
        bank_types=_split_csv_param(bank_types),
        devices=_split_csv_param(devices),
    )


@app.get("/api/devices")
def devices_summary(
    months: Optional[str] = None,
    regions: Optional[str] = None,
    categories: Optional[str] = None,
    banks: Optional[str] = None,
    bank_types: Optional[str] = None,
    devices: Optional[str] = None,
) -> list[dict]:
    return svc.get_device_summary(
        months=_split_csv_param(months),
        regions=_split_csv_param(regions),
        categories=_split_csv_param(categories),
        banks=_split_csv_param(banks),
        bank_types=_split_csv_param(bank_types),
        devices=_split_csv_param(devices),
    )


@app.get("/api/root-causes")
def root_causes(
    months: Optional[str] = None,
    regions: Optional[str] = None,
    categories: Optional[str] = None,
    banks: Optional[str] = None,
    bank_types: Optional[str] = None,
    devices: Optional[str] = None,
) -> list[dict]:
    return svc.get_root_causes(
        months=_split_csv_param(months),
        regions=_split_csv_param(regions),
        categories=_split_csv_param(categories),
        banks=_split_csv_param(banks),
        bank_types=_split_csv_param(bank_types),
        devices=_split_csv_param(devices),
    )


@app.get("/api/transactions")
def transactions(
    months: Optional[str] = None,
    regions: Optional[str] = None,
    categories: Optional[str] = None,
    banks: Optional[str] = None,
    bank_types: Optional[str] = None,
    devices: Optional[str] = None,
    limit: int = Query(50, ge=1, le=500),
) -> list[dict]:
    return svc.get_sample_transactions(
        months=_split_csv_param(months),
        regions=_split_csv_param(regions),
        categories=_split_csv_param(categories),
        banks=_split_csv_param(banks),
        bank_types=_split_csv_param(bank_types),
        devices=_split_csv_param(devices),
        limit=limit,
    )


@app.get("/api/data-quality")
def data_quality() -> list[dict]:
    return svc.get_data_quality_summary()
