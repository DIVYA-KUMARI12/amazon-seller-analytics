"""
sla_predictor.py
Trains a Logistic Regression model to predict SLA breaches.
Exports: model metrics JSON for the dashboard.
Run: python python/sla_predictor.py
"""

import os
import csv
import json
import random
import math
from collections import Counter

BASE     = os.path.join(os.path.dirname(__file__), "..")
CSV_PATH = os.path.join(BASE, "data", "seller_complaints_raw.csv")
JSON_DIR = os.path.join(BASE, "dashboard", "data")

os.makedirs(JSON_DIR, exist_ok=True)

CATEGORY_MAP = {
    "Account Health": 0, "Payments": 1, "Listings": 2, "FBA": 3,
    "Returns": 4, "Suspensions": 5, "A-to-Z Claims": 6,
}
PRIORITY_MAP = {"Low": 0, "Medium": 1, "High": 2, "Critical": 3}
REGION_MAP   = {"NA": 0, "EU": 1, "FE": 2, "IN": 3}


def load_data():
    rows = []
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append(r)
    return rows


def extract_features(r):
    return [
        CATEGORY_MAP.get(r["category"], 0),
        PRIORITY_MAP.get(r["priority"], 1),
        float(r["first_response_hrs"]),
        len(r["complaint_text"]),
        REGION_MAP.get(r["region"], 0),
        int(r["refund_issued"]),
    ]


FEATURE_NAMES = [
    "Category", "Priority", "First Response Hrs",
    "Complaint Text Length", "Region", "Refund Issued",
]


# ── Logistic Regression (manual SGD) ─────────────────────────────────────────
def sigmoid(z):
    return 1 / (1 + math.exp(-max(-500, min(500, z))))


def normalize(X):
    n_feat = len(X[0])
    means = [sum(x[j] for x in X) / len(X) for j in range(n_feat)]
    stds  = [
        math.sqrt(sum((x[j] - means[j]) ** 2 for x in X) / len(X)) or 1
        for j in range(n_feat)
    ]
    Xn = [[(x[j] - means[j]) / stds[j] for j in range(n_feat)] for x in X]
    return Xn, means, stds


def apply_norm(X, means, stds):
    return [[(x[j] - means[j]) / stds[j] for j in range(len(x))] for x in X]


class LogisticRegression:
    def __init__(self, lr=0.1, epochs=200, l2=0.01):
        self.lr = lr
        self.epochs = epochs
        self.l2 = l2
        self.weights = None
        self.bias = 0.0

    def fit(self, X, y):
        n, m = len(X), len(X[0])
        self.weights = [0.0] * m
        for epoch in range(self.epochs):
            for i in range(n):
                z = sum(self.weights[j] * X[i][j] for j in range(m)) + self.bias
                pred = sigmoid(z)
                err = pred - y[i]
                for j in range(m):
                    self.weights[j] -= self.lr * (err * X[i][j] + self.l2 * self.weights[j])
                self.bias -= self.lr * err

    def predict_proba(self, X):
        return [
            sigmoid(sum(self.weights[j] * x[j] for j in range(len(x))) + self.bias)
            for x in X
        ]


def evaluate(y_true, probs, threshold=0.5):
    preds = [1 if p >= threshold else 0 for p in probs]
    tp = sum(1 for a, b in zip(y_true, preds) if a == 1 and b == 1)
    tn = sum(1 for a, b in zip(y_true, preds) if a == 0 and b == 0)
    fp = sum(1 for a, b in zip(y_true, preds) if a == 0 and b == 1)
    fn = sum(1 for a, b in zip(y_true, preds) if a == 1 and b == 0)
    acc  = (tp + tn) / len(y_true)
    prec = tp / (tp + fp) if tp + fp else 0
    rec  = tp / (tp + fn) if tp + fn else 0
    f1   = 2 * prec * rec / (prec + rec) if prec + rec else 0
    return {"accuracy": round(acc, 3), "precision": round(prec, 3),
            "recall": round(rec, 3), "f1": round(f1, 3)}


def feature_importance_from_weights(weights, names):
    total = sum(abs(w) for w in weights) or 1
    return sorted(
        [{"feature": n, "importance": round(abs(w) / total, 4)}
         for n, w in zip(names, weights)],
        key=lambda x: x["importance"], reverse=True,
    )


def main():
    random.seed(42)
    rows = load_data()
    X = [extract_features(r) for r in rows]
    y = [int(r["sla_breached"]) for r in rows]

    n = len(X)
    idx = list(range(n))
    random.shuffle(idx)
    split = int(0.8 * n)

    X_train = [X[i] for i in idx[:split]]
    y_train = [y[i] for i in idx[:split]]
    X_test  = [X[i] for i in idx[split:]]
    y_test  = [y[i] for i in idx[split:]]

    X_train_n, means, stds = normalize(X_train)
    X_test_n = apply_norm(X_test, means, stds)

    print("  Training Logistic Regression...")
    lr = LogisticRegression(lr=0.05, epochs=150, l2=0.01)
    lr.fit(X_train_n, y_train)

    probs = lr.predict_proba(X_test_n)
    metrics = evaluate(y_test, probs)
    print(f"  Metrics: {metrics}")

    fi = feature_importance_from_weights(lr.weights, FEATURE_NAMES)

    out = {
        "model": "Logistic Regression",
        "target": "sla_breached",
        "train_size": split,
        "test_size": n - split,
        "metrics": metrics,
        "feature_importance": fi,
        "normalization": {"means": means, "stds": stds},
        "weights": lr.weights,
        "bias": lr.bias,
    }

    path = os.path.join(JSON_DIR, "sla_model.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)

    print(f"✅ SLA breach model saved → {path}")


if __name__ == "__main__":
    main()
