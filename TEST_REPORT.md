# LabBox Automated Test Report

**Execution Date:** 2026-12-14  
**Environment:** Docker Desktop `29.9.1` (`Compose v5.6.0`), Windows 11, Python 3.12.13, Node.js v24.15.0, Playwright Chromium v1259  
**Live Compose Stack Verified (`http://localhost`):** Traefik v3.6, PostgreSQL 16 (`postgres:16-alpine`), Flask + Gunicorn (`labbox-backend`), React + Nginx (`labbox-frontend`), cAdvisor (`v0.51.0`), Prometheus (`v3.0.1`), Grafana (`11.4.0` at `http://localhost:3001`).

---

## 1. Summary

| Suite | Command | Total | Passed | Failed | Skipped | Notes |
|---|---|---:|---:|---:|---:|---|
| Backend (`pytest`) | `.\.venv\Scripts\python.exe -m pytest -v --cov=app --cov-report=term-missing` (`LABBOX_LIVE_URL=http://localhost`) | 22 | 22 | 0 | 0 | 70% statement coverage; includes live Docker, Traefik, Postgres 16, Prometheus/cAdvisor, and volume backup/restore E2E |
| Frontend (`vitest`) | `npm test` | 6 | 6 | 0 | 0 | 2 test files (`LandingAndAuth.test.jsx`, `Dashboards.test.jsx`) |
| End-to-End (`playwright`) | `npx playwright test` (`PLAYWRIGHT_BASE_URL=http://localhost`, `E2E_DOCKER_LIVE=true`) | 3 | 3 | 0 | 0 | Executed against live Compose stack including real Python 3.12 `code-server` container spin-up in Chromium |
| Production Build (`vite`) | `npm run build` | 1 | 1 | 0 | 0 | 2077 modules transformed cleanly |
| Compose Validation | `docker compose --env-file .env.example config --quiet` | 2 | 2 | 0 | 0 | `docker-compose.yml` & `docker-compose.prod.yml` |

---

## 2. Live Docker & Compose Verification Details (`tests/test_live_stack_e2e.py`)

Verified end-to-end against `http://localhost` (Traefik -> Flask -> PostgreSQL 16 -> Docker Engine `29.9.1`):
- **Python 3.12 (`labbox/python-lab:3.12`)**: Provisioned real container with `Privileged=False`, `CapDrop=["ALL"]`, `no-new-privileges:true`, CPU & memory limits, no Docker socket mount, no published host ports; verified Traefik HTTP routing to `code-server`; wrote and executed `/home/coder/workspace/persist_check.py`; stopped and restarted container and confirmed file persisted; deleted session with volume preserved.
- **C++ (`labbox/cpp-lab:latest`)**: Provisioned real container, verified hardening & Traefik `code-server` routing, compiled and executed `persist_check.cpp` with `g++`, verified binary persisted across stop/restart.
- **MySQL 8 (`labbox/mysql-lab:8.0`)**: Provisioned real container running `mysqld 8.0.46` + `code-server`, verified hardening & Traefik routing, created table & inserted row in `labdb`, verified data persisted across stop/restart.
- **Monitoring (`GET /api/instructor/monitoring` & Grafana)**: Confirmed `docker.available == true`, `prometheus.available == true`, `cadvisor.available == true`, and Grafana `11.4.0` `/api/health` (`database: ok`).
- **Backup & Restore (`POST /api/instructor/backups`, `/restore`)**: Created real `.tar.gz` volume snapshot via `alpine:3.20` using shared `labbox_backup_staging` volume, verified SHA-256 checksum & size, restored cleanly to a new Docker volume, and verified `persist_check.py` inside the restored volume.

---

## 3. Remaining External Dependencies

- **Azure Cloud Deployment & Azure Blob Storage Upload**: Requires Microsoft Azure Ubuntu 24.04 VM, public DNS (`*.labs.<domain>`), and `AZURE_STORAGE_CONNECTION_STRING` / SAS token. See [DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md).
