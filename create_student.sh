#!/bin/bash

STUDENT=$1
USERNAME=$2
PASSWORD=$3

echo
echo "Student Provisioning"
echo "--------------------"
echo "Namespace : $STUDENT"
echo "Username  : $USERNAME"
echo

# Check if namespace already exists
if kubectl get namespace "$STUDENT" >/dev/null 2>&1; then
    echo "✓ Namespace already exists."
else
    kubectl create namespace "$STUDENT"
    echo "✓ Namespace created."
fi

echo "Creating workpods..."

export NAMESPACE=$STUDENT
envsubst < manifests/workpod-template.yaml | kubectl apply -f -

echo "✓ Workpods created."

echo
echo "Adding user to database..."

sqlite3 portal/workpods.db <<EOF
INSERT INTO users (username, password, namespace)
VALUES ('$USERNAME', '$PASSWORD', '$STUDENT');
EOF

echo "✓ User added."
echo
echo "Provisioning complete!"
