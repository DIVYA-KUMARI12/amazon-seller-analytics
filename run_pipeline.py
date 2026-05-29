"""
run_pipeline.py
Master pipeline — runs all steps in order to generate data and train models.
Usage: python run_pipeline.py  (from the project root)
"""
import sys
import os

# Add python/ directory to path so modules can be imported directly
PYTHON_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "python")
sys.path.insert(0, PYTHON_DIR)

SEP = "=" * 60

print(f"\n{SEP}")
print("  Amazon Seller Complaint Analytics — Pipeline Runner")
print(f"{SEP}\n")

# ── Step 1: Generate synthetic data ───────────────────────────────────────────
print("🔄 Step 1/5 — Generating synthetic data...")
import generate_data
generate_data.main()

# ── Step 2: SQL analysis → SQLite + JSON + Excel ──────────────────────────────
print("\n🔄 Step 2/5 — Running SQL analysis...")
import sql_analysis
conn = sql_analysis.load_csv_to_sqlite()
results = sql_analysis.run_queries(conn)
sql_analysis.export_json(results)
sql_analysis.export_excel(results)
sql_analysis.export_raw_excel()
conn.close()

# ── Step 3: Sentiment analysis ────────────────────────────────────────────────
print("\n🔄 Step 3/5 — Running sentiment analysis...")
import sentiment_analysis
sentiment_analysis.main()

# ── Step 4: Escalation predictor (Random Forest) ─────────────────────────────
print("\n🔄 Step 4/5 — Training escalation model...")
import escalation_predictor
escalation_predictor.main()

# ── Step 5: SLA breach predictor (Logistic Regression) ───────────────────────
print("\n🔄 Step 5/5 — Training SLA breach model...")
import sla_predictor
sla_predictor.main()

print(f"\n{SEP}")
print("  ✅ All 5 steps complete!")
print("  📊 Open dashboard/index.html in your browser")
print(f"{SEP}\n")
