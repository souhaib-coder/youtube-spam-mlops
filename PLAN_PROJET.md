# Plan du projet MLOps + SecMLOps : détection de spam YouTube

Équipe de 5. Base : notebook `Souhaib_Sellab_YouTubeSpam.ipynb`. Cours : MLOps intermediate (6 chapitres).

## 1. Projet de base

Le service reçoit un commentaire YouTube et répond `spam` ou `ham` avec un score.

| Candidat | Verdict | Raison |
|---|---|---|
| **YouTube Spam** (TF-IDF + Random Forest) | **Retenu** | Données publiques (UCI 380, 1 956 lignes), entraînement léger donc possible en CI, accuracy actuelle de 0,9158. Le spammeur est un attaquant naturel pour la partie SecMLOps. |
| Demand forecasting (stage) | Écarté | Son README indique que le classeur Excel est confidentiel : impossible à partager entre 5 personnes et avec une CI. |
| Paraphrases PAWS-X, BERT, résumé | Écarté | Modèles plus lourds : CI lente, images volumineuses. |
| Churn | Déconseillé | C'est l'exemple du cours : risque de rendre une copie du cours. |

### Défauts du notebook à corriger

Ils justifient le projet : à montrer dans la soutenance en « avant / après ».

1. **Fuite de données** : le TF-IDF est ajusté sur tout le dataset avant le split. Le score de 0,9158 est donc peut-être optimiste.
2. **Prétraitement séparé du modèle** : risque d'écart entre entraînement et production. Solution : un seul `Pipeline` scikit-learn sauvegardé en un artefact.
3. **Données téléchargées à chaque exécution** : à figer dans `data/raw/` et à versionner avec DVC.
4. **Ressources NLTK téléchargées à l'exécution** : NLTK remplacé par le découpage intégré de scikit-learn.
5. **Accuracy seule** : ajouter F1, précision et rappel sur la classe spam.
6. **Doublons** (confirmés, 98 sur la seule vidéo LMFAO) : un même commentaire dans train et test fausse le score.

## 2. Architecture

```text
 Git (GitFlow) ──push/PR──> GitHub Actions : lint, tests, données, sécurité
 DVC remote ───données───>  dvc repro : validate → preprocess → train → evaluate
                                             │
                                  Quality gate (F1, latence, robustesse)
                                             │ OK
                            MLflow Registry : candidate → champion
                                             │
                     Image Docker ──scan──> GHCR (registre d'images)
                                             │
              Kubernetes : API (stable + canary), HPA, NetworkPolicy, RBAC
                                             │
              Prometheus/Grafana + CronJob de dérive ──alerte──> réentraînement
```

## 3. Du cours au projet

| Chapitre | Ce qu'on implémente | Preuve à montrer |
|---|---|---|
| **1. Introduction** | Document de design : problème, métrique ML (F1 spam), métrique métier (temps de modération gagné, commentaires légitimes bloqués), contraintes, risques, décision go/no-go. Checklist de déploiement du cours. | `docs/design.md`, checklist remplie |
| **2. Git et DVC** | GitFlow (`main`, `develop`, `feature/*`, `release/*`, `hotfix/*`), Conventional Commits, tags `v1.0.0-beta.1` → `rc.1` → `v1.0.0` et `model/spam-v1.0.0`. Données dans DVC, pipeline `dvc.yaml` + `params.yaml`. | Graphe Git, `dvc dag`, `dvc repro` qui ne relance que les étapes modifiées |
| **3. CI/CD** | GitHub Actions : jobs parallèles, cache, artefact `metrics.json`, secrets, quality gate, réentraînement planifié (CT). | Une PR **bloquée** par le gate et une PR acceptée |
| **4. Conteneurs** | `Dockerfile` de l'API FastAPI (`/predict`, `/health`, `/ready`, `/startup`, `/metrics`), `docker-compose.yml` (API, MLflow local, Prometheus, Grafana), images dans GHCR. | `docker compose up`, images taguées |
| **5. Kubernetes** | Voir le détail ci-dessous. | Pod supprimé puis recréé, montée en charge, canary |
| **6. Model Registry** | MLflow : paramètres, métriques, commit Git et hash DVC de chaque run. Alias `candidate` et `champion`. Rollback. | Comparaison de runs, promotion puis rollback |

### Pipeline CI/CD par branche

| Déclencheur | Jobs |
|---|---|
| `feature/*` | lint, tests unitaires, détection de secrets |
| `develop` | + validation des données, tests d'intégration, build de l'image |
| `release/*` | + `dvc repro`, quality gate, tests de robustesse, scans de sécurité complets |
| `hotfix/*` | tests ciblés et de non-régression, scans |
| tag `v*` | publication de l'image, déploiement après approbation manuelle |
| planifié ou manuel | réentraînement : le modèle devient `candidate`, jamais `champion` automatiquement |

