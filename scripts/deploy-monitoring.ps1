param([string]$Samples = "data/processed")
$ErrorActionPreference = "Stop"
function Confirm-Exit {
    if ($LASTEXITCODE -ne 0) { throw "Command failed ($LASTEXITCODE)" }
}
$train = (Resolve-Path "$Samples/train.csv").Path
$current = (Resolve-Path "$Samples/production.csv").Path
kubectl --context minikube -n spam-mlops rollout status deployment/spam-api --timeout=120s
Confirm-Exit
docker build -t spam-drift:1.0.0 -f monitoring/Dockerfile.drift .
Confirm-Exit
minikube -p minikube image load spam-drift:1.0.0 --overwrite
Confirm-Exit
$prom = docker image ls prom/prometheus:v3.5.0 -q
if ($prom) {
    minikube -p minikube image load prom/prometheus:v3.5.0 --overwrite
    Confirm-Exit
}
$secret = kubectl --context minikube -n spam-mlops create secret generic spam-samples --from-file="train.csv=$train" --from-file="production.csv=$current" --dry-run=client -o json
Confirm-Exit
$secret | kubectl --context minikube -n spam-mlops apply --server-side -f -
Confirm-Exit
kubectl --context minikube apply -f k8s/prometheus.yaml -f k8s/cronjob.yaml
Confirm-Exit
kubectl --context minikube -n spam-mlops rollout status statefulset/prometheus --timeout=240s
Confirm-Exit
$job = "drift-test-" + (Get-Date -Format yyyyMMddHHmmss)
kubectl --context minikube -n spam-mlops create job --from=cronjob/spam-drift $job
Confirm-Exit
kubectl --context minikube -n spam-mlops wait --for=condition=complete job/$job --timeout=300s
Confirm-Exit
kubectl --context minikube -n spam-mlops logs job/$job
Confirm-Exit
