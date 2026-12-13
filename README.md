# Piazza Discussion Platform API

FastAPI backend for a Piazza-style discussion platform. Registered users can publish posts by topic, react (like/dislike), and comment. Expired posts remain readable but reject new reactions and comments.

## Tech stack

- Python 3.11+, FastAPI
- Pydantic v2 (request/response validation)
- SQLAlchemy 2.0 + SQLite (persistent storage)
- JWT bearer auth (`python-jose`) + password hashing (`passlib[bcrypt]`)
- pytest + FastAPI `TestClient` (unit + API integration tests)
- Docker / Docker Compose
- Kubernetes manifests for GKE (Deployment, Service, PVC, Secret)

## Repository layout

```text
app/
  api/        # route handlers (auth, posts, topics, health)
  core/       # config, db session, auth, post business rules
  models/     # SQLAlchemy models
  schemas/    # Pydantic schemas
  main.py     # FastAPI app
tests/        # pytest unit + API integration tests
scripts/      # Kubernetes persistence smoke-test helper
k8s/          # Kubernetes manifests (GKE)
docs/         # Phase 5 evidence template
Dockerfile
docker-compose.yml
requirements.txt
.env.example
```

## Prerequisites

- Python 3.11+
- Docker (for container run)
- `kubectl` + `gcloud` (for GKE deployment)

## Configuration

The app is configured via environment variables (see `app/core/config.py`):

| Variable | Description | Example / default |
|---|---|---|
| `APP_NAME` | API title | `Piazza API` |
| `DEBUG` | Enable debug mode | `false` |
| `DATABASE_URL` | SQLAlchemy DB URL (SQLite) | `sqlite:///./piazza.db` (local) |
| `JWT_SECRET_KEY` | **Required secret** used to sign JWTs | set a strong random value |
| `JWT_ALGORITHM` | JWT algorithm | `HS256` |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | Token expiry (minutes) | `30` |

Create a local `.env` from the example (do **not** commit real secrets):

```bash
cp .env.example .env
# edit .env and set JWT_SECRET_KEY to a strong value
```

Generate a secret (example):

```bash
openssl rand -base64 32
```

**SQLite location notes**
- Local default: `./piazza.db` (from `DATABASE_URL=sqlite:///./piazza.db`)
- Docker/GKE: use a path on a mounted volume, e.g. `sqlite:////data/piazza.db`

## Run locally

```bash
python -m venv .venv
# Linux/macOS
source .venv/bin/activate
# Windows (PowerShell)
# .\.venv\Scripts\Activate.ps1

pip install -e ".[dev]"
uvicorn app.main:app --reload
```

API:
- Base URL: `http://localhost:8000`
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- Health: `http://localhost:8000/health`

## Run tests (pytest)

Run the full suite (unit + API integration):

```bash
python -m pytest
```

Verbose:

```bash
python -m pytest -v
```

Notes:
- Tests use an isolated temporary SQLite database per test (no local dev DB changes).
- Expiry/time-dependent tests use `freezegun` (no real waiting).
- The suite does not require cloud access.

## Docker

### Build

```bash
docker build -t <dockerhub-username>/piazza-fastapi:v1.0.0 .
```

### Run (with persistent SQLite volume)

Linux/macOS:

```bash
mkdir -p data
docker run -d --name piazza-api \
  -p 8000:8000 \
  -e DATABASE_URL=sqlite:////data/piazza.db \
  -e JWT_SECRET_KEY="<your-strong-secret>" \
  -v "$(pwd)/data:/data" \
  <dockerhub-username>/piazza-fastapi:v1.0.0
```

Windows PowerShell:

```powershell
mkdir data -Force
docker run -d --name piazza-api `
  -p 8000:8000 `
  -e DATABASE_URL=sqlite:////data/piazza.db `
  -e JWT_SECRET_KEY="<your-strong-secret>" `
  -v ${PWD}/data:/data `
  <dockerhub-username>/piazza-fastapi:v1.0.0
```

Verify:

```bash
curl http://localhost:8000/health
```

Stop/remove:

```bash
docker rm -f piazza-api
```

### Docker Compose (local)

```bash
# .env must define JWT_SECRET_KEY
docker compose up -d --build
docker compose logs -f
docker compose down
```

### Push image to Docker Hub (versioned)

```bash
docker login
docker push <dockerhub-username>/piazza-fastapi:v1.0.0
```

Record for the report (VM/GKE evidence): image tag and image digest.

## Kubernetes (GKE) deployment

The manifests in `k8s/` deploy a single-replica API with a `Recreate` strategy, a
`LoadBalancer` Service, and a PVC mounted at `/data` for the SQLite DB.

| Resource | Name | Notes |
|---|---|---|
| Namespace | `piazza` | Created by the kustomization |
| ConfigMap | `piazza-config` | Non-secret settings, including `DATABASE_URL=sqlite:////data/piazza.db` |
| Secret | `piazza-secrets` | `JWT_SECRET_KEY` only; created out-of-band, **not** in the kustomization |
| PVC | `piazza-pvc` | 1Gi `ReadWriteOnce`, cluster default StorageClass, mounted at `/data` |
| Deployment | `piazza-api` | 1 replica, `Recreate`, UID/GID 1000 |
| Service | `piazza-api` | `LoadBalancer`, port 80 -> container port 8000 |

