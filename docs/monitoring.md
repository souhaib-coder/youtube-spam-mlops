# Étape 7 · Surveillance

Déployer l'API et Calico avec docs/kubernetes.md avant la surveillance.
Après fusion de feature/kubernetes, synchroniser cette branche avec develop.
L'image spam-drift ajoute le script à l'image locale spam-api:1.0.0.
Relancer les deux déploiements après un changement de modèle.

Depuis le dossier youtube-spam-monitoring, utiliser les données de l'autre copie Git.

```powershell
.\scripts\deploy-monitoring.ps1 -Samples ..\youtube-spam-mlops\data\processed
kubectl --context minikube -n spam-mlops get statefulset,pvc,cronjob,jobs
kubectl --context minikube -n spam-mlops port-forward svc/prometheus 9090:9090
```

Depuis un clone unique avec les CSV récupérés par DVC, omettre -Samples.
Le script lance également une exécution immédiate et affiche son résultat JSON.
Les deux petits CSV de démonstration sont montés en lecture seule depuis un Secret,
limité à 1 Mio. Ils ne sont ni dans Git ni dans les images. Restreindre l'accès
aux Secrets, car leur encodage seul ne protège pas les données.

Ouvrir http://localhost:9090/targets. Le service sans IP expose chaque pod prêt
par DNS. Le label access=spam-api autorise Prometheus à lire /metrics.
Vérifier dans http://localhost:9090/query après deux collectes et quelques prédictions.

- `sum(up{job="spam-api"})` donne le nombre de cibles disponibles.
- `sum by (label) (increase(spam_predictions_total[5m]))` compte les prédictions.
- `histogram_quantile(0.95, sum by (le) (rate(spam_prediction_seconds_bucket[5m])))` estime le p95 en secondes.

Le CronJob compare train.csv à production.csv tous les jours à 02 h UTC.
Les données de démonstration sont fixes et doivent être remplacées pour suivre
une nouvelle période. Le test de Kolmogorov-Smirnov compare longueur, nombre
de signes de ponctuation ASCII, nombre de majuscules et score de spam.
Chaque seuil vaut 0,05 / 4. Une alerte est un signal à étudier, sans prouver
une baisse de précision. Les p-values sont approximatives pour les variables
discrètes. Les résultats agrégés sont dans les logs des Jobs, indépendants
des métriques temps réel de l'API.

```powershell
kubectl --context minikube -n spam-mlops get jobs --sort-by=.metadata.creationTimestamp
kubectl --context minikube -n spam-mlops logs job/NOM_DU_JOB
```

## Vérification locale du 18 décembre 2026

Promtool a validé la configuration. Le PVC de 1 Gio est lié. Prometheus a
retourné up=1 pour les deux pods initiaux et enregistré une prédiction ham.
Le Job manuel drift-test-20261218094522 créé depuis le CronJob a terminé
en 7 secondes sur 1 098 commentaires de référence et 295 de démonstration.

| Indicateur | Distance KS | Dérive au seuil de 0,0125 |
| --- | ---: | --- |
| Longueur | 0,1397 | Oui |
| Ponctuation | 0,0612 | Non |
| Majuscules | 0,0703 | Non |
| Score | 0,2293 | Oui |

Le déclenchement quotidien suppose que Minikube reste actif à 02 h UTC.
