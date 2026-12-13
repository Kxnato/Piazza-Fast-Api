# Development Log

## Phases / Milestones (plan)

### Phase 1 — Initial setup (Milestone 1)
- Create project structure and dependencies (`pyproject.toml`, app package layout).
- Configure FastAPI app, settings, SQLAlchemy/SQLite database, and base models.
- Add Docker/Kubernetes skeleton files and initial README.
- Outcome: app boots locally; `/health` and docs available.

### Phase 2 — Application development (Milestone 2)
- Implement data models/constraints for users, posts, reactions, comments (UTC timestamps, topic storage, status derivation).
- Implement auth: registration (unique email, bcrypt hash), login (JWT bearer, expiry), token verification/dependencies.
- Implement Piazza rules: create/browse/get posts, topic/status filtering, reactions (one per user/post, switch, no self-reaction, no interactions on expired posts), comments, expiry handling, most-active-live-post ranking (likes+dislikes, tie-breakers).
- Implement consistent validation and error codes (401/403/404/409/422) per spec.

### Phase 3 — Automated testing (Milestone 3)
- Add pytest fixtures with isolated SQLite DB and controllable clock (freezegun).
- Implement unit tests (expiry boundary, reaction transitions, ranking/ties).
- Implement API integration tests covering TC01–TC20 and required negative/edge cases.
- Produce requirement-to-test matrix and fix defects found by tests.

### Phase 4 — Containerisation (Milestone 4)
- Finalize Dockerfile/.dockerignore and runtime config (DB path/JWT secret via env).
- Build/run locally and on GCP VM; verify API via VM address.
- Publish versioned image to Docker Hub; record tag + digest.
- Document reproducible build/run commands in README.

### Phase 5 — Kubernetes deployment (Milestone 5)
- Write/apply K8s manifests (Deployment w/ Recreate, 1 replica, Service LoadBalancer, PVC, ConfigMap/Secret).
- Deploy to GKE and verify API + persistence across Pod deletion/replacement.
- Perform versioned image update and confirm data preserved.
- Collect evidence (commands/results) and clean up cloud resources.

## Entries

### 2026-12-11 — Phase 1 (Initial setup)
- Work completed: Scaffolded FastAPI project, SQLAlchemy models/schemas, config, Docker/K8s skeleton, initial README and test skeleton.
- Key decision/problem: Used SQLite + SQLAlchemy 2.0 with UTC timestamps; kept API/core logic as stubs for Phase 2.
- Related commits: b5e9ff5 (Milestone 1 scaffold), 0bd21b0 (API stubs/core placeholders/test scaffolding).
- Sources/assistance: Course teaching materials (FastAPI/SQLAlchemy/JWT/Docker/K8s patterns). No external complete solution used.

### 2026-12-11 — Phase 2 (Application development) — in progress
- Work completed: Implementing authentication, post/reaction/comment business rules, expiry and ranking endpoints per assignment spec.
- Key decision/problem: Enforce author from JWT `sub`; compare expiry in UTC (`current_time >= expires_at`); reject naive expiry timestamps (422).
- Related commits: (this phase)
- Sources/assistance: Assignment spec; no external complete solution used.

### 2026-12-12 — Phase 5 (Kubernetes deployment)
- Work completed: Reworked the GKE manifests for a reproducible deployment: ConfigMap for non-secret settings, Secret removed from kustomize (created out-of-band), absolute PVC database path, single replica + `Recreate`, LoadBalancer Service, hardened pod/container security contexts, startup/liveness/readiness probes, and UID/GID 1000 aligned between the Dockerfile and Pod.
- Key decision/problem: `kubectl apply -k` must not overwrite the real `JWT_SECRET_KEY`, so `secret.example.yaml` is documentation and `secret.yaml` is no longer a kustomize resource. `DATABASE_URL` was moved to the ConfigMap as `sqlite:////data/piazza.db` (four slashes) so SQLite uses the mounted PVC instead of `/app/data`.
- Verification tooling: Added `scripts/k8s_smoke_test.py` (`health`/`seed`/`verify`) to prove users, post, like and comments survive Pod replacement and image updates; added static manifest tests; documented the evidence template in `docs/phase5-evidence.md`.
- Local validation: `kubectl kustomize k8s/` succeeds; `31 passed, 1 warning` with pytest; smoke `seed`/`verify` passed locally and `verify` still passed after a server restart against the same SQLite file.
- Container validation: built the image locally and confirmed the process runs as UID/GID 1000 with a healthy `/health`; `verify` still passed after deleting and recreating the container with the same named volume at `/data`.
- Outstanding (environment-dependent): actual GKE apply, LoadBalancer check, Pod-deletion test and versioned rollout require a configured GCP project/cluster; no cluster context or `gcloud` was available in this environment. No evidence values were fabricated.
- Related commits: (not committed; intentionally not pushed)
- Sources/assistance: Assignment spec and Kubernetes documentation; no external complete solution used.
