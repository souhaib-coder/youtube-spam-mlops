# YouTube Spam : projet MLOps et SecMLOps

Plan complet : [PLAN_PROJET.md](PLAN_PROJET.md) · [Design](docs/design.md) · [Menaces](docs/threat-model.md)

## Installation (Python 3.12)

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
.\env.ps1   # charge les clés de .env (modèle : .env.example)
dvc pull
```

Sans accès au stockage partagé, `dvc pull` ne marche pas : copier les 5 CSV de l'[archive UCI](https://archive.ics.uci.edu/dataset/380/youtube+spam+collection) dans `data/raw/`.

## Utilisation

```powershell
dvc repro                           # valide, prépare, entraîne, évalue
pytest                              # tests
python -m src.gate                  # le modèle peut-il être promu ?
python -m src.registry register     # l'enregistre comme candidate dans MLflow
python -m src.registry champion 1   # promotion, ou rollback vers la version 1
mlflow ui --backend-store-uri sqlite:///mlflow.db
```

Pour une expérience : modifier `params.yaml`, puis `dvc repro` et `dvc metrics diff`.

## Règles d'équipe
- Branches `feature/*`, `data/*`, `model/*`, `exp/*` depuis `develop` ; jamais de push direct sur `main` ou `develop`.
- Commits `type(scope): description`, par exemple `feat(api): ajoute endpoint predict`.
- Relecture par un autre membre avant chaque fusion.
