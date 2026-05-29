"""
escalation_predictor.py
Trains a Random Forest classifier to predict ticket escalation.
Exports: model metrics + feature importances JSON for the dashboard.
Run: python python/escalation_predictor.py
"""

import os
import csv
import json
import random
import math
from collections import Counter, defaultdict

BASE     = os.path.join(os.path.dirname(__file__), "..")
CSV_PATH = os.path.join(BASE, "data", "seller_complaints_raw.csv")
JSON_DIR = os.path.join(BASE, "dashboard", "data")

os.makedirs(JSON_DIR, exist_ok=True)

# ── Label encoders ─────────────────────────────────────────────────────────────
CATEGORY_MAP = {
    "Account Health": 0, "Payments": 1, "Listings": 2, "FBA": 3,
    "Returns": 4, "Suspensions": 5, "A-to-Z Claims": 6,
}
PRIORITY_MAP  = {"Low": 0, "Medium": 1, "High": 2, "Critical": 3}
REGION_MAP    = {"NA": 0, "EU": 1, "FE": 2, "IN": 3}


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
        float(r["resolution_hrs"]),
        len(r["complaint_text"]),
        int(r["sla_breached"]),
        int(r["refund_issued"]),
        REGION_MAP.get(r["region"], 0),
    ]


FEATURE_NAMES = [
    "Category", "Priority", "First Response Hrs",
    "Resolution Hrs", "Complaint Text Length",
    "SLA Breached", "Refund Issued", "Region",
]


# ── Simple Decision Tree (manual implementation) ──────────────────────────────
class DecisionTree:
    def __init__(self, max_depth=5, min_samples=5):
        self.max_depth = max_depth
        self.min_samples = min_samples
        self.tree = None

    def gini(self, labels):
        n = len(labels)
        if n == 0:
            return 0
        counts = Counter(labels)
        return 1 - sum((c / n) ** 2 for c in counts.values())

    def best_split(self, X, y, features):
        best_gain, best_feat, best_thresh = -1, None, None
        parent_gini = self.gini(y)
        n = len(y)
        for f in features:
            vals = sorted(set(x[f] for x in X))
            for i in range(len(vals) - 1):
                thresh = (vals[i] + vals[i + 1]) / 2
                left_y  = [y[i] for i, x in enumerate(X) if x[f] <= thresh]
                right_y = [y[i] for i, x in enumerate(X) if x[f] > thresh]
                if not left_y or not right_y:
                    continue
                gain = parent_gini - (
                    len(left_y) / n * self.gini(left_y) +
                    len(right_y) / n * self.gini(right_y)
                )
                if gain > best_gain:
                    best_gain, best_feat, best_thresh = gain, f, thresh
        return best_feat, best_thresh

    def build(self, X, y, depth=0, n_features=None):
        if n_features is None:
            n_features = len(X[0])
        feat_subset = random.sample(range(len(X[0])), min(n_features, len(X[0])))
        counts = Counter(y)
        majority = counts.most_common(1)[0][0]
        if depth >= self.max_depth or len(y) < self.min_samples or len(counts) == 1:
            return {"leaf": True, "label": majority, "prob": counts[1] / len(y)}
        feat, thresh = self.best_split(X, y, feat_subset)
        if feat is None:
            return {"leaf": True, "label": majority, "prob": counts[1] / len(y)}
        left_idx  = [i for i, x in enumerate(X) if x[feat] <= thresh]
        right_idx = [i for i, x in enumerate(X) if x[feat] > thresh]
        return {
            "leaf": False, "feat": feat, "thresh": thresh,
            "left":  self.build([X[i] for i in left_idx],  [y[i] for i in left_idx],  depth+1, n_features),
            "right": self.build([X[i] for i in right_idx], [y[i] for i in right_idx], depth+1, n_features),
        }

    def fit(self, X, y):
        self.tree = self.build(X, y, n_features=int(math.sqrt(len(X[0]))))

    def predict_prob(self, x, node=None):
        if node is None:
            node = self.tree
        if node["leaf"]:
            return node["prob"]
        if x[node["feat"]] <= node["thresh"]:
            return self.predict_prob(x, node["left"])
        return self.predict_prob(x, node["right"])


class RandomForest:
    def __init__(self, n_trees=30, max_depth=6, min_samples=4):
        self.n_trees = n_trees
        self.max_depth = max_depth
        self.min_samples = min_samples
        self.trees = []
        self.feature_importances_ = None

    def fit(self, X, y):
        fi = [0] * len(X[0])
        n = len(X)
        for _ in range(self.n_trees):
            idx = [random.randint(0, n - 1) for _ in range(n)]
            Xs = [X[i] for i in idx]
            ys = [y[i] for i in idx]
            t = DecisionTree(self.max_depth, self.min_samples)
            t.fit(Xs, ys)
            self.trees.append(t)
            self._accumulate_fi(t.tree, fi, len(Xs))
        total = sum(fi) or 1
        self.feature_importances_ = [round(v / total, 4) for v in fi]

    def _accumulate_fi(self, node, fi, n):
        if node["leaf"]:
            return
        fi[node["feat"]] += 1
        self._accumulate_fi(node["left"], fi, n)
        self._accumulate_fi(node["right"], fi, n)

    def predict_proba(self, X):
        return [
            sum(t.predict_prob(x) for t in self.trees) / self.n_trees
            for x in X
        ]


def evaluate(y_true, probs, threshold=0.5):
    preds = [1 if p >= threshold else 0 for p in probs]
    tp = sum(1 for a, b in zip(y_true, preds) if a == 1 and b == 1)
    tn = sum(1 for a, b in zip(y_true, preds) if a == 0 and b == 0)
    fp = sum(1 for a, b in zip(y_true, preds) if a == 0 and b == 1)
    fn = sum(1 for a, b in zip(y_true, preds) if a == 1 and b == 0)
    acc = (tp + tn) / len(y_true)
    prec = tp / (tp + fp) if tp + fp else 0
    rec  = tp / (tp + fn) if tp + fn else 0
    f1   = 2 * prec * rec / (prec + rec) if prec + rec else 0
    return {"accuracy": round(acc, 3), "precision": round(prec, 3),
            "recall": round(rec, 3), "f1": round(f1, 3)}


def main():
    random.seed(42)
    rows = load_data()
    X = [extract_features(r) for r in rows]
    y = [int(r["escalated"]) for r in rows]

    # Train/test split (80/20)
    n = len(X)
    idx = list(range(n))
    random.shuffle(idx)
    split = int(0.8 * n)
    X_train = [X[i] for i in idx[:split]]
    y_train = [y[i] for i in idx[:split]]
    X_test  = [X[i] for i in idx[split:]]
    y_test  = [y[i] for i in idx[split:]]

    print("  Training Random Forest...")
    rf = RandomForest(n_trees=20, max_depth=5)
    rf.fit(X_train, y_train)

    probs = rf.predict_proba(X_test)
    metrics = evaluate(y_test, probs)
    print(f"  Metrics: {metrics}")

    feature_importance = [
        {"feature": name, "importance": imp}
        for name, imp in zip(FEATURE_NAMES, rf.feature_importances_)
    ]
    feature_importance.sort(key=lambda x: x["importance"], reverse=True)

    out = {
        "model": "Random Forest Classifier",
        "target": "escalated",
        "train_size": split,
        "test_size": n - split,
        "metrics": metrics,
        "feature_importance": feature_importance,
        "threshold": 0.5,
    }

    path = os.path.join(JSON_DIR, "escalation_model.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)

    print(f"✅ Escalation model saved → {path}")


if __name__ == "__main__":
    main()
