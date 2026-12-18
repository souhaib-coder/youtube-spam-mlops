import numpy as np
import pytest

from src.drift import compare


class Model:
    def predict_proba(self, texts):
        return np.array([[0, 1] if "!" in t else [1, 0] for t in texts])


def test_drift():
    train = ["abc", "defg"] * 50
    assert not compare(train, train, Model())["drift"]
    result = compare(train, ["FREE NOW!!!"] * 100, Model())
    assert result["drift"]
    assert len(result["metrics"]) == 4
    assert all(item["drift"] for item in result["metrics"].values())
    assert "FREE" not in str(result)


def test_empty_sample():
    with pytest.raises(ValueError):
        compare(["a"], [], Model())
