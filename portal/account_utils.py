import sqlite3
import subprocess
import os


def get_connection():

    connection = sqlite3.connect("workpods.db")
    connection.row_factory = sqlite3.Row

    return connection


def get_next_namespace():

    connection = get_connection()
    cursor = connection.cursor()

    for i in range(1, 1000):

        candidate = f"student{i:03d}"

        #
        # Check database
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
        # Check Kubernetes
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

        if not exists_in_database and not exists_in_kubernetes:

            connection.close()

            return candidate

    connection.close()

    raise Exception(
        "Maximum number of student namespaces (999) reached."
    )


def create_student(
    username,
    password,
    first_name,
    last_name,
):

    namespace = get_next_namespace()

    connection = get_connection()

    cursor = connection.cursor()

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
            "student",
        ),
    )

    connection.commit()
    connection.close()

    #
    # Create namespace
    #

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
    # Deploy workpods
    #

    os.environ["NAMESPACE"] = namespace

    subprocess.run(
        "envsubst < /app/manifests/workpod-template.yaml | kubectl apply -f -",
        shell=True,
        check=True,
    )

    return namespace


def create_admin(
    username,
    password,
    first_name,
    last_name,
):

    connection = get_connection()

    cursor = connection.cursor()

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
            None,
            "admin",
        ),
    )

    connection.commit()
    connection.close()