**Quality gate.** Le cours donne F1 ≥ 0,70 comme exemple. La baseline sans fuite atteint 0,956 : le seuil est fixé à 0,90, avec un rappel sous attaque ≥ 0,85. Le candidat doit aussi ne pas être inférieur au `champion` au-delà d'une tolérance, et respecter une latence maximale.

### Objets Kubernetes

| Objet | Usage |
|---|---|
| Deployment, Service, Ingress | API d'inférence, versions stable et canary |
| Probes, requests/limits, HPA | Disponibilité et montée en charge |
| ConfigMap, Secret | Seuils et version du modèle ; clé d'API |
| Job, CronJob | Entraînement ponctuel ; contrôle quotidien de la dérive |
| StatefulSet + PVC | Prometheus et son stockage |
| DaemonSet | `node-exporter` (métriques des nœuds) |
| ServiceAccount, Role, RoleBinding | Moindre privilège |
| NetworkPolicy | Flux entrants et sortants limités |
| Pod anti-affinity (`preferred`) | Répartition des réplicas |

À présenter à l'oral sans les implémenter : VPA (entre en conflit avec un HPA basé sur le CPU), blue/green (le canary suffit), kubeadm multi-nœuds.

### Dérive des données

Le dataset vient de 5 vidéos. On entraîne sur 4 et on simule la production avec la 5ᵉ : une dérive réaliste, sans données inventées. Il faut prendre l'archive UCI, qui contient un fichier par vidéo, car la version chargée dans le notebook ne garde pas cette information.

On compare la longueur, le pourcentage de ponctuation et de majuscules, le taux de mots inconnus et les scores à une référence d'entraînement.

## 4. SecMLOps

Principe : ajouter un contrôle de sécurité à **chaque étape** du pipeline. Références à citer : OWASP Machine Learning Security Top 10 et MITRE ATLAS.

| Étape | Menace | Contrôle | Démonstration |
|---|---|---|---|
| Code | Secret publié dans Git | Gitleaks en pre-commit et en CI | Faux secret bloqué |
| Code | Code ou dépendance vulnérable | Bandit, pip-audit, versions figées | Rapport CI |
| Données | **Empoisonnement** (labels inversés) | Schéma strict, hash DVC, accord des labels en validation croisée (la répartition des classes ne suffit pas : des inversions équilibrées ne la changent pas), PR obligatoire | Inverser 20 % des labels : le pipeline se bloque |
| Modèle | Modèle remplacé ou piégé (`pickle` peut exécuter du code) | SHA-256 vérifié **avant** le chargement | Fichier modifié : l'API refuse de démarrer |
| Modèle | **Évasion** (`ch3ck my ch@nnel`, caractères invisibles, homoglyphes) | Normalisation Unicode, jeu de tests adverses, seuil de robustesse dans le gate | Score avant / après défense |
| Image | Failles, exécution en root | Trivy, SBOM, image légère, utilisateur non-root | Build bloqué sur une faille HIGH ou CRITICAL corrigeable |
| API | Abus, déni de service, extraction du modèle | Clé d'API, taille maximale, limite de débit sur l'Ingress, réponse minimale | Réponses 401, 422 et 429 |
| Kubernetes | Mouvement latéral | RBAC, NetworkPolicy, système de fichiers en lecture seule, capacités supprimées | Pod non autorisé bloqué |
| Exploitation | Fuite de données personnelles | Aucun commentaire brut ni auteur dans les logs ; colonne `AUTHOR` supprimée | Extrait de logs |

**Empreinte du modèle.** Le workflow de déploiement lit l'alias `champion`, puis écrit la version **et** le SHA-256 dans la ConfigMap. L'empreinte est ainsi séparée du fichier qu'elle protège. Rollback : remettre l'alias sur l'ancienne version et relancer le déploiement.

Livrable : `docs/threat-model.md` (une page : actifs, attaquants, menaces, contrôles, risques restants).

## 5. Répartition

| Membre | Rôle (cours) | Responsabilités | Sécurité associée |
|---|---|---|---|
| **M1** | Data engineer | DVC, validation, preprocessing, données de dérive | Empoisonnement, données personnelles |
| **M2** | Data scientist | Pipeline scikit-learn, MLflow, évaluation, gate | Évasion, robustesse |
| **M3** | ML engineer (service) | FastAPI, Docker, Compose | API, image, empreinte du modèle |
| **M4** | ML engineer (CI/CD) | GitHub Actions, GitFlow, releases, CT | Gitleaks, Bandit, pip-audit, Trivy, SBOM |
| **M5** | ML engineer (plateforme) | Kubernetes, Prometheus/Grafana, dérive | RBAC, NetworkPolicy, Secrets |

