"""Daily two-sample KS checks. Only aggregate statistics are logged."""

import csv
import json
import os
import string
from pathlib import Path

from scipy.stats import ks_2samp

from api.main import load_model


def features(texts, model):
    if not texts:
        raise ValueError("Empty sample")
    return {
        "length": [len(t) for t in texts],
        "punctuation": [sum(c in string.punctuation for c in t) for t in texts],
        "uppercase": [sum(c.isupper() for c in t) for t in texts],
        "score": model.predict_proba(texts)[:, 1],
    }


def compare(reference, current, model):
    baseline = features(reference, model)
    sample = features(current, model)
    # Bonferroni correction for the four simultaneous tests.
    threshold = 0.05 / len(baseline)
    metrics = {}
    for name, values in baseline.items():
        result = ks_2samp(values, sample[name], method="asymp")
        metrics[name] = {
            "distance": float(result.statistic),
            "p_value": float(result.pvalue),
            "drift": bool(result.pvalue < threshold),
        }
    return {
        "reference_size": len(reference),
        "current_size": len(current),
        "threshold": threshold,
        "metrics": metrics,
        "drift": any(item["drift"] for item in metrics.values()),
    }


def read_texts(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return [row["text"] for row in csv.DictReader(stream)]


if __name__ == "__main__":
    data = Path(os.getenv("DATA_DIR", "data/processed"))
    model = load_model("models/model.joblib", os.environ["MODEL_SHA256"])
    report = compare(read_texts(data / "train.csv"), read_texts(data / "production.csv"), model)
    print(json.dumps(report, allow_nan=False))
