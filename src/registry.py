"""Registre MLflow.

python -m src.registry register      enregistre le run et le modèle (alias candidate)
python -m src.registry champion 3    active la version 3 (promotion ou rollback)
python -m src.registry download      copie le modèle champion dans models/model.joblib

Le serveur est choisi par MLFLOW_TRACKING_URI, sinon une base SQLite locale.
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import mlflow
import yaml
from mlflow.exceptions import MlflowException

NAME = "youtube-spam"
MODEL = Path("models/model.joblib")
mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI") or "sqlite:///mlflow.db")


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def champion_f1():
    """F1 du modèle en production, ou None s'il n'y en a pas encore."""
    client = mlflow.MlflowClient()
    try:
        version = client.get_model_version_by_alias(NAME, "champion")
    except MlflowException as error:
        # Toute autre erreur (réseau, droits) doit bloquer le gate, pas être ignorée.
        if error.error_code in ("RESOURCE_DOES_NOT_EXIST", "INVALID_PARAMETER_VALUE"):
            return None
        raise
    return client.get_run(version.run_id).data.metrics["f1"]


def register():
    client = mlflow.MlflowClient()
    params = yaml.safe_load(Path("params.yaml").read_text(encoding="utf8"))
    metrics = json.loads(Path("metrics/metrics.json").read_text(encoding="utf8"))
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=False
    ).stdout.strip()
    tags = {"git_commit": commit, "dvc_lock": sha256("dvc.lock"), "sha256": sha256(MODEL)}
    if client.get_experiment_by_name(NAME) is None:
        # Sans MLFLOW_ARTIFACT_ROOT (s3://...), le modèle resterait sur le disque local.
        client.create_experiment(NAME, os.getenv("MLFLOW_ARTIFACT_ROOT") or None)
    mlflow.set_experiment(NAME)
    with mlflow.start_run(tags=tags) as run:
        mlflow.log_params({**params["data"], **params["train"]})
        mlflow.log_metrics(metrics)
        mlflow.log_artifact(MODEL, "model")
    try:
        client.create_registered_model(NAME)
    except MlflowException as error:
        if error.error_code != "RESOURCE_ALREADY_EXISTS":
            raise
    version = client.create_model_version(
        NAME, f"{run.info.artifact_uri}/model", run.info.run_id, tags=tags
    ).version
    client.set_registered_model_alias(NAME, "candidate", version)
    print(f"{NAME} version {version} : candidate")


def download_champion(dest=MODEL):
    """Copie le modèle champion dans dest, après contrôle de son SHA-256."""
    version = mlflow.MlflowClient().get_model_version_by_alias(NAME, "champion")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(mlflow.artifacts.download_artifacts(version.source, dst_path=tmp))
        model = path / MODEL.name if path.is_dir() else path
        # Le hash posé à l'enregistrement : un artefact modifié depuis est refusé.
        if sha256(model) != version.tags["sha256"]:
            raise RuntimeError(f"{NAME} version {version.version} : SHA-256 différent du registre")
        Path(dest).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(model, dest)
    print(f"{NAME} version {version.version} (champion) -> {dest}")
    return version.version


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["register"]:
            register()
        case ["download"]:
            download_champion()
        case ["champion", version]:
            mlflow.MlflowClient().set_registered_model_alias(NAME, "champion", version)
            print(f"{NAME} version {version} : champion")
        case _:
            sys.exit(__doc__)
