"""Entraîne un unique Pipeline scikit-learn, du texte brut à la prédiction."""

from pathlib import Path

import joblib
import pandas as pd
import yaml
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion, Pipeline

from src.features import TextStats, normalize


def build_model(params):
    return Pipeline(
        [
            (
                "features",
                FeatureUnion(
                    [
                        (
                            "tfidf",
                            TfidfVectorizer(
                                max_features=params["max_features"],
                                preprocessor=normalize if params["normalize"] else None,
                            ),
                        ),
                        ("stats", TextStats()),
                    ]
                ),
            ),
            # n_jobs=1 : paralléliser une prédiction unitaire coûte plus qu'il ne rapporte.
            (
                "forest",
                RandomForestClassifier(
                    n_estimators=params["n_estimators"], random_state=params["seed"], n_jobs=1
                ),
            ),
        ]
    )


if __name__ == "__main__":
    params = yaml.safe_load(Path("params.yaml").read_text(encoding="utf8"))["train"]
    train = pd.read_csv("data/processed/train.csv")
    model = build_model(params).fit(train["text"], train["label"])
    Path("models").mkdir(exist_ok=True)
    joblib.dump(model, "models/model.joblib")
