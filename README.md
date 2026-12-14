# LabBox — On-Demand Containerized Programming Lab Environments

LabBox is a full-stack virtual programming laboratory platform designed for university computer science courses, workshops, and exams. It provisions isolated, resource-capped Docker containers running browser-based VS Code (`code-server`) for **Python 3.12**, **C++ (GCC/G++)**, and **MySQL 8**, backed by persistent Docker volumes, Traefik v3 reverse proxy routing, PostgreSQL 16 state management, Prometheus/cAdvisor/Grafana telemetry, and Azure Blob Storage backups.

---

## Architecture Overview

- **Frontend (`frontend/`)**: React 18, Vite, Bootstrap 5, React Router, Axios, Recharts, Lucide Icons.
- **Backend (`backend/`)**: Python 3.12, Flask REST API, SQLAlchemy, Alembic (`Flask-Migrate`), JWT (`PyJWT`), `bcrypt`, `Flask-Limiter`, Docker SDK for Python, `azure-storage-blob`, `APScheduler`.
- **Database**: PostgreSQL 16 (LabBox application database; distinct from student MySQL 8 lab containers).
- **Reverse Proxy**: Traefik v3 with WebSocket support, ForwardAuth session verification (`/api/traefik/verify-session`), and Let's Encrypt ACME TLS in production.
- **Lab Environments (`infrastructure/lab-images/`)**:
  - `labbox/python-lab:3.12` (Python 3.12 + pip + code-server)
  - `labbox/cpp-lab:latest` (GCC/G++ + Make + CMake + GDB + code-server)
  - `labbox/mysql-lab:8.0` (MySQL 8 server/client + code-server)
- **Monitoring (`infrastructure/monitoring/`)**: cAdvisor, Prometheus, and pre-provisioned Grafana dashboards.
- **Backup & Recovery (`infrastructure/scripts/`)**: SHA-256 verified volume archiving, AzCopy / Azure Blob Storage uploads, and safe non-destructive restoration.

---

## Quick Start (Local Development without Docker)

1. **Configure environment**
   ```bash
   cp .env.example .env
   ```

2. **Backend (Flask + SQLite dev fallback or PostgreSQL)**
   ```bash
   cd backend
   python -m venv .venv
   # Windows: .venv\Scripts\activate  |  Linux/macOS: source .venv/bin/activate
   pip install -r requirements.txt
   python run.py
   ```
   > To bootstrap an instructor account in development, set `INSTRUCTOR_ADMIN_EMAIL` and `INSTRUCTOR_ADMIN_PASSWORD` in `.env` before starting the backend. Public registration (`/api/auth/register`) only creates `student` accounts.

3. **Frontend (React + Vite)**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
   Open `http://localhost:5173`.

---

## Full Stack Deployment (Docker Compose)

On a host with Docker Engine and Docker Compose v2:

```bash
cp .env.example .env
# Edit .env with strong SECRET_KEY, JWT_SECRET_KEY, POSTGRES_PASSWORD, INSTRUCTOR_ADMIN_PASSWORD

./infrastructure/scripts/build_lab_images.sh
docker compose up -d --build
```

For Azure Ubuntu 24.04 VM production deployment with HTTPS and Let's Encrypt, see [DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md).

---

## Automated Testing

- **Backend unit & integration tests (`pytest`)**:
  ```bash
  cd backend
  python -m pytest -v --cov=app --cov-report=term-missing
  ```
- **Frontend component tests (`vitest`)**:
  ```bash
  cd frontend
  npm test
  ```
- **End-to-End browser tests (`playwright`)**:
  ```bash
  cd frontend
  npm run test:e2e
  ```
- **Security scans**:
  ```bash
  cd backend
  bandit -r app -ll
  pip-audit
  cd ../frontend
  npm audit --omit=dev
  ```

---

## Project Documentation

- [DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md) — Local & Microsoft Azure Ubuntu 24.04 VM deployment procedure
- [TEST_REPORT.md](./TEST_REPORT.md) — Executed backend, frontend, and Playwright E2E test results
- [SECURITY_AUDIT.md](./SECURITY_AUDIT.md) — Security review, dependency audit, and remediations
- [REGRESSION_REPORT.md](./REGRESSION_REPORT.md) — Final post-fix regression test cycle results
- [PROJECT_AUDIT.md](./PROJECT_AUDIT.md) — Complete technical, visual, and feature readiness matrix

# LabBox
