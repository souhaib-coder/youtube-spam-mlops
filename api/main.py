"""API de détection de spam YouTube."""

import hashlib
import hmac
import io
import logging
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

import joblib
from fastapi import Depends, FastAPI, Header, HTTPException, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel, StringConstraints

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO").upper())
logger = logging.getLogger("spam-api")

PREDICTIONS = Counter("spam_predictions_total", "Nombre de prédictions", ["label"])
LATENCY = Histogram("spam_prediction_seconds", "Durée d'une prédiction")


def load_model(path, expected_sha256):
    """Vérifie l'empreinte AVANT joblib.load : un fichier piégé peut exécuter du code."""
    data = Path(path).read_bytes()
    if hashlib.sha256(data).hexdigest() != expected_sha256.strip().lower():
        raise RuntimeError("Empreinte du modèle incorrecte : démarrage refusé")
    # On charge les octets déjà vérifiés, sans relire le fichier.
    return joblib.load(io.BytesIO(data))


@asynccontextmanager
async def lifespan(app):
    if not os.getenv("API_KEY"):
        raise RuntimeError("Variable API_KEY absente")
    app.state.model = load_model(
        os.getenv("MODEL_PATH", "models/model.joblib"), os.getenv("MODEL_SHA256", "")
    )
    yield


app = FastAPI(title="Spam API", lifespan=lifespan)


class Comment(BaseModel):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10_000)]


def check_key(x_api_key: Annotated[str, Header()] = ""):
    if not hmac.compare_digest(x_api_key.encode(), os.environ["API_KEY"].encode()):
        raise HTTPException(status_code=401, detail="Clé d'API invalide")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
@app.get("/startup")
def ready():
    if getattr(app.state, "model", None) is None:
        raise HTTPException(status_code=503, detail="Modèle non chargé")
    return {"status": "ready"}


@app.post("/predict", dependencies=[Depends(check_key)])
def predict(comment: Comment):
    start = time.perf_counter()
    score = float(app.state.model.predict_proba([comment.text])[0][1])
    label = "spam" if score > 0.5 else "ham"
    duration = time.perf_counter() - start
    PREDICTIONS.labels(label).inc()
    LATENCY.observe(duration)
    # Jamais le texte du commentaire dans les logs.
    logger.info("longueur=%d label=%s duree_ms=%.1f", len(comment.text), label, 1000 * duration)
    return {"label": label, "score": round(score, 4)}


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
