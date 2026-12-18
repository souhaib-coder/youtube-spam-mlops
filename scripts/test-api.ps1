$ErrorActionPreference = "Stop"
function Invoke-Cluster {
    $result = kubectl --context minikube -n spam-mlops @args
    if ($LASTEXITCODE -ne 0) { throw "kubectl failed" }
    return $result
}
if (-not $env:API_KEY) { throw "Run deploy-api.ps1 in this session first" }
$client = 'client-' + (Get-Date -Format HHmmss)
Invoke-Cluster run $client --image=spam-api:1.0.0 --restart=Never --command '--' python -c 'import time;time.sleep(240)'
try {
    Invoke-Cluster wait --for=condition=Ready pod/$client --timeout=90s
    $probe = @"
import urllib.request, urllib.error, socket, sys, json
socket.gethostbyname('spam-api')
try:
    urllib.request.urlopen('http://spam-api/health',timeout=4)
except (TimeoutError,urllib.error.URLError) as e:
    if sys.argv[1]=='deny' and isinstance(getattr(e,'reason',e),TimeoutError):
        print('Blocked as expected')
        sys.exit(0)
    raise
assert sys.argv[1]=='allow', 'NetworkPolicy not enforced'
for path in ['ready','startup','metrics']:
    assert urllib.request.urlopen('http://spam-api/'+path,timeout=5).status==200
req=urllib.request.Request('http://spam-api/predict',data=json.dumps({'text':'great song'}).encode(),headers={'Content-Type':'application/json'})
req.add_header('X-API-Key',sys.stdin.readline().strip())
print(urllib.request.urlopen(req,timeout=10).read())
"@
    $encoded = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($probe))
    $code = "import base64;exec(base64.b64decode('$encoded'))"
    Invoke-Cluster exec $client '--' python -c $code deny
    Invoke-Cluster label pod/$client access=spam-api
    Start-Sleep -Seconds 3
    $env:API_KEY | kubectl --context minikube -n spam-mlops exec -i $client '--' python -c $code allow
    if ($LASTEXITCODE -ne 0) { throw "Authorized test failed" }
} finally {
    Invoke-Cluster delete pod $client --ignore-not-found --wait=false
}
