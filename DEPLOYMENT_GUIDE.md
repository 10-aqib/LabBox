# LabBox Deployment Guide

This guide covers both **Local Development** and **Microsoft Azure Ubuntu 24.04 VM Production Deployment**.

---

## 1. Prerequisites

### Local Stack (Full Container Mode)
- Docker Engine 24+ and Docker Compose v2
- Git, Node.js 20/22+, Python 3.12+ (only required if running outside Docker)

### Azure Production VM
- Microsoft Azure Virtual Machine running **Ubuntu 24.04 LTS** (recommended: Standard_D4s_v3 or Standard_B4ms with 16 GB RAM and >= 64 GB OS disk)
- Azure Network Security Group (NSG) rules:
  - Allow inbound TCP `22` (SSH — restrict to instructor/admin IP range)
  - Allow inbound TCP `80` (HTTP — redirected to HTTPS by Traefik)
  - Allow inbound TCP `443` (HTTPS — Traefik + Let's Encrypt TLS)
  - **Deny** direct public access to ports `5000` (Flask), `5432` (PostgreSQL), `8080` (cAdvisor), `9090` (Prometheus), `2375/2376` (Docker API).
- DNS Records:
  - `A` record: `labbox.yourdomain.com` -> `<AZURE_VM_PUBLIC_IP>`
  - Wildcard `A` record: `*.labs.yourdomain.com` -> `<AZURE_VM_PUBLIC_IP>` (used by Traefik for per-session URLs like `https://python-u1-a1b2c3d4.labs.yourdomain.com`)
- Azure Storage Account + Blob Container (`labbox-backups`) with SAS token or Storage Connection String.

---

## 2. Local Development Setup

### Option A — Local Python + Vite (No Docker Daemon)
```bash
cp .env.example .env
cd backend
python -m venv .venv
# Activate .venv
pip install -r requirements.txt
flask db upgrade
python run.py
```
In a second terminal:
```bash
cd frontend
npm install
npm run dev
```
> Note: Without a running Docker Engine daemon, LabBox will operate all auth, portal, template management, and database workflows normally, while container start/backup operations truthfully report `Docker Engine is unavailable`.

### Option B — Full Docker Compose Stack (Local with Docker)
1. Copy `.env.example` to `.env` and populate secrets:
   - `SECRET_KEY` (32+ random characters)
   - `JWT_SECRET_KEY` (separate 32+ random characters)
   - `LAB_CODE_SERVER_PASSWORD_SECRET`
   - `POSTGRES_PASSWORD`
   - `INSTRUCTOR_ADMIN_EMAIL` / `INSTRUCTOR_ADMIN_PASSWORD`
2. Build the 3 lab environment images:
   ```bash
   chmod +x infrastructure/scripts/*.sh
   ./infrastructure/scripts/build_lab_images.sh
   ```
3. Start the entire stack:
   ```bash
   docker compose up -d --build
   ```
4. Run Alembic database migrations inside the backend container:
   ```bash
   docker compose exec backend flask db upgrade
   ```
5. Access:
   - Portal: `http://localhost`
   - Grafana: `http://localhost:3001`

---

## 3. Microsoft Azure Ubuntu 24.04 Production Deployment

1. **Provision VM & Install Prerequisites**:
   ```bash
   git clone <your-repo-url> /opt/labbox
   cd /opt/labbox
   chmod +x infrastructure/scripts/*.sh
   ./infrastructure/scripts/azure_vm_setup.sh
   ```
   Log out and back in so `docker` group membership takes effect.

2. **Install AzCopy (for Scheduled CLI Backups)**:
   ```bash
   curl -sSL https://aka.ms/downloadazcopy-v10-linux -o azcopy.tar.gz
   tar -xzf azcopy.tar.gz
   sudo cp azcopy_linux_amd64_*/azcopy /usr/local/bin/
   sudo chmod +x /usr/local/bin/azcopy
   rm -rf azcopy.tar.gz azcopy_linux_amd64_*
   ```

3. **Configure Production Environment Variables**:
   ```bash
   cp .env.example .env
   ```
   Set in `.env`:
   - `FLASK_ENV=production`
   - `LABBOX_DOMAIN=labbox.yourdomain.com`
   - `LAB_BASE_DOMAIN=labs.yourdomain.com`
   - `LAB_URL_SCHEME=https`
   - `ACME_EMAIL=devops@yourdomain.com`
   - `CORS_ORIGINS=https://labbox.yourdomain.com`
   - `AZURE_STORAGE_CONNECTION_STRING=<connection-string>` (or account name + SAS token)
   - Strong random values for `SECRET_KEY`, `JWT_SECRET_KEY`, `POSTGRES_PASSWORD`, `INSTRUCTOR_ADMIN_PASSWORD`.

4. **Build Lab Images & Launch Production Compose**:
   ```bash
   ./infrastructure/scripts/build_lab_images.sh
   docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
   docker compose exec backend flask db upgrade
   ```

5. **Schedule Automated Daily Backups & Idle Cleanup via Cron**:
   ```bash
   crontab -e
   ```
   Add:
   ```cron
   # Daily workspace snapshot & Azure Blob upload at 02:00 UTC
   0 2 * * * AZURE_BLOB_CONTAINER_URL="https://<account>.blob.core.windows.net/labbox-backups?<sas>" /opt/labbox/infrastructure/scripts/backup_volumes.sh >> /var/log/labbox-backup.log 2>&1

   # Safety idle-cleanup fallback every 5 minutes (APScheduler also runs inside backend)
   */5 * * * * /opt/labbox/infrastructure/scripts/idle_cleanup.sh >> /var/log/labbox-idle.log 2>&1
   ```

---

## 4. Verification Checklist After Deployment

1. `curl -fsS https://labbox.yourdomain.com/api/health` returns `{"status":"healthy","database":{"connected":true}}`.
2. `curl -fsS https://labbox.yourdomain.com/api/system/status` reports `docker.available: true`, `prometheus.available: true`, `cadvisor.available: true`, and `azure_backup.configured: true`.
3. Register a student account, start Python 3.12, C++, and MySQL 8 labs, verify `code-server` loads over HTTPS, save a file, stop & restart the lab, and verify the file persists.
4. Trigger a backup in the Instructor Backup & Recovery tab and verify the `.tar.gz` blob appears in Azure Blob Storage.

