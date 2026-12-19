import hashlib

import mlflow
import pytest

from src import registry


def champion(tmp_path, content, sha):
    """Enregistre un faux modèle comme champion dans un registre local."""
    mlflow.set_tracking_uri(f"sqlite:///{tmp_path / 'mlflow.db'}")
    client = mlflow.MlflowClient()
    client.create_experiment(registry.NAME, (tmp_path / "artifacts").as_uri())
    mlflow.set_experiment(registry.NAME)
    model = tmp_path / "model.joblib"
    model.write_bytes(content)
    with mlflow.start_run() as run:
        mlflow.log_artifact(str(model), "model")
    client.create_registered_model(registry.NAME)
    version = client.create_model_version(
        registry.NAME, f"{run.info.artifact_uri}/model", run.info.run_id, tags={"sha256": sha}
    ).version
    client.set_registered_model_alias(registry.NAME, "champion", version)


def test_download_champion(tmp_path):
    champion(tmp_path, b"modele", hashlib.sha256(b"modele").hexdigest())
    dest = tmp_path / "out" / "model.joblib"
    assert registry.download_champion(dest) == 1
    assert dest.read_bytes() == b"modele"


def test_download_refuses_modified_model(tmp_path):
    champion(tmp_path, b"modele", "0" * 64)
    with pytest.raises(RuntimeError, match="SHA-256"):
        registry.download_champion(tmp_path / "out.joblib")
