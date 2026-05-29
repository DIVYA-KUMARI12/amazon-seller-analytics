"""
sql_analysis.py
Loads the CSV into SQLite, runs all analytical queries, and exports results
to Excel and JSON (for the dashboard).
Run: python python/sql_analysis.py
"""

import os
import sqlite3
import csv
import json
import sys

try:
    import pandas as pd
    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False

BASE = os.path.join(os.path.dirname(__file__), "..")
CSV_PATH  = os.path.join(BASE, "data", "seller_complaints_raw.csv")
DB_PATH   = os.path.join(BASE, "sql",  "seller_complaints.db")
JSON_DIR  = os.path.join(BASE, "dashboard", "data")
XLS_PATH  = os.path.join(BASE, "reports", "sql_results.xlsx")

os.makedirs(JSON_DIR, exist_ok=True)
os.makedirs(os.path.join(BASE, "reports"), exist_ok=True)

# ── Load CSV → SQLite ──────────────────────────────────────────────────────────
def load_csv_to_sqlite():
    conn = sqlite3.connect(DB_PATH)
    cur  = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS complaints")
    cur.execute("""
        CREATE TABLE complaints (
            ticket_id TEXT, seller_id TEXT, complaint_date TEXT,
            category TEXT, sub_category TEXT, complaint_text TEXT,
            priority TEXT, assigned_agent TEXT,
            first_response_hrs REAL, resolution_hrs REAL, sla_target_hrs INTEGER,
            sla_breached INTEGER, escalated INTEGER, escalation_reason TEXT,
            refund_issued INTEGER, refund_amount REAL,
            resolution_status TEXT, seller_satisfaction_score INTEGER,
            region TEXT, marketplace TEXT
        )
    """)
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = [(
            r["ticket_id"], r["seller_id"], r["complaint_date"],
            r["category"], r["sub_category"], r["complaint_text"],
            r["priority"], r["assigned_agent"],
            float(r["first_response_hrs"]), float(r["resolution_hrs"]),
            int(r["sla_target_hrs"]), int(r["sla_breached"]),
            int(r["escalated"]), r["escalation_reason"],
            int(r["refund_issued"]), float(r["refund_amount"]),
            r["resolution_status"], int(r["seller_satisfaction_score"]),
            r["region"], r["marketplace"]
        ) for r in reader]
    cur.executemany("INSERT INTO complaints VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", rows)
    conn.commit()
    print(f"  Loaded {len(rows)} rows into SQLite → {DB_PATH}")
    return conn

