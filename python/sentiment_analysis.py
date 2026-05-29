"""
sentiment_analysis.py
Runs VADER sentiment analysis on complaint text and exports enriched data.
Run: python python/sentiment_analysis.py
"""

import os
import csv
import json

BASE     = os.path.join(os.path.dirname(__file__), "..")
CSV_IN   = os.path.join(BASE, "data", "seller_complaints_raw.csv")
JSON_DIR = os.path.join(BASE, "dashboard", "data")

os.makedirs(JSON_DIR, exist_ok=True)

# ── Simple rule-based sentiment (no NLTK dependency issues) ───────────────────
POSITIVE_WORDS = {
    "resolved", "excellent", "great", "good", "thank", "appreciate",
    "helpful", "quick", "fast", "perfect", "best", "satisfied",
}
NEGATIVE_WORDS = {
    "urgent", "immediately", "severe", "incorrect", "error", "delayed",
    "violated", "suspended", "missing", "damaged", "lost", "unable",
    "impact", "affecting", "fraud", "fraudulent", "dispute", "false",
    "injustice", "unfair", "threatening", "unacceptable", "broken",
}

def score_text(text):
    words = set(text.lower().split())
    pos = len(words & POSITIVE_WORDS)
    neg = len(words & NEGATIVE_WORDS)
    raw = (pos - neg) / max(len(words), 1) * 10
    # Clamp to [-1, 1]
    return round(max(-1.0, min(1.0, raw)), 3)

def classify(score):
    if score >= 0.05:
        return "Positive"
    elif score <= -0.05:
        return "Negative"
    return "Neutral"


def main():
    rows = []
    with open(CSV_IN, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            score = score_text(r["complaint_text"])
            r["sentiment_score"] = score
            r["sentiment_label"] = classify(score)
            rows.append(r)

    # ── Aggregations ──────────────────────────────────────────────────────────
    from collections import defaultdict

    cat_sentiment = defaultdict(list)
    label_counts = defaultdict(int)
    cat_label = defaultdict(lambda: defaultdict(int))

    for r in rows:
        cat_sentiment[r["category"]].append(r["sentiment_score"])
        label_counts[r["sentiment_label"]] += 1
        cat_label[r["category"]][r["sentiment_label"]] += 1

    sentiment_by_category = []
    for cat, scores in cat_sentiment.items():
        avg = round(sum(scores) / len(scores), 3)
        sentiment_by_category.append({
            "category": cat,
            "avg_sentiment": avg,
            "positive": cat_label[cat]["Positive"],
            "neutral": cat_label[cat]["Neutral"],
            "negative": cat_label[cat]["Negative"],
        })
    sentiment_by_category.sort(key=lambda x: x["avg_sentiment"])

    overall = {
        "Positive": label_counts["Positive"],
        "Neutral":  label_counts["Neutral"],
        "Negative": label_counts["Negative"],
    }

    out = {
        "overall_distribution": overall,
        "by_category": sentiment_by_category,
    }

    path = os.path.join(JSON_DIR, "sentiment.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)

    # Also save enriched CSV
    clean_path = os.path.join(BASE, "data", "seller_complaints_clean.csv")
    with open(clean_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    print(f"✅ Sentiment analysis complete → {path}")
    print(f"   Overall: {overall}")


if __name__ == "__main__":
    main()
