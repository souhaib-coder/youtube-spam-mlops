"""Contrôle des données brutes. Sort en erreur si le schéma ou les labels sont suspects."""

import json
import sys
from pathlib import Path

import pandas as pd
import yaml
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score
from sklearn.pipeline import make_pipeline

COLUMNS = {"COMMENT_ID", "AUTHOR", "DATE", "CONTENT", "CLASS"}


def check_file(df, params):
    """Renvoie (erreurs, statistiques) pour un fichier de commentaires."""
    missing = COLUMNS - set(df.columns)
    if missing:
        return [f"colonnes manquantes : {sorted(missing)}"], {}
    if not df["CLASS"].isin([0, 1]).all():
        return ["CLASS contient autre chose que 0 ou 1"], {}
    errors = []
    if len(df) < params["min_rows"]:
        errors.append(f"{len(df)} lignes, minimum {params['min_rows']}")
    if df["CONTENT"].isna().any() or (df["CONTENT"].astype(str).str.strip() == "").any():
        errors.append("commentaires vides")
    ratio = float(df["CLASS"].mean())
    low, high = params["spam_ratio"]
    if not low <= ratio <= high:
        errors.append(f"proportion de spam {ratio:.2f} hors de [{low}, {high}]")
    return errors, {"rows": len(df), "spam_ratio": round(ratio, 4)}


def label_agreement(df):
    """Accord entre les labels et un modèle simple en validation croisée.

    Inverser autant de spams que de hams ne change pas la proportion de spam :
    seul cet accord, qui chute, révèle l'empoisonnement.
    """
    df = df.drop_duplicates("CONTENT")
    model = make_pipeline(TfidfVectorizer(), LogisticRegression())
    return float(cross_val_score(model, df["CONTENT"], df["CLASS"], cv=5).mean())


def validate(frames, params):
    errors, report = [], {}
    for name, df in frames.items():
        file_errors, report[name] = check_file(df, params)
        errors += [f"{name} : {e}" for e in file_errors]
    if not frames:
        errors.append("aucun fichier de données")
    if not errors:
        agreement = label_agreement(pd.concat(frames.values(), ignore_index=True))
        report["label_agreement"] = round(agreement, 4)
        if agreement < params["min_label_agreement"]:
            errors.append(f"labels incohérents ({agreement:.2f}) : empoisonnement possible")
    return errors, report


if __name__ == "__main__":
    params = yaml.safe_load(Path("params.yaml").read_text(encoding="utf8"))["validate"]
    frames = {p.name: pd.read_csv(p) for p in sorted(Path("data/raw").glob("*.csv"))}
    errors, report = validate(frames, params)
    if errors:
        sys.exit("Données refusées :\n- " + "\n- ".join(errors))
    Path("metrics/validation.json").write_text(
        json.dumps(report, indent=2), encoding="utf8", newline="\n"
    )
    print(json.dumps(report, indent=2))
