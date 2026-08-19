#!/bin/bash

echo ""
echo "========================================"
echo " Starting Workpod Management Portal"
echo "========================================"
echo ""

echo "Checking deployment..."

kubectl get deployment workpod-management-portal

echo ""
echo "Opening localhost:5000..."
echo ""

kubectl port-forward service/workpod-management-portal 5000:5000
