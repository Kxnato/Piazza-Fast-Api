"""Static checks for the Phase 5 Kubernetes manifests.

These tests do not need a cluster. They prevent regressions such as the
SQLite path drifting off the mounted volume or a placeholder Secret being
re-applied over the real one.
"""

from pathlib import Path

import yaml

K8S_DIR = Path(__file__).resolve().parents[1] / "k8s"


def load_yaml(name: str) -> dict:
    with (K8S_DIR / name).open(encoding="utf-8") as handle:
        document = yaml.safe_load(handle)
    assert isinstance(document, dict), f"{name} did not contain a YAML mapping"
    return document


def test_kustomization_resources_and_labels() -> None:
    kustomization = load_yaml("kustomization.yaml")

    assert kustomization["namespace"] == "piazza"
    assert set(kustomization["resources"]) == {
        "namespace.yaml",
        "configmap.yaml",
        "pvc.yaml",
        "deployment.yaml",
        "service.yaml",
    }
    # A committed/placeholder Secret must never be applied over the real one.
    assert "secret.yaml" not in kustomization["resources"]
    assert "secret.example.yaml" not in kustomization["resources"]
    assert "commonLabels" not in kustomization

    pairs = kustomization["labels"][0]["pairs"]
    assert pairs == {"app": "piazza-api", "managed-by": "kustomize"}

    image = kustomization["images"][0]
    assert image["name"] == "YOUR_DOCKERHUB_USERNAME/piazza-fastapi"
    assert image["newTag"] == "v1.0.0"


def test_configmap_uses_absolute_pvc_database_path() -> None:
    configmap = load_yaml("configmap.yaml")
    data = configmap["data"]

    assert configmap["metadata"]["namespace"] == "piazza"
    # Four slashes => absolute /data/piazza.db, which is the mounted PVC.
    assert data["DATABASE_URL"] == "sqlite:////data/piazza.db"
    assert data["DEBUG"] == "false"
    assert "JWT_SECRET_KEY" not in data


def test_deployment_single_replica_recreate_and_pvc() -> None:
    deployment = load_yaml("deployment.yaml")
    spec = deployment["spec"]

    assert spec["replicas"] == 1
    assert spec["strategy"]["type"] == "Recreate"
    assert spec["selector"]["matchLabels"] == {"app": "piazza-api"}

    pod_spec = spec["template"]["spec"]
    container = pod_spec["containers"][0]
    assert container["name"] == "piazza-api"
    assert container["ports"][0]["containerPort"] == 8000

    env_from = {
        item.get("configMapRef", {}).get("name") or item.get("secretRef", {}).get("name")
        for item in container["envFrom"]
    }
    assert env_from == {"piazza-config", "piazza-secrets"}

    assert container["volumeMounts"] == [{"name": "piazza-data", "mountPath": "/data"}]
    volume = pod_spec["volumes"][0]
    assert volume["name"] == "piazza-data"
    assert volume["persistentVolumeClaim"]["claimName"] == "piazza-pvc"

    for probe in ("startupProbe", "livenessProbe", "readinessProbe"):
        assert container[probe]["httpGet"]["path"] == "/health"
        assert container[probe]["httpGet"]["port"] == 8000


def test_deployment_security_context_matches_image_uid() -> None:
    deployment = load_yaml("deployment.yaml")
    pod_spec = deployment["spec"]["template"]["spec"]
    container = pod_spec["containers"][0]

    pod_security = pod_spec["securityContext"]
    assert pod_security["runAsNonRoot"] is True
    assert pod_security["runAsUser"] == 1000
    assert pod_security["runAsGroup"] == 1000
    assert pod_security["fsGroup"] == 1000

    container_security = container["securityContext"]
    assert container_security["allowPrivilegeEscalation"] is False
    assert container_security["capabilities"]["drop"] == ["ALL"]


def test_service_is_load_balancer_on_port_80() -> None:
    service = load_yaml("service.yaml")

    assert service["metadata"]["name"] == "piazza-api"
    assert service["spec"]["type"] == "LoadBalancer"
    assert service["spec"]["selector"] == {"app": "piazza-api"}
    assert service["spec"]["ports"] == [
        {"port": 80, "targetPort": 8000, "protocol": "TCP", "name": "http"}
    ]


def test_pvc_is_single_writer_volume() -> None:
    pvc = load_yaml("pvc.yaml")

    assert pvc["metadata"]["name"] == "piazza-pvc"
    assert pvc["metadata"]["namespace"] == "piazza"
    assert pvc["spec"]["accessModes"] == ["ReadWriteOnce"]
    assert pvc["spec"]["resources"]["requests"]["storage"] == "1Gi"


def test_secret_example_is_placeholder_only() -> None:
    secret = load_yaml("secret.example.yaml")

    assert secret["metadata"]["name"] == "piazza-secrets"
    assert secret["metadata"]["namespace"] == "piazza"
    assert secret["stringData"] == {"JWT_SECRET_KEY": "REPLACE_WITH_A_STRONG_RANDOM_SECRET"}
