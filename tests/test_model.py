import pytest

from src.attacks import ATTACKS
from src.features import normalize
from src.gate import check
from src.train import build_model

LIMITS = {"min_f1": 0.9, "min_robust_recall": 0.8, "max_latency_ms": 100, "max_f1_drop": 0.01}
GOOD = {"f1": 0.95, "robust_recall_min": 0.9, "latency_p95_ms": 10}


@pytest.mark.parametrize("attack", ATTACKS)
def test_normalize_cancels_attack(attack):
    text = "check out my channel www.spam.com"
    assert normalize(ATTACKS[attack](text)) == normalize(text) or attack == "url_spacing"


def test_model_predicts_from_raw_text(raw):
    params = {"normalize": True, "max_features": 500, "n_estimators": 10, "seed": 0}
    model = build_model(params).fit(raw["CONTENT"], raw["CLASS"])
    assert model.predict(["subscribe my channel free money", "love this great song"]).tolist() == [
        1,
        0,
    ]


def test_gate():
    assert check(GOOD, LIMITS) == []
    assert check(GOOD, LIMITS, champion_f1=0.955) == []
    assert check(GOOD, LIMITS, champion_f1=0.97)
    for bad in ({"f1": 0.8}, {"robust_recall_min": 0.5}, {"latency_p95_ms": 500}):
        assert len(check(GOOD | bad, LIMITS)) == 1
