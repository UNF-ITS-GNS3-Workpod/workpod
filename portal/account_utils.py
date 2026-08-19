import sqlite3
import subprocess
import os
import requests

GNS3_URL = os.environ.get(
    "GNS3_URL",
    "http://host.docker.internal:3080"
)

GNS3_USERNAME = os.environ.get(
    "GNS3_USERNAME",
    "admin"
)

GNS3_PASSWORD = os.environ.get(
    "GNS3_PASSWORD"
)

GNS3_TEMPLATE_PROJECT_ID = os.environ.get(
    "GNS3_TEMPLATE_PROJECT_ID",
    "257dfd9a-eca1-4a3a-8094-b6dc81c87c7e"
)

def gns3_request(method, endpoint, **kwargs):

    if not GNS3_PASSWORD:
        raise Exception(
            "GNS3_PASSWORD environment variable is not configured."
        )

    response = requests.request(
        method,
        f"{GNS3_URL}{endpoint}",
        auth=(GNS3_USERNAME, GNS3_PASSWORD),
        timeout=10,
        **kwargs
    )

    response.raise_for_status()

    if response.content:
        return response.json()

    return None

def create_gns3_student_project(username):

    project_name = f"StudentWorkpod-{username}"

    result = gns3_request(
        "POST",
        f"/v2/projects/{GNS3_TEMPLATE_PROJECT_ID}/duplicate",
        json={
            "name": project_name,
            "auto_close": False,
            "auto_open": False,
            "auto_start": False,
            "reset_mac_addresses": True,
        },
    )

    return result["project_id"]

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

    #
    # gns3 project creation
    #

    gns3_project_id = create_gns3_student_project(
        username
    )

    #
    # save student
    #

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
            role,
            gns3_project_id
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            username,
            password,
            first_name,
            last_name,
            namespace,
            "student",
            gns3_project_id,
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

def delete_student(username):
    connection = get_connection()
    cursor = connection.cursor()

    student = cursor.execute(
        """
        SELECT namespace, gns3_project_id
        FROM users
        WHERE username = ?
          AND role = 'student'
        """,
        (username,),
    ).fetchone()

    if student is None:
        connection.close()
        raise Exception("Student account not found.")

    namespace = student["namespace"]
    gns3_project_id = student["gns3_project_id"]

    #
    # Delete GNS3 project
    #

    if gns3_project_id:

        try:

            gns3_request(
                "DELETE",
                f"/v2/projects/{gns3_project_id}"
            )

        except requests.HTTPError as e:

            # If the project is already gone, continue cleanup.
            if e.response is None or e.response.status_code != 404:
                connection.close()
                raise

    #
    # Delete Kubernetes namespace
    #

    if namespace:

        subprocess.run(
            [
                "kubectl",
                "delete",
                "namespace",
                namespace,
                "--ignore-not-found",
            ],
            check=True,
        )

    #
    # Delete database record
    #

    cursor.execute(
        """
        DELETE FROM users
        WHERE username = ?
          AND role = 'student'
        """,
        (username,),
    )

    connection.commit()
    connection.close()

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
