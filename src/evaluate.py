"""Mesure qualité, robustesse aux attaques, latence, et score sur la vidéo jamais vue."""

import json
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score

from src.attacks import ATTACKS


def evaluate(model, test, production):
    pred = model.predict(test["text"])
    spam = test.loc[test["label"] == 1, "text"]
    robust = {name: float(model.predict(spam.map(f)).mean()) for name, f in ATTACKS.items()}
    durations = []
    for text in test["text"].head(100):
        start = time.perf_counter()
        model.predict([text])
        durations.append(1000 * (time.perf_counter() - start))
    return {
        "f1": f1_score(test["label"], pred),
        "precision": precision_score(test["label"], pred),
        "recall": recall_score(test["label"], pred),
        "accuracy": accuracy_score(test["label"], pred),
        "production_f1": f1_score(production["label"], model.predict(production["text"])),
        "latency_p95_ms": float(np.percentile(durations, 95)),
        "robust_recall_min": min(robust.values()),
        **{f"robust_recall_{k}": v for k, v in robust.items()},
    }


if __name__ == "__main__":
    metrics = evaluate(
        joblib.load("models/model.joblib"),
        pd.read_csv("data/processed/test.csv"),
        pd.read_csv("data/processed/production.csv"),
    )
    text = json.dumps({k: round(v, 4) for k, v in metrics.items()}, indent=2)
    Path("metrics/metrics.json").write_text(text, encoding="utf8", newline="\n")
    print(text)
