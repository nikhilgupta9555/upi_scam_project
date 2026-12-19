"""Create SQLite star-schema DB, load cleaned CSVs, and run all 7 SQL queries.

Reads:  sql/schema.sql
        sql/queries.sql
        data/clean/*.csv
Writes: data/upi_analytics.db
        reports/sql_results/<query_name>.csv
"""

from pathlib import Path
import re
import sqlite3
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
CLEAN_DIR = BASE_DIR / "data" / "clean"
DB_PATH = BASE_DIR / "data" / "upi_analytics.db"
SCHEMA_PATH = BASE_DIR / "sql" / "schema.sql"
QUERIES_PATH = BASE_DIR / "sql" / "queries.sql"
RESULTS_DIR = BASE_DIR / "reports" / "sql_results"

LOAD_ORDER = [
    ("dim_date", "dim_date.csv"),
    ("dim_region", "dim_region.csv"),
    ("dim_merchant_category", "dim_merchant_category.csv"),
    ("dim_bank", "dim_bank.csv"),
    ("dim_device", "dim_device.csv"),
    ("fact_transactions", "fact_transactions.csv"),
]


def parse_named_queries(sql_text: str) -> list[tuple[str, str]]:
    """Split sql/queries.sql into (query_name, sql_statement) pairs."""
    pattern = re.compile(r"--\s*QUERY_NAME:\s*(\w+)")
    matches = list(pattern.finditer(sql_text))
    queries: list[tuple[str, str]] = []
    for i, match in enumerate(matches):
        name = match.group(1)
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(sql_text)
        block = sql_text[start:end].strip()
        # Keep only from first SQL keyword line / remove trailing semicolons safely
        sql_lines = [ln for ln in block.splitlines() if not ln.strip().startswith("--")]
        stmt = "\n".join(sql_lines).strip().rstrip(";")
        if stmt:
            queries.append((name, stmt))
    return queries


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
        conn.executescript(schema_sql)

        # Load dimensions first, then fact table to satisfy FK constraints
        print(f"Created SQLite database: {DB_PATH}")
        for table_name, csv_name in LOAD_ORDER:
            df = pd.read_csv(CLEAN_DIR / csv_name)
            df.to_sql(table_name, conn, if_exists="append", index=False)
            cnt = conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
            print(f"  Loaded {table_name:<22}: {cnt:>6,} rows")

        # Verify FK integrity via SQLite built-in check
        fk_errors = conn.execute("PRAGMA foreign_key_check;").fetchall()
        if fk_errors:
            raise RuntimeError(f"Foreign key violations detected: {fk_errors[:5]}")
        print("  PRAGMA foreign_key_check : PASS (0 violations)")

        # Run every query in sql/queries.sql and export CSV
        queries = parse_named_queries(QUERIES_PATH.read_text(encoding="utf-8"))
        print(f"\nExecuting {len(queries)} SQL queries from {QUERIES_PATH.name}:")
        for q_name, q_sql in queries:
            res_df = pd.read_sql_query(q_sql, conn)
            out_path = RESULTS_DIR / f"{q_name}.csv"
            res_df.to_csv(out_path, index=False)
            print(f"  Saved {out_path.name:<32} ({len(res_df)} rows)")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
