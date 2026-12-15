# LabBox Regression Testing Report

**Regression Cycle Date:** 2026-12-14 (Final post-fix live Docker Compose verification)  
**Fixes Validated in Final Regression:**
- `docker-compose.yml`: Fixed network names (`name: labbox_proxy_net`, `labbox_internal_net`, `labbox_monitoring_net`, `labbox_backup_staging`), `env_file` `required: false`, `LABBOX_AUTO_CREATE_TABLES: "false"`, upgraded Traefik to `v3.6` for Docker 29 API compatibility, and attached `backend` to `labbox_monitoring_net`.
- `backend/Dockerfile` & `app/__init__.py`: Added `flask seed-defaults` CLI command, prevented `create_app("testing")` from loading `.env`, and ensured Alembic runs `flask db upgrade` cleanly against PostgreSQL 16.
- `app/services/backup_service.py` & `app/config/settings.py`: Added `BACKUP_STAGING_VOLUME_NAME` so ephemeral `alpine:3.20` backup/restore helper containers share the `labbox_backup_staging` Docker volume with `labbox-backend`.
- `infrastructure/lab-images/mysql/Dockerfile` & `entrypoint.sh`: Switched to Oracle MySQL 8.0 (`RPM-GPG-KEY-mysql-2025`), fixed `/var/log/mysql` permissions for non-root `coder`, initialized MySQL asynchronously, and moved `database=` under `[mysql]` in `/home/coder/.my.cnf`.
- `frontend/e2e/labbox.spec.js`: Added live Docker browser IDE launch/stop check (`E2E_DOCKER_LIVE=true`) and refined stopped-container locator.

---

## 1. Final Post-Edit Regression Matrix

| Check | Result |
|---|---|
| Backend `pytest` (`python -m pytest -v --cov=app --cov-report=term-missing` with `LABBOX_LIVE_URL=http://localhost`) | **22 passed, 0 failed, 0 skipped** (70% coverage) |
| Frontend `vitest` (`npm test`) | **6 passed** (2 files) |
| Frontend `vite build` (`npm run build`) | **PASS** (2077 modules transformed) |
| Playwright E2E (`npx playwright test` against `http://localhost` with `E2E_DOCKER_LIVE=true`) | **3 passed** (21.8s) |
| `bandit -r app -ll` | **0 issues** (0 Medium, 0 High) |
| `pip-audit` | **No known vulnerabilities found** |
| `npm audit --omit=dev` | **0 vulnerabilities** |
