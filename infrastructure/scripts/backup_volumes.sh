#!/usr/bin/env bash
# Automated LabBox persistent volume backup to Azure Blob Storage via AzCopy
set -euo pipefail

STAGING_DIR="${BACKUP_LOCAL_STAGING_DIR:-/var/backups/labbox}"
CONTAINER_URL="${AZURE_BLOB_CONTAINER_URL:-}"
RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-30}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"

mkdir -p "${STAGING_DIR}"

VOLUMES=$(docker volume ls --filter "label=labbox.managed=true" --format "{{.Name}}")
if [ -z "${VOLUMES}" ]; then
  echo "[LabBox Backup] No managed lab volumes found."
  exit 0
fi

for VOL in ${VOLUMES}; do
  ARCHIVE="${VOL}_${TIMESTAMP}.tar.gz"
  TARGET="${STAGING_DIR}/${ARCHIVE}"
  echo "[LabBox Backup] Archiving volume ${VOL} -> ${TARGET}"
  docker run --rm \
    --cap-drop=ALL \
    --security-opt=no-new-privileges:true \
    -v "${VOL}:/source:ro" \
    -v "${STAGING_DIR}:/backup:rw" \
    alpine:3.20 \
    tar -czf "/backup/${ARCHIVE}" -C /source .

  sha256sum "${TARGET}" > "${TARGET}.sha256"

  if [ -n "${CONTAINER_URL}" ] && command -v azcopy >/dev/null 2>&1; then
    echo "[LabBox Backup] Uploading ${ARCHIVE} to Azure Blob Storage..."
    azcopy copy "${TARGET}" "${CONTAINER_URL}" --overwrite=true
    azcopy copy "${TARGET}.sha256" "${CONTAINER_URL}" --overwrite=true
  else
    echo "[LabBox Backup] AZURE_BLOB_CONTAINER_URL or azcopy not set; retained locally."
  fi
done

find "${STAGING_DIR}" -type f -name "*.tar.gz*" -mtime "+${RETENTION_DAYS}" -delete
echo "[LabBox Backup] Completed at $(date -u +%Y-%m-%dT%H:%M:%SZ)"