M2 coordonne le modèle de menaces. Chaque PR est relue par un autre membre : tout le monde doit pouvoir expliquer l'ensemble à l'oral.

## 6. Ordre de réalisation

Chaque lot se termine par quelque chose qui fonctionne.

1. **Cadrage** (tous) : design, dépôt, branches protégées, contrat de l'API.
2. **Pipeline reproductible** (M1, M2) : `dvc repro` fonctionne sur un autre PC ; baseline sans fuite mesurée.
3. **Registry et service** (M2, M3) : modèle dans MLflow, API dans Docker Compose.
4. **CI/CD** (M4) : gate et scans actifs, image publiée. Le lint et les tests démarrent dès le lot 1.
5. **Kubernetes** (M5) : déploiement, probes, HPA, RBAC, réseau.
6. **Surveillance et attaques** (tous) : dérive, canary, rollback, démonstrations SecMLOps.
7. **Soutenance** : rapport, répétition, vidéo de secours.

M3 et M5 peuvent commencer tôt avec un modèle factice, sans attendre M2.

**Si le temps manque**, sacrifier dans cet ordre : canary, DaemonSet, dashboards Grafana. Ne jamais sacrifier DVC, le gate, MLflow, Docker, le déploiement Kubernetes ni les démonstrations d'empoisonnement et d'évasion.

## 7. Structure du dépôt

```text
youtube-spam-mlops/
├── .github/workflows/     ci.yml, release.yml, retrain.yml
├── data/raw/              suivi par DVC
├── src/                   features, validate, preprocess, train, evaluate, attacks, gate, registry (puis drift)
├── api/                   main.py
├── tests/                 unitaires, API, adverses
├── k8s/                   manifestes
├── monitoring/            prometheus.yml, dashboard Grafana
├── docs/                  design.md, threat-model.md
├── dvc.yaml  dvc.lock  params.yaml
├── Dockerfile  docker-compose.yml
└── requirements.txt       versions figées
```

## 8. Points techniques à régler au début

- **Python 3.12 pour tous.** Le PC de Souhaib utilise 3.14 par défaut ; certaines bibliothèques risquent de ne pas suivre.
- **Stockage partagé.** Un remote DVC ou un MLflow sur `localhost` n'est accessible ni à l'équipe ni à GitHub Actions. Choix : Supabase (stockage S3 pour DVC et les modèles, PostgreSQL pour MLflow), testé le 17/12/2026. La Data API doit rester désactivée : sinon la clé publique peut lire les tables MLflow. MLflow dans Compose sert au développement local.
- **Déploiement depuis GitHub.** Un runner hébergé n'atteint pas un cluster sur votre PC. Utiliser un runner auto-hébergé, dans un **dépôt privé** (dans un dépôt public, une PR externe pourrait exécuter du code sur le PC). Sur un dépôt privé gratuit, vérifier que la protection des branches et l'approbation manuelle sont disponibles ; sinon, lancer le déploiement à la main.
- **Cluster.** minikube avec Calico, pour que les NetworkPolicy soient réellement appliquées, et l'addon `metrics-server`, nécessaire au HPA. minikube reste à installer.
- **Mémoire.** Docker dispose d'environ 8 Go sur ce PC : arrêter Compose avant de lancer le cluster.
- **Deux précisions sur le cours.** Pour revenir à une ancienne version : `git checkout <commit>` puis `dvc checkout` (`dvc checkout` ne prend pas un commit). Et un Secret Kubernetes est encodé en base64, pas chiffré : ne jamais le mettre dans Git.

## 9. Scénario de démonstration

1. Un membre pousse une modification qui dégrade le modèle : **le gate bloque la PR**.
2. Il corrige : la CI passe, le modèle `candidate` apparaît dans MLflow.
3. Promotion en `champion`, image scannée et publiée, déploiement canary sur Kubernetes.
4. **Attaque 1** : données empoisonnées, le pipeline refuse l'entraînement.
5. **Attaque 2** : spam déguisé, comparaison avant / après défense.
6. **Attaque 3** : modèle modifié, l'API refuse de le charger.
7. Envoi des commentaires de la 5ᵉ vidéo : alerte de dérive, puis réentraînement.
8. Rollback vers l'ancien modèle.
