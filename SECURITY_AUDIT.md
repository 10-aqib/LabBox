# LabBox Security Audit Report

**Audit Date:** 2026-12-14  
**Tools Executed:** `bandit -r app -ll`, `pip-audit`, `npm audit --omit=dev`, plus custom security test suite (`tests/test_security_and_isolation.py`).

---

## 1. Automated Scan Results (Final Post-Fix State)

| Tool | Scope | Initial Findings | Remediations Applied | Final Result |
|---|---|---|---|---|
| `bandit -r app -ll` | `backend/app` (2,915 LOC) | 1 Medium (`B108` on `tmpfs={"/tmp": ...}`) | Verified `tmpfs` is an isolated container mount with `nosuid`, annotated `# nosec B108` | **0 High, 0 Medium** |
| `pip-audit` | Python `.venv` (73 packages) | 31 CVEs across 8 packages (`flask`, `flask-cors`, `pyjwt`, `werkzeug`, `requests`, `marshmallow`, `python-dotenv`, `pytest`) | Upgraded all 8 packages in `backend/requirements.txt` and reinstalled | **No known vulnerabilities found** |
| `npm audit --omit=dev` | Production JS dependencies | 2 vulnerabilities (`react-router` / `react-router-dom` high-severity CVEs) | Upgraded `react-router-dom` to `^7.x` latest | **0 vulnerabilities** |

---

## 2. Security Controls Review

1. **Authentication & Session Management**:
   - Passwords hashed with `bcrypt` (`rounds=12`). Minimum complexity enforced via Marshmallow (`8-128` chars, upper + lower + digit).
   - Login and registration rate-limited (`10 per minute` via `Flask-Limiter`).
   - Logout revokes JWT `jti` values in `token_blocklist` (`TokenBlocklist` model).
   - Production startup (`ProductionConfig.validate()`) refuses weak/default `SECRET_KEY`, `JWT_SECRET_KEY`, or missing `DATABASE_URL`.
2. **Role-Based Access Control & Privilege Escalation Prevention**:
   - Public `POST /api/auth/register` strictly rejects `"role": "instructor"` (`403 FORBIDDEN_ROLE`) and always assigns `"student"`.
   - `@require_role(...)` checks the live database `User.role` rather than trusting client-selected portal tabs or unverified claims.
3. **IDOR & Cross-Student Isolation**:
   - All `/api/student/labs/<id>*` routes enforce `session.user_id == g.current_user.id`.
   - Traefik ForwardAuth (`/api/traefik/verify-session`) validates the caller's JWT against the target `session_slug` owner before proxying to `code-server`.
4. **Docker Container Hardening**:
   - `privileged=False`, `cap_drop=["ALL"]`, `security_opt=["no-new-privileges:true"]`, `pids_limit=256`.
   - Strict CPU (`nano_cpus`) and memory (`mem_limit`, `memswap_limit`) quotas.
   - Student containers never mount `/var/run/docker.sock` and never publish host ports directly.
   - Isolated Docker bridge `labbox_labs_net` disables inter-container communication (`enable_icc=false`).
   - Template images are validated against `ALLOWED_IMAGE_ALLOWLIST` in `app/config/settings.py`.
5. **Backup & Restore Integrity**:
   - Restores require explicit `confirm_overwrite=true`, default to non-destructive `new_volume`, verify SHA-256 checksums before extraction, and reject tar archives containing `/` or `..` (Zip Slip prevention).
6. **HTTP Security Headers**:
   - Flask and Nginx inject `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, and `Referrer-Policy: strict-origin-when-cross-origin`.

---

## 3. Remaining Production Hardening Prerequisites

- Configure real `SECRET_KEY`, `JWT_SECRET_KEY`, `LAB_CODE_SERVER_PASSWORD_SECRET`, and `POSTGRES_PASSWORD` in `.env` on the Azure VM.
- Restrict Azure NSG inbound ports to `22` (admin IP only), `80`, and `443` with TLS (`docker-compose.prod.yml` + Let's Encrypt).

