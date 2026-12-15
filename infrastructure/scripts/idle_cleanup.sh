#!/usr/bin/env bash
# Trigger LabBox backend idle cleanup service (intended for cron or systemd timer)
set -euo pipefail

BACKEND_CONTAINER="${LABBOX_BACKEND_CONTAINER:-labbox-backend}"
docker exec "${BACKEND_CONTAINER}" python -c \
  "from app import create_app; from app.services.idle_cleanup_service import cleanup_idle_sessions; app = create_app(); app.app_context().push(); print(cleanup_idle_sessions())"

