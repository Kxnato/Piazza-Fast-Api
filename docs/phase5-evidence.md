# Phase 5 — Kubernetes deployment evidence

Fill this file with output that was actually observed. Do not paste expected values
as if they were results. Replace every `<...>` placeholder before submission.

## Environment

| Item | Value |
|---|---|
| Date/time (UTC) | `<YYYY-MM-DD HH:MM:SS>` |
| Operator | `<name>` |
| GCP project ID | `<project-id>` |
| Zone | `<zone, e.g. us-central1-a>` |
| Cluster | `<cluster-name>` |
| Namespace | `piazza` |
| Image tag | `<dockerhub-username>/piazza-fastapi:v1.0.0` |
| Image digest | `<sha256:...>` |
| Service IP | `<external IP>` |

## Local pre-deployment checks

| Check | Command | Result |
|---|---|---|
| Manifest build | `kubectl kustomize k8s/` | `<paste result>` |
| Manifest tests | `python -m pytest tests/test_k8s_manifests.py -q` | `<paste result>` |

## Deployment

```bash
gcloud container clusters get-credentials <cluster-name> --zone=<zone>
kubectl apply -f k8s/namespace.yaml
kubectl create secret generic piazza-secrets -n piazza \
  --from-literal=JWT_SECRET_KEY="<secret>"
kubectl apply -k k8s/
kubectl rollout status deployment/piazza-api -n piazza
```

| Command | Observed output |
|---|---|
| `kubectl get pods -n piazza` | `<paste>` |
| `kubectl get svc piazza-api -n piazza` | `<paste>` |
| `curl http://<external-ip>/health` | `<paste>` |

## Persistence across Pod replacement

Seed data:

```bash
python scripts/k8s_smoke_test.py seed --base-url http://<external-ip>
```

Recorded `post_id`: `<post id>`

Delete/replace the Pod:

```bash
kubectl delete pod -l app=piazza-api -n piazza
kubectl rollout status deployment/piazza-api -n piazza
kubectl wait --for=condition=Ready pod -l app=piazza-api -n piazza --timeout=180s
```

Verify the same data:

```bash
python scripts/k8s_smoke_test.py verify
```

| Check | Before replacement | After replacement |
|---|---|---|
| `verify` result | `<paste>` | `<paste>` |
| Post ID | `<id>` | `<id>` |
| Likes / dislikes | `<n> / <n>` | `<n> / <n>` |
| Comment count | `<n>` | `<n>` |

## Versioned image update

New tag: `<dockerhub-username>/piazza-fastapi:v1.0.1`

```bash
docker build -t <dockerhub-username>/piazza-fastapi:v1.0.1 .
docker push <dockerhub-username>/piazza-fastapi:v1.0.1
# edit k8s/kustomization.yaml: images[0].newTag = v1.0.1
kubectl apply -k k8s/
kubectl rollout status deployment/piazza-api -n piazza
python scripts/k8s_smoke_test.py verify
```

| Check | Observed output |
|---|---|
| Rollout status | `<paste>` |
| Running image | `<paste output of kubectl get deploy piazza-api -n piazza -o jsonpath='{.spec.template.spec.containers[0].image}'>` |
| Post-update `verify` | `<paste>` |

## Cleanup

```bash
kubectl delete namespace piazza
gcloud container clusters delete <cluster-name> --zone=<zone>
```

| Command | Observed output |
|---|---|
| `kubectl get namespace piazza` after deletion | `<paste>` |
| Cluster deletion | `<paste>` |
