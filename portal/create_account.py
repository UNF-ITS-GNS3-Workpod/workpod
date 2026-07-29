import sqlite3
import subprocess
import os
from getpass import getpass

connection = sqlite3.connect("workpods.db")
connection.row_factory = sqlite3.Row
cursor = connection.cursor()

print("===================================")
print("      Create Workpod Account")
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

print()
print("Account Type")
print("1) Student")
print("2) Administrator")
print()

while True:

    choice = input("Select account type (1 or 2): ")

    if choice == "1":
        role = "student"
        break

    elif choice == "2":
        role = "admin"
        break

    print("Invalid selection.")

#
# ensure only students receive namespaces/workpods
#

if role == "student":

    namespace = None

    for i in range(1, 1000):

        candidate = f"student{i:03d}"

        #
        # check database
        #

        cursor.execute(
            """
            SELECT 1
            FROM users
            WHERE namespace = ?
            """,
            (candidate,),
        )

        exists_in_database = cursor.fetchone() is not None

        #
        # check Kubernetes
        #

        result = subprocess.run(
            [
                "kubectl",
                "get",
                "namespace",
                candidate,
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        exists_in_kubernetes = (result.returncode == 0)

        #
        # use first namespace free in BOTH places
        #

        if not exists_in_database and not exists_in_kubernetes:

            namespace = candidate
            break

    if namespace is None:

        raise Exception(
            "Maximum number of student namespaces (999) reached."
        )

else:

    namespace = None

#
# store account
#

cursor.execute(
    """
    INSERT INTO users
    (
        username,
        password,
        first_name,
        last_name,
        namespace,
        role
    )
    VALUES (?, ?, ?, ?, ?, ?)
    """,
    (
        username,
        password,
        first_name,
        last_name,
        namespace,
        role,
    ),
)

connection.commit()
connection.close()

#
# student provisioning
#

if role == "student":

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

    print("Deploying workpods...")

    os.environ["NAMESPACE"] = namespace

    subprocess.run(
        "envsubst < ../manifests/workpod-template.yaml | kubectl apply -f -",
        shell=True,
        check=True,
    )

    print()
    print("===================================")
    print(" Student account created!")
    print("===================================")
    print(f"Username : {username}")
    print(f"Name     : {first_name} {last_name}")
    print(f"Namespace: {namespace}")
    print("4 Workpods deployed successfully.")

else:

    print()
    print("===================================")
    print(" Administrator account created!")
    print("===================================")
    print(f"Username : {username}")
    print(f"Name     : {first_name} {last_name}")
    print("No namespace assigned.")
    print("No Workpods deployed.")
