import hashlib

import joblib
import pytest
from fastapi.testclient import TestClient

from api.main import app
from src.train import build_model

KEY = {"X-API-Key": "cle-de-test"}


@pytest.fixture
def model_file(raw, tmp_path):
    """Petit modèle entraîné sur les données synthétiques : la CI n'a pas le vrai."""
    params = {"normalize": True, "max_features": 100, "n_estimators": 10, "seed": 42}
    path = tmp_path / "model.joblib"
    joblib.dump(build_model(params).fit(raw["CONTENT"], raw["CLASS"]), path)
    return path


def configure(monkeypatch, path, sha256):
    monkeypatch.setenv("API_KEY", "cle-de-test")
    monkeypatch.setenv("MODEL_PATH", str(path))
    monkeypatch.setenv("MODEL_SHA256", sha256)


@pytest.fixture
def client(monkeypatch, model_file):
    configure(monkeypatch, model_file, hashlib.sha256(model_file.read_bytes()).hexdigest())
    with TestClient(app) as test_client:
        yield test_client


def test_health_and_ready(client):
    for route in ("/health", "/ready", "/startup", "/metrics"):
        assert client.get(route).status_code == 200


def test_predict(client):
    response = client.post("/predict", json={"text": "subscribe channel free money"}, headers=KEY)
    assert response.status_code == 200
    assert response.json()["label"] == "spam"
    assert 0 <= response.json()["score"] <= 1


def test_key_is_required(client):
    assert client.post("/predict", json={"text": "love"}).status_code == 401
    wrong = {"X-API-Key": "faux"}
    assert client.post("/predict", json={"text": "love"}, headers=wrong).status_code == 401


@pytest.mark.parametrize("text", ["", "   ", "a" * 10_001])
def test_bad_length(client, text):
    assert client.post("/predict", json={"text": text}, headers=KEY).status_code == 422


def test_comment_is_not_logged(client, caplog):
    caplog.set_level("INFO")
    client.post("/predict", json={"text": "motsecret123"}, headers=KEY)
    assert "motsecret123" not in caplog.text


def test_modified_model_is_refused(monkeypatch, model_file):
    configure(monkeypatch, model_file, hashlib.sha256(model_file.read_bytes()).hexdigest())
    model_file.write_bytes(model_file.read_bytes() + b"x")
    with pytest.raises(RuntimeError, match="Empreinte"), TestClient(app):
        pass