# ── Queries ────────────────────────────────────────────────────────────────────
QUERIES = {
    "category_volume": """
        SELECT category,
               COUNT(*) AS total_tickets,
               ROUND(AVG(resolution_hrs),1) AS avg_resolution_hrs,
               ROUND(100.0*SUM(sla_breached)/COUNT(*),1) AS sla_breach_pct,
               ROUND(AVG(seller_satisfaction_score),2) AS avg_satisfaction
        FROM complaints
        GROUP BY category
        ORDER BY total_tickets DESC
    """,
    "monthly_trends": """
        SELECT SUBSTR(complaint_date,1,7) AS month,
               COUNT(*) AS total_tickets,
               SUM(sla_breached) AS sla_breaches,
               SUM(escalated) AS escalations,
               ROUND(AVG(resolution_hrs),1) AS avg_resolution_hrs
        FROM complaints
        GROUP BY month
        ORDER BY month
    """,
    "escalation_by_category": """
        SELECT category,
               COUNT(*) AS total,
               SUM(escalated) AS escalated_count,
               ROUND(100.0*SUM(escalated)/COUNT(*),1) AS escalation_rate_pct
        FROM complaints
        GROUP BY category
        ORDER BY escalation_rate_pct DESC
    """,
    "escalation_reasons": """
        SELECT escalation_reason, COUNT(*) AS count
        FROM complaints
        WHERE escalated=1 AND escalation_reason != ''
        GROUP BY escalation_reason
        ORDER BY count DESC
    """,
    "refund_analysis": """
        SELECT category,
               SUM(refund_issued) AS refunds_issued,
               ROUND(SUM(refund_amount),2) AS total_refund_usd,
               ROUND(AVG(refund_amount) FILTER (WHERE refund_issued=1),2) AS avg_refund_usd
        FROM complaints
        GROUP BY category
        ORDER BY total_refund_usd DESC
    """,
    "agent_performance": """
        SELECT assigned_agent,
               COUNT(*) AS tickets_handled,
               ROUND(AVG(resolution_hrs),1) AS avg_resolution_hrs,
               SUM(sla_breached) AS sla_breaches,
               ROUND(AVG(seller_satisfaction_score),2) AS avg_satisfaction,
               ROUND(100.0*SUM(escalated)/COUNT(*),1) AS escalation_rate_pct
        FROM complaints
        GROUP BY assigned_agent
        ORDER BY avg_satisfaction DESC
    """,
    "priority_breakdown": """
        SELECT priority,
               COUNT(*) AS tickets,
               ROUND(100.0*SUM(sla_breached)/COUNT(*),1) AS sla_breach_pct,
               ROUND(100.0*SUM(escalated)/COUNT(*),1) AS escalation_pct,
               ROUND(AVG(seller_satisfaction_score),2) AS avg_satisfaction
        FROM complaints
        GROUP BY priority
        ORDER BY CASE priority WHEN 'Critical' THEN 1 WHEN 'High' THEN 2
                               WHEN 'Medium' THEN 3 ELSE 4 END
    """,
    "region_performance": """
        SELECT region,
               COUNT(*) AS tickets,
               ROUND(AVG(resolution_hrs),1) AS avg_resolution_hrs,
               ROUND(100.0*SUM(sla_breached)/COUNT(*),1) AS sla_breach_pct,
               ROUND(AVG(seller_satisfaction_score),2) AS avg_satisfaction
        FROM complaints
        GROUP BY region
        ORDER BY tickets DESC
    """,
    "satisfaction_by_category_region": """
        SELECT category, region,
               ROUND(AVG(seller_satisfaction_score),2) AS avg_satisfaction
        FROM complaints
        GROUP BY category, region
        ORDER BY category, region
    """,
    "kpi_summary": """
        SELECT
            COUNT(*) AS total_tickets,
            ROUND(100.0*SUM(escalated)/COUNT(*),1) AS escalation_rate_pct,
            ROUND(100.0*SUM(sla_breached)/COUNT(*),1) AS sla_breach_rate_pct,
            ROUND(AVG(resolution_hrs),1) AS avg_resolution_hrs,
            ROUND(AVG(seller_satisfaction_score),2) AS avg_satisfaction,
            SUM(refund_issued) AS total_refunds,
            ROUND(SUM(refund_amount),2) AS total_refund_usd
        FROM complaints
    """,
}


def run_queries(conn):
    results = {}
    cur = conn.cursor()
    for name, sql in QUERIES.items():
        cur.execute(sql)
        cols = [d[0] for d in cur.description]
        rows = [dict(zip(cols, row)) for row in cur.fetchall()]
        results[name] = {"columns": cols, "rows": rows}
        print(f"  ✅ {name}: {len(rows)} rows")
    return results


def export_json(results):
    for name, data in results.items():
        path = os.path.join(JSON_DIR, f"{name}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    print(f"  JSON files → {JSON_DIR}")


def export_excel(results):
    if not HAS_PANDAS:
        print("  pandas not installed, skipping Excel export")
        return
    try:
        with pd.ExcelWriter(XLS_PATH, engine="openpyxl") as writer:
            for name, data in results.items():
                df = pd.DataFrame(data["rows"])
                df.to_excel(writer, sheet_name=name[:31], index=False)
        print(f"  Excel → {XLS_PATH}")
    except Exception as e:
        print(f"  Excel export skipped: {e}")


def export_raw_excel():
    if not HAS_PANDAS:
        return
    try:
        df = pd.read_csv(CSV_PATH)
        path = os.path.join(BASE, "reports", "seller_complaints_clean.xlsx")
        df.to_excel(path, index=False)
        print(f"  Raw data Excel → {path}")
    except Exception as e:
        print(f"  Raw Excel skipped: {e}")


if __name__ == "__main__":
    print("\n🔄 Loading CSV → SQLite...")
    conn = load_csv_to_sqlite()
    print("\n🔄 Running SQL queries...")
    results = run_queries(conn)
    print("\n🔄 Exporting JSON for dashboard...")
    export_json(results)
    print("\n🔄 Exporting Excel reports...")
    export_excel(results)
    export_raw_excel()
    conn.close()
    print("\n✅ SQL analysis complete!")
