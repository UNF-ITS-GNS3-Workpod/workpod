#!/bin/bash

STUDENT=$1
USERNAME=$2
PASSWORD=$3

# validation args
if [ $# -ne 3 ]; then
    echo "Usage:"
    echo "./create_student.sh <namespace> <username> <password>"
    exit 1
fi

# ensure username doesn't exist already
EXISTS=$(sqlite3 portal/workpods.db \
"SELECT COUNT(*) FROM users WHERE username='$USERNAME';")

if [ "$EXISTS" -gt 0 ]; then
    echo
    echo "✗ Username '$USERNAME' already exists."
    echo "Provisioning cancelled."
    exit 1
fi

# ensure namespace doesn't exist already
if kubectl get namespace "$STUDENT" >/dev/null 2>&1; then
    echo
    echo "✗ Namespace '$STUDENT' already exists."
    echo "Provisioning cancelled."
    exit 1
fi

# printing provisioning info
echo
echo "Student Provisioning"
echo "--------------------"
echo "Date      : $(date '+%Y-%m-%d %H:%M:%S')"
echo "Namespace : $STUDENT"
echo "Username  : $USERNAME"
echo

# namespace creation
echo "Creating namespace..."
kubectl create namespace "$STUDENT"

# workpod creation
echo "Creating workpods..."
export NAMESPACE=$STUDENT
envsubst < manifests/workpod-template.yaml | kubectl apply -f -

echo
echo "Waiting for workpods to become ready..."

for POD in vm1 vm2 vm3 vm4
do
    kubectl wait \
        --for=condition=Ready \
        pod/$POD \
        -n "$STUDENT" \
        --timeout=60s > /dev/null

    echo "✓ $POD Ready"
done

# add user to database
echo
echo "Adding user to database..."

sqlite3 portal/workpods.db <<EOF
INSERT INTO users (username, password, namespace)
VALUES ('$USERNAME', '$PASSWORD', '$STUDENT');
EOF

echo "✓ User added."

echo
echo "================================="
echo "Student successfully provisioned!"
echo "================================="
