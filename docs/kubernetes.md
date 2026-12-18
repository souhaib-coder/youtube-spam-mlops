# Étape 7 · API sur Minikube

Exécuter depuis la racine de feature/kubernetes dans PowerShell. Prérequis : Docker
Desktop Linux, Minikube, kubectl et assez de place pour les images et le cluster.
Sur un nouveau clone, configurer .env en local puis lancer .\env.ps1 et dvc pull.
Le SHA-256 du modèle de develop 7900931 est fixé dans k8s/config.yaml.
Ne le remplacer qu'après vérification de la provenance du nouveau modèle.

```powershell
if (Test-Path .venv/minikube.exe) { $env:Path = "$PWD\.venv;" + $env:Path }
minikube start -p minikube --driver=docker --cni=calico --memory=4096 --keep-context
minikube -p minikube addons enable metrics-server
.\scripts\deploy-api.ps1
.\scripts\test-api.ps1
kubectl --context minikube -n spam-mlops get pods,svc,hpa
```

Le déploiement construit l'image, crée le Secret et attend les deux pods.
Sans API_KEY définie, le script génère une clé pour la session PowerShell.
Une nouvelle session sans clé fera tourner le secret au prochain déploiement.
Ne jamais commiter .env. Le compte du pod ne reçoit aucun jeton automatique.
Calico applique la règle d'entrée aux pods du namespace portant access=spam-api.
Limiter les droits de création et de modification de pods, car ce label est déclaratif.
Le test utilise un pod temporaire, vérifie le refus, puis l'autorise et teste /predict.

## Démonstration sur le profil de test

```powershell
function Invoke-SpamKube { kubectl --context minikube -n spam-mlops @args }
Invoke-SpamKube get rs,pods
$pod = Invoke-SpamKube get pods -l app=spam-api -o jsonpath='{.items[0].metadata.name}'
Invoke-SpamKube delete pod $pod
Invoke-SpamKube get pods -w
```

Arrêter l'observation avec Ctrl+C. Le ReplicaSet recrée le pod.
Le Service distribue les requêtes aux pods prêts. La sonde startup laisse le temps
de charger le modèle, readiness autorise le trafic et liveness détecte les blocages.

```powershell
Invoke-SpamKube set env deployment/spam-api LOG_LEVEL=WARNING
Invoke-SpamKube rollout status deployment/spam-api
Invoke-SpamKube rollout undo deployment/spam-api
Invoke-SpamKube rollout status deployment/spam-api
Invoke-SpamKube top pods
```

Attendre les métriques CPU. Pour une charge de trois minutes sur le cluster local,
lancer la commande suivante puis suivre le HPA. Les probes ne nécessitent pas de clé.

```powershell
$load = @"
import concurrent.futures as futures
import time, urllib.request
end = time.time() + 180
def work(i):
    while time.time() < end:
        with urllib.request.urlopen('http://spam-api/metrics', timeout=5) as r:
            r.read()
with futures.ThreadPoolExecutor(12) as pool:
    list(pool.map(work, range(12)))
"@
$payload = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($load))
Invoke-SpamKube run charge --image=spam-api:1.0.0 --labels=access=spam-api --restart=Never --command '--' python -c "import base64;exec(base64.b64decode('$payload'))"
Invoke-SpamKube get hpa -w
Invoke-SpamKube delete pod charge
```

Le HPA vise 60 % des 200 mCPU demandés par pod, entre 2 et 5 réplicas.
La montée dépend de la charge observée. Le retour à deux pods peut prendre plusieurs minutes.

## Vérification locale du 18 décembre 2026

Profil minikube v1.39.0, Kubernetes v1.37.0, Calico, namespace spam-mlops.
Le test réseau a constaté un délai dépassé sans label puis une prédiction
ham à 0,09 avec le label et la clé. Le ReplicaSet a remplacé le pod supprimé.
Un changement temporaire de LOG_LEVEL puis rollout undo ont réussi.
Le HPA a observé 242 % du CPU demandé et augmenté le nombre de pods
de 2 à 4 puis à 5. Le Deployment a affiché 5/5 prêts. Le pod de charge
a été supprimé. Ces mesures sont propres au test local.

Pour redéployer depuis la racine Kubernetes, lancer `.\scripts\start-local.ps1`.
Pour inclure la surveillance depuis le dossier voisin, utiliser
`.\scripts\start-local.ps1 -MonitoringRoot ..\youtube-spam-monitoring`.
Après fusion, le script détecte la surveillance dans le même dépôt.
Il régénère la clé si API_KEY est absente et relance les pods.
