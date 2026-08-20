#!/bin/bash

set -e

IP=$(ip -4 addr show enp4s0f0 | awk '/inet / {print $2}' | cut -d/ -f1)

if [ -z "$IP" ]; then
    echo "Could not determine host IP."
    exit 1
fi

echo "Current UNF IP: $IP"

kubectl -n default set env deployment/workpod-management-portal \
    GNS3_BROWSER_URL="http://${IP}:3080"

echo "Updated GNS3_BROWSER_URL to http://${IP}:3080"
