import pandas as pd
import pytest

from src.features import normalize, text_stats
from src.preprocess import split
from src.validate import validate

VALIDATE = {"min_rows": 100, "spam_ratio": [0.35, 0.65], "min_label_agreement": 0.85}


def test_url_spacing_is_still_a_url():
    assert "urltoken" in normalize("visit murdev (dot) com now")


def test_normalize_keeps_plain_numbers():
    assert normalize("100 views") == "100 views"


def test_text_stats():
    assert text_stats(["AB c!"]).tolist() == [[4, 25, 50]]
    assert text_stats([""]).tolist() == [[0, 0, 0]]


def test_valid_data_is_accepted(raw):
    assert validate({"a.csv": raw}, VALIDATE)[0] == []


def test_balanced_label_poisoning_is_rejected(raw):
    flipped = pd.concat([raw[raw["CLASS"] == c].sample(frac=0.2, random_state=0) for c in (0, 1)])
    raw.loc[flipped.index, "CLASS"] = 1 - raw.loc[flipped.index, "CLASS"]
    assert raw["CLASS"].mean() == 0.5  # invisible pour un simple contrôle de proportion
    assert "empoisonnement" in validate({"a.csv": raw}, VALIDATE)[0][0]


@pytest.mark.parametrize(
    "change",
    [
        lambda d: d.drop(columns="CONTENT"),
        lambda d: d.assign(CLASS=2),
        lambda d: d.assign(CLASS=1),
        lambda d: d.assign(CONTENT=" "),
        lambda d: d.head(10),
    ],
)
def test_bad_data_is_rejected(raw, change):
    assert validate({"a.csv": change(raw)}, VALIDATE)[0]


def test_no_data_is_rejected():
    assert validate({}, VALIDATE)[0]


def test_split_has_no_overlap_and_no_personal_data(raw):
    duplicated = pd.concat([raw, raw.assign(CONTENT=raw["CONTENT"].str.upper())])
    parts = split({"a.csv": duplicated, "prod.csv": raw.tail(50)}, "prod.csv", 0.2, 42)
    texts = [normalize(t) for part in parts.values() for t in part["text"]]
    assert len(texts) == len(set(texts))
    assert all(list(part.columns) == ["text", "label"] for part in parts.values())


def test_contradictory_labels_are_removed(raw):
    parts = split({"a.csv": pd.concat([raw, raw.head(1).assign(CLASS=1)])}, "none", 0.2, 42)
    assert raw["CONTENT"][0] not in pd.concat(parts.values())["text"].tolist()


def test_moroccan_domain_is_a_url():
    assert "urltoken" in normalize("visitez monsite.ma")
