# Elearning Backend

Python API for the Learnerly learning app, built with FastAPI. The interactive Swagger UI is available at `/docs`, and the OpenAPI schema at `/openapi.json`.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000/docs> to explore the API.

## API starter endpoints

- `GET /health` — service and version status
- `GET /api/v1/courses` — starter course catalogue
- `GET /api/v1/courses/{course_id}` — course details

The in-memory course data is a placeholder for a persistent course store.

## Deploy from GitHub Actions

The workflow in `.github/workflows/deploy.yml` builds the app, packages it, then copies the release to `169.58.48.37` over SSH. Configure these GitHub Actions repository secrets before running it:

- `DEPLOY_SSH_PRIVATE_KEY` — preferred: private key for the deploy account (public key must be in that account's `authorized_keys`)
- `DEPLOY_SSH_PASSWORD` — optional alternative to the private key; store only a newly rotated password here, never commit it
- `DEPLOY_USER` — SSH account name (use a dedicated deploy account where possible)
- `DEPLOY_HOST` — set to `169.58.48.37`
- `DEPLOY_PATH` — absolute app directory, such as `/opt/elearning-backend`

The server needs SSH access, Python 3.11+, systemd, and sudo access for the deploy account. On Ubuntu with Python 3.12, the workflow installs `python3.12-venv` before creating the app's virtual environment. It creates/restarts `elearning-backend.service` listening on port 8000. Allow inbound TCP 8000 in the server firewall/security group to make the API and Swagger UI public. Swagger will be at <http://169.58.48.37:8000/docs> after deployment. For production, put a reverse proxy with TLS in front of it.

If an SSH password has been shared in chat or another untrusted place, rotate it before adding a credential to GitHub Actions. Prefer a dedicated account with a newly generated SSH key over root password authentication.

Deployment is triggered on pushes to `main` that change this project, or manually from the Actions tab.
# PostgreSQL development setup

The backend now requires PostgreSQL for course reads. Configure the connection before starting FastAPI:

```bash
export DATABASE_URL='postgresql://user:password@localhost:5432/learnerly'
psql "$DATABASE_URL" -f migrations/001_initial.sql
psql "$DATABASE_URL" -f migrations/002_seed_demo.sql
uvicorn app.main:app --reload
```

The seed migration contains development-only users, courses, lessons, YouTube video IDs, enrollment, and progress. Never run it against production.
