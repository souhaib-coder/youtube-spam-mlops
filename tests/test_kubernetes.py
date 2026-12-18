from pathlib import Path

import yaml


def manifest(name):
    return yaml.safe_load(Path(f"k8s/{name}.yaml").read_text(encoding="utf8"))


def test_service_and_probes():
    deploy = manifest("deployment")
    template = deploy["spec"]["template"]
    labels = template["metadata"]["labels"]
    service = manifest("service")["spec"]
    assert deploy["spec"]["replicas"] == 2
    assert service["selector"] == deploy["spec"]["selector"]["matchLabels"] == labels
    assert manifest("networkpolicy")["spec"]["podSelector"]["matchLabels"] == labels
    api = template["spec"]["containers"][0]
    assert service["ports"][0]["targetPort"] == api["ports"][0]["containerPort"] == 8000
    for probe, path in [("startup", "/startup"), ("readiness", "/ready"), ("liveness", "/health")]:
        assert api[probe + "Probe"]["httpGet"]["path"] == path
    assert api["securityContext"]["readOnlyRootFilesystem"]
    assert template["spec"]["securityContext"]["runAsNonRoot"]
    assert api["env"][0]["valueFrom"]["secretKeyRef"]["key"] == "API_KEY"


def test_autoscaling():
    hpa = manifest("hpa")["spec"]
    assert hpa["scaleTargetRef"]["name"] == manifest("deployment")["metadata"]["name"]
    assert (hpa["minReplicas"], hpa["maxReplicas"]) == (2, 5)
    assert hpa["metrics"][0]["resource"]["target"]["averageUtilization"] == 60
    assert len(manifest("config")["data"]["MODEL_SHA256"]) == 64
