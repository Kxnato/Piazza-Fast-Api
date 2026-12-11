# Piazza Discussion Platform API

FastAPI discussion platform where registered users publish posts by topic, react, and comment. Expired posts remain readable but accept no further interactions.

## Tech Stack

- Python 3.11+, FastAPI
- SQLAlchemy 2.0, SQLite
- Pydantic v2
- JWT (python-jose), bcrypt (passlib)
- pytest
- Docker, Kubernetes (GKE)

## Quick Start

```bash
git clone <repo-url>
cd piazza-fastapi
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
# edit .env with your config
uvicorn app.main:app --reload
```

API docs at http://localhost:8000/docs

## Configuration

Create `.env` with:

```
APP_NAME=Piazza API
DEBUG=true
DATABASE_URL=sqlite:///./piazza.db
JWT_SECRET_KEY=your-strong-secret-key-min-32-chars
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30
```

Generate secret: `openssl rand -base64 32`

## API Endpoints

| Method | Endpoint | Auth |
|--------|----------|------|
| POST | `/auth/register` | No |
| POST | `/auth/login` | No |
| GET | `/auth/me` | Yes |
| POST | `/posts` | Yes |
| GET | `/posts` | No |
| GET | `/posts/{id}` | No |
| PUT | `/posts/{id}/reaction` | Yes |
| POST | `/posts/{id}/comments` | Yes |
| GET | `/topics/{topic}/most-active` | No |
| GET | `/health` | No |

Query params for `/posts`: `topic` (Politics/Health/Sport/Tech), `status` (Live/Expired)

## Tests

```bash
python -m pytest
python -m pytest -v
python -m pytest tests/test_auth.py
python -m pytest tests/test_posts.py
```

Uses isolated SQLite DB and freezegun for time control.

## Docker

```bash
docker build -t your-user/piazza-fastapi:v1.0.0 .
mkdir -p data
docker run -d -p 8000:8000 -v $(pwd)/data:/data \
  -e DATABASE_URL=sqlite:///./data/piazza.db \
  -e JWT_SECRET_KEY=your-secret \
  your-user/piazza-fastapi:v1.0.0
docker push your-user/piazza-fastapi:v1.0.0
```

Or use `docker-compose up -d` (needs `.env` with JWT_SECRET_KEY).

## Kubernetes (GKE)

```bash
export PROJECT_ID=your-project
export CLUSTER_NAME=piazza-cluster
export ZONE=us-central1-a
export DOCKERHUB_USER=your-user

gcloud container clusters create $CLUSTER_NAME --zone=$ZONE --num-nodes=1 --machine-type=e2-medium
gcloud container clusters get-credentials $CLUSTER_NAME --zone=$ZONE

JWT_SECRET=$(openssl rand -base64 32)
kubectl create secret generic piazza-secrets -n piazza \
  --from-literal=JWT_SECRET_KEY=$JWT_SECRET \
  --from-literal=DATABASE_URL=sqlite:///./data/piazza.db

# Update k8s/kustomization.yaml with your image, then:
kubectl apply -k k8s/
```

Verify: `kubectl get pods -n piazza`, `kubectl get svc -n piazza`

Test persistence: create post, delete pod, verify post still exists.

## Project Structure

```
piazza-fastapi/
├── app/
│   ├── api/           # auth, posts, health
│   ├── core/          # config, db, auth, posts logic
│   ├── models/        # SQLAlchemy models
│   ├── schemas/       # Pydantic schemas
│   └── main.py
├── tests/
├── k8s/
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
└── README.md
```

See `development-log.md` for milestone tracking.