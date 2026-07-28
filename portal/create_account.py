import sqlite3
from getpass import getpass
import subprocess
import os
import shutil

connection = sqlite3.connect("workpods.db")
connection.row_factory = sqlite3.Row
cursor = connection.cursor()

print("===================================")
print(" Create Workpod Student Account")
print("===================================")
print()

username = input("Username: ")
password = getpass("Password: ")
first_name = input("First name: ")
last_name = input("Last name: ")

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
# create namespace
#

print()
print(f"Creating namespace {namespace}...")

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
# create student manifest
#

manifest_path = f"{namespace}-workpod.yaml"

shutil.copy(
    "../manifests/student001-workpod.yaml",
    manifest_path,
)

with open(manifest_path, "r") as file:

    contents = file.read()

contents = contents.replace(
    "student001",
    namespace,
)

with open(manifest_path, "w") as file:

    file.write(contents)

#
# deploy pods
#

print("Deploying workpods...")

subprocess.run(
    [
        "kubectl",
        "apply",
        "-f",
        manifest_path,
    ],
    check=True,
)

os.remove(manifest_path)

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

print()
print(f"Account '{username}' created successfully.")
print(f"Assigned namespace: {namespace}")
