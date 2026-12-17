"""Retire données personnelles et doublons, puis crée train, test et production."""

from pathlib import Path

import pandas as pd
import yaml
from sklearn.model_selection import train_test_split

from src.features import normalize


def clean(df):
    """Garde texte et label ; un texte en double ne doit pas être à la fois en train et en test."""
    df = df[["CONTENT", "CLASS"]].rename(columns={"CONTENT": "text", "CLASS": "label"})
    key = df["text"].map(lambda t: " ".join(normalize(t).split()))
    contradictory = df["label"].groupby(key).transform("nunique") > 1
    return df[~contradictory & ~key.duplicated()]


def split(frames, production_file, test_size, seed):
    df = clean(pd.concat(frames, names=["file"]))
    is_prod = df.index.get_level_values("file") == production_file
    train, test = train_test_split(
        df[~is_prod], test_size=test_size, random_state=seed, stratify=df[~is_prod]["label"]
    )
    return {"train": train, "test": test, "production": df[is_prod]}


if __name__ == "__main__":
    params = yaml.safe_load(Path("params.yaml").read_text(encoding="utf8"))["data"]
    frames = {p.name: pd.read_csv(p) for p in sorted(Path("data/raw").glob("*.csv"))}
    out = Path("data/processed")
    out.mkdir(parents=True, exist_ok=True)
    for name, part in split(frames, **params).items():
        part.to_csv(out / f"{name}.csv", index=False, lineterminator="\n")
        print(name, len(part))
