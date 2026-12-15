#!/usr/bin/env bash
# Build the three allowlisted LabBox programming environment images
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

docker build -t labbox/python-lab:3.12 "${ROOT_DIR}/infrastructure/lab-images/python"
docker build -t labbox/cpp-lab:latest "${ROOT_DIR}/infrastructure/lab-images/cpp"
docker build -t labbox/mysql-lab:8.0 "${ROOT_DIR}/infrastructure/lab-images/mysql"

echo "Built all LabBox lab environment images."

