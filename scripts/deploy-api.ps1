# Run from the root of the Kubernetes checkout.
$ErrorActionPreference = "Stop"
function Confirm-Exit {
    if ($LASTEXITCODE -ne 0) { throw "Command failed ($LASTEXITCODE)" }
}
$hash = (Get-FileHash models/model.joblib -Algorithm SHA256).Hash.ToLowerInvariant()
if (-not (Select-String -Quiet -SimpleMatch $hash k8s/config.yaml)) {
    throw "Check the model version and MODEL_SHA256 in k8s/config.yaml"
}
if (-not $env:API_KEY) {
    $bytes = New-Object byte[] 32
    [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    $env:API_KEY = [Convert]::ToBase64String($bytes)
}
minikube -p minikube status
Confirm-Exit
docker build -t spam-api:1.0.0 .
Confirm-Exit
minikube -p minikube image load spam-api:1.0.0 --overwrite
Confirm-Exit
kubectl --context minikube apply -f k8s/namespace.yaml
Confirm-Exit
$key = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($env:API_KEY))
@{apiVersion="v1";kind="Secret";metadata=@{name="spam-secrets";namespace="spam-mlops"};data=@{API_KEY=$key}} |
    ConvertTo-Json -Depth 4 | kubectl --context minikube apply --server-side -f -
Confirm-Exit
foreach ($manifest in 'config','rbac','networkpolicy','service','deployment','hpa') {
    kubectl --context minikube apply -f "k8s/$manifest.yaml"
    Confirm-Exit
}
kubectl --context minikube -n spam-mlops rollout restart deployment/spam-api
Confirm-Exit
kubectl --context minikube -n spam-mlops rollout status deployment/spam-api --timeout=240s
Confirm-Exit
