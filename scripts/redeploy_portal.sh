#!/bin/bash

set -e

PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"

echo ""
echo "========================================"
echo " Redeploying Workpod Management Portal"
echo "========================================"
echo ""

cd "$PROJECT_ROOT"

docker build \
    -f portal/Dockerfile \
    -t workpod-management-portal:v1.0 \
    .

kind load docker-image workpod-management-portal:v1.0

kubectl rollout restart deployment/workpod-management-portal

echo ""
echo "Deployment restarted!"
echo ""
echo "Run:"
echo "./scripts/start_portal.sh"
