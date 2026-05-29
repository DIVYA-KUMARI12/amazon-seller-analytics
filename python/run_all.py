"""
run_all.py
Master pipeline — run all steps in order.
Usage: python python/run_all.py
"""
import subprocess
import sys
import os

BASE = os.path.dirname(__file__)

steps = [
    ("Generating synthetic data",    [sys.executable, os.path.join(BASE, "generate_data.py")]),
    ("Running SQL analysis",         [sys.executable, os.path.join(BASE, "sql_analysis.py")]),
    ("Running sentiment analysis",   [sys.executable, os.path.join(BASE, "sentiment_analysis.py")]),
    ("Training escalation model",    [sys.executable, os.path.join(BASE, "escalation_predictor.py")]),
    ("Training SLA breach model",    [sys.executable, os.path.join(BASE, "sla_predictor.py")]),
]

print("\n" + "="*60)
print("  Amazon Seller Complaint Analytics — Pipeline Runner")
print("="*60 + "\n")

for label, cmd in steps:
    print(f"\n🔄 {label}...")
    result = subprocess.run(cmd, capture_output=False)
    if result.returncode != 0:
        print(f"❌ Step failed: {label}")
        sys.exit(1)

print("\n" + "="*60)
print("  ✅ All steps complete!")
print("  📊 Open dashboard/index.html in your browser")
print("="*60 + "\n")