`k8s/secret.example.yaml` is documentation only. The real Secret is deliberately
excluded from `kustomization.yaml`, so `kubectl apply -k k8s/` cannot overwrite it
with a placeholder.

### 1. Build/push image (versioned)

Replace `<dockerhub-username>` with your Docker Hub account, then update the image
name in `k8s/kustomization.yaml` to match.

```bash
docker build -t <dockerhub-username>/piazza-fastapi:v1.0.0 .
docker push <dockerhub-username>/piazza-fastapi:v1.0.0
```

Record the pushed tag and digest for the report:

```bash
docker inspect --format='{{index .RepoDigests 0}}' <dockerhub-username>/piazza-fastapi:v1.0.0
```

### 2. Validate manifests locally (no cluster required)

```bash
kubectl kustomize k8s/
python -m pytest tests/test_k8s_manifests.py -q
```

### 3. Create cluster and connect

The cluster name/zone below are examples; use values for your own GCP project.
Creating a cluster is billable, so remember the cleanup step.

```bash
gcloud container clusters create piazza-cluster --zone=us-central1-a --num-nodes=1 --machine-type=e2-medium
gcloud container clusters get-credentials piazza-cluster --zone=us-central1-a
```

### 4. Create namespace and secret (never commit secrets)

```bash
kubectl apply -f k8s/namespace.yaml

# First creation:
kubectl create secret generic piazza-secrets -n piazza \
  --from-literal=JWT_SECRET_KEY="$(openssl rand -base64 32)"

# To rotate/replace an existing Secret:
kubectl create secret generic piazza-secrets -n piazza \
  --from-literal=JWT_SECRET_KEY="$(openssl rand -base64 32)" \
  --dry-run=client -o yaml | kubectl apply -f -
```

`DATABASE_URL` lives in the ConfigMap, not the Secret.

### 5. Deploy

```bash
kubectl apply -k k8s/
kubectl rollout status deployment/piazza-api -n piazza
kubectl get pods -n piazza
kubectl get svc piazza-api -n piazza
```

Do not continue until the Pod is `Running` and `Ready`.

### 6. Verify (service address)

```bash
export PIAZZA_IP=$(kubectl get svc piazza-api -n piazza -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
curl http://$PIAZZA_IP/health
```

If the external IP is still `<pending>`, wait and re-run the `kubectl get svc` command.

### 7. Persistence check (Pod replacement)

Seed data before touching the Pod. The helper script registers two users, creates a
post, adds a like and two comments, and writes `k8s-smoke-state.json` (git-ignored):

```bash
python scripts/k8s_smoke_test.py seed --base-url http://$PIAZZA_IP
```

Delete only the Pod; the Deployment, PVC and Secret remain:

```bash
kubectl delete pod -l app=piazza-api -n piazza
kubectl rollout status deployment/piazza-api -n piazza
kubectl wait --for=condition=Ready pod -l app=piazza-api -n piazza --timeout=180s
```

Re-authenticate and re-read the same post, like count and comments:

```bash
python scripts/k8s_smoke_test.py verify
```

Expected: `"ok": true`, the same `post_id`, `"likes": 1`, and both comment bodies.

### 8. Versioned update (preserve data)

Build/push a new tag (e.g. `v1.0.1`), change `newTag` in
`k8s/kustomization.yaml`, then:

```bash
kubectl apply -k k8s/
kubectl rollout status deployment/piazza-api -n piazza
python scripts/k8s_smoke_test.py verify
```

The PVC is independent of the Deployment, so the previously stored users, post,
reactions and comments must still be retrievable after the rollout.

### 9. Collect evidence

Use `docs/phase5-evidence.md` as the record for commands, outputs, image digest,
IP address, and before/after persistence results. Do not fill in results that were
not actually observed.

### 10. Cleanup (after collecting evidence)

```bash
kubectl delete namespace piazza
gcloud container clusters delete piazza-cluster --zone=us-central1-a
```

Deleting the namespace also deletes the PVC and the SQLite data.

## API endpoints (summary)

| Method | Endpoint | Auth | Purpose |
|---|---|---:|---|
| POST | `/auth/register` | No | Register user |
| POST | `/auth/login` | No | Login, returns JWT |
| POST | `/posts` | Yes | Create post |
| GET | `/posts` | Yes | Browse posts (`topic`, `status` filters) |
| GET | `/posts/{post_id}` | Yes | Get one post |
| PUT | `/posts/{post_id}/reaction` | Yes | Like/dislike/switch reaction |
| POST | `/posts/{post_id}/comments` | Yes | Add comment |
| GET | `/topics/{topic}/most-active` | Yes | Most active live post in topic |
| GET | `/health` | No | Health check |

## Notes / limitations

- SQLite is file-based: simple and suitable for this coursework, but limited for concurrent writes and horizontal scaling.
- Kubernetes is configured with **1 replica** and **Recreate** strategy because of SQLite.
- Secrets must be provided via environment variables / Kubernetes Secret (never committed).

## Development log

See `development-log.md` for milestone-by-milestone progress notes.
