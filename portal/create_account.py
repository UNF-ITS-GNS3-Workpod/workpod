import sqlite3
import subprocess
import os
from getpass import getpass

connection = sqlite3.connect("workpods.db")
connection.row_factory = sqlite3.Row
cursor = connection.cursor()

print("===================================")
print(" Create Workpod Student Account")
print("===================================")
print()

#
# get UNIQUE username
#

while True:

    username = input("Username: ").strip()

    cursor.execute(
        """
        SELECT 1
        FROM users
        WHERE username = ?
        """,
        (username,),
    )

    if cursor.fetchone():

        print()
        print("Username already exists.")
        print("Please choose another username.\n")

    else:

        break

password = getpass("Password: ")
first_name = input("First name: ").strip()
last_name = input("Last name: ").strip()

#
# automatically determine next namespace
#

cursor.execute(
    """
    SELECT MAX(CAST(SUBSTR(namespace, 8) AS INTEGER))
    FROM users
    """
)

result = cursor.fetchone()[0]

if result is None:

    next_number = 1

else:

    next_number = result + 1

namespace = f"student{next_number:03d}"

#
# store account in database
#

cursor.execute(
    """
    INSERT INTO users
    (username, password, first_name, last_name, namespace)
    VALUES (?, ?, ?, ?, ?)
    """,
    (
        username,
        password,
        first_name,
        last_name,
        namespace,
    ),
)

connection.commit()
connection.close()

#
# create Kubernetes namespace
#

print(f"\nCreating namespace {namespace}...")

subprocess.run(
    [
        "kubectl",
        "create",
        "namespace",
        namespace,
    ],
    check=True,
)

#
# deploy workpods
#

print("Deploying workpods...")

os.environ["NAMESPACE"] = namespace

subprocess.run(
    "envsubst < ../manifests/workpod-template.yaml | kubectl apply -f -",
    shell=True,
    check=True,
)

print()
print("===================================")
print(" Account created successfully!")
print("===================================")
print(f"Username : {username}")
print(f"Name     : {first_name} {last_name}")
print(f"Namespace: {namespace}")
print("4 Workpods deployed successfully.")
