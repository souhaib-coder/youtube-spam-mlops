param([string]$MonitoringRoot)
$ErrorActionPreference = "Stop"
if (-not (Test-Path "models/model.joblib")) { throw "Run dvc pull first" }
if (Test-Path ".venv/minikube.exe") { $env:Path = "$PWD\.venv;" + $env:Path }
if (-not $MonitoringRoot -and (Test-Path "scripts/deploy-monitoring.ps1")) { $MonitoringRoot = "." }
if ($MonitoringRoot) {
    $monitor = (Resolve-Path "$MonitoringRoot/scripts/deploy-monitoring.ps1").Path
    $samples = (Resolve-Path "data/processed").Path
}
if (-not (Get-Command minikube -ErrorAction SilentlyContinue)) {
    $env:Path = [Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [Environment]::GetEnvironmentVariable("Path","User") + ";" + $env:Path
}
if (-not (Get-Command minikube -ErrorAction SilentlyContinue)) {
    throw "Install Minikube first: winget install Kubernetes.minikube"
}
minikube start -p minikube --driver=docker --cni=calico --memory=4096 --keep-context
if ($LASTEXITCODE -ne 0) { throw "Minikube start failed" }
minikube -p minikube addons enable metrics-server
if ($LASTEXITCODE -ne 0) { throw "metrics-server failed" }
kubectl --context minikube -n kube-system rollout status daemonset/calico-node --timeout=900s
if ($LASTEXITCODE -ne 0) { throw "Calico not ready" }
kubectl --context minikube -n kube-system rollout status deployment/coredns --timeout=240s
if ($LASTEXITCODE -ne 0) { throw "DNS not ready" }
& "$PSScriptRoot/deploy-api.ps1"
& "$PSScriptRoot/test-api.ps1"
if ($MonitoringRoot) {
    Push-Location $MonitoringRoot
    try {
        & $monitor -Samples $samples
    } finally {
        Pop-Location
    }
}
kubectl --context minikube -n spam-mlops get pods,svc,hpa,cronjob,pvc
