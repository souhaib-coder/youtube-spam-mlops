"""Quality gate : sort en erreur si le modèle candidat ne peut pas être promu."""

import json
import sys
from pathlib import Path

import yaml


def check(metrics, limits, champion_f1=None):
    errors = []
    if metrics["f1"] < limits["min_f1"]:
        errors.append(f"F1 {metrics['f1']:.3f} < {limits['min_f1']}")
    if metrics["robust_recall_min"] < limits["min_robust_recall"]:
        errors.append(
            f"rappel sous attaque {metrics['robust_recall_min']:.3f} < {limits['min_robust_recall']}"
        )
    if metrics["latency_p95_ms"] > limits["max_latency_ms"]:
        errors.append(f"latence {metrics['latency_p95_ms']:.0f} ms > {limits['max_latency_ms']} ms")
    if champion_f1 is not None and metrics["f1"] < champion_f1 - limits["max_f1_drop"]:
        errors.append(f"F1 {metrics['f1']:.3f} inférieur au champion ({champion_f1:.3f})")
    return errors


if __name__ == "__main__":
    from src.registry import champion_f1

    metrics = json.loads(Path("metrics/metrics.json").read_text(encoding="utf8"))
    limits = yaml.safe_load(Path("params.yaml").read_text(encoding="utf8"))["gate"]
    errors = check(metrics, limits, champion_f1())
    if errors:
        sys.exit("Modèle refusé :\n- " + "\n- ".join(errors))
    print("Modèle accepté")
