#!/usr/bin/env bash
# Safe LabBox volume restoration script with SHA-256 checksum verification
set -euo pipefail

if [ "$#" -lt 2 ]; then
  echo "Usage: $0 <archive_path.tar.gz> <target_volume_name>"
  exit 1
fi

ARCHIVE_PATH="$1"
TARGET_VOLUME="$2"
ARCHIVE_DIR="$(cd "$(dirname "${ARCHIVE_PATH}")" && pwd)"
ARCHIVE_FILE="$(basename "${ARCHIVE_PATH}")"

if [ ! -f "${ARCHIVE_PATH}" ]; then
  echo "Error: Archive not found: ${ARCHIVE_PATH}"
  exit 1
fi

if [ -f "${ARCHIVE_PATH}.sha256" ]; then
  echo "[LabBox Restore] Verifying SHA-256 checksum..."
  (cd "${ARCHIVE_DIR}" && sha256sum -c "${ARCHIVE_FILE}.sha256")
fi

# Reject unsafe tar paths
if tar -tzf "${ARCHIVE_PATH}" | grep -E '(^/|^\.\./|/\.\./)' >/dev/null; then
  echo "Error: Archive contains unsafe path traversal entries. Aborting."
  exit 1
fi

docker volume create "${TARGET_VOLUME}" >/dev/null
docker run --rm \
  --cap-drop=ALL \
  --security-opt=no-new-privileges:true \
  -v "${TARGET_VOLUME}:/target:rw" \
  -v "${ARCHIVE_DIR}:/backup:ro" \
  alpine:3.20 \
  tar -xzf "/backup/${ARCHIVE_FILE}" -C /target

echo "[LabBox Restore] Successfully restored ${ARCHIVE_FILE} into volume ${TARGET_VOLUME}."

