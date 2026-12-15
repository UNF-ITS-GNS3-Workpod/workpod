import sqlite3
import subprocess
import os
import requests
import ipaddress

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
        try:
            return response.json()
        except ValueError:
            return response.text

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


def allocate_student_subnet(username, gns3_project_id):
    """
    Allocate and save the next unused /29 subnet.
    Each subnet provides four VM addresses.
    """

    connection = get_connection()
    cursor = connection.cursor()

    try:
        # Prevent two simultaneous registrations from choosing
        # the same subnet.
        cursor.execute("BEGIN IMMEDIATE")

        used_subnets = {
            row["subnet_cidr"]
            for row in cursor.execute(
                "SELECT subnet_cidr FROM student_networks"
            ).fetchall()
        }

        address_pool = ipaddress.ip_network("10.200.0.0/16")

        selected_subnet = None

        for subnet in address_pool.subnets(new_prefix=29):
            if str(subnet) not in used_subnets:
                selected_subnet = subnet
                break

        if selected_subnet is None:
            raise Exception("No available student subnets remain.")

        subnet_cidr = str(selected_subnet)

        cursor.execute(
            """
            INSERT INTO student_networks
            (username, gns3_project_id, subnet_cidr)
            VALUES (?, ?, ?)
            """,
            (username, gns3_project_id, subnet_cidr),
        )

        # Assign the first four usable addresses to VM1–VM4.
        addresses = list(selected_subnet.hosts())

        assignments = {
            "VM1": str(addresses[0]),
            "VM2": str(addresses[1]),
            "VM3": str(addresses[2]),
            "VM4": str(addresses[3]),
        }

        connection.commit()

        return subnet_cidr, assignments

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def configure_gns3_student_network(
    username,
    gns3_project_id,
    subnet_cidr,
    assignments,
):
    """
    Configure VM1–VM4 with their assigned static IP addresses.
    Save the node IDs and IP assignments in SQLite.
    """

    project_open = False

    try:
        # The project must be open before its files can be modified.
        gns3_request(
            "POST",
            f"/v2/projects/{gns3_project_id}/open",
        )

        project_open = True

        # Find the duplicated project's actual node IDs.
        nodes = gns3_request(
            "GET",
            f"/v2/projects/{gns3_project_id}/nodes",
        )

        nodes_by_name = {
            node["name"]: node
            for node in nodes
        }

        connection = get_connection()
        cursor = connection.cursor()

        try:
            # Verify all four VMs exist before configuring anything.
            for vm_name in assignments:
                if vm_name not in nodes_by_name:
                    raise Exception(
                        f"{vm_name} was not found in GNS3 project."
                    )

            # Configure each VM before starting it.
            for vm_name, ip_address in assignments.items():

                node_id = nodes_by_name[vm_name]["node_id"]

                config = (
                    "auto eth0\n"
                    "iface eth0 inet static\n"
                    f"    address {ip_address}\n"
                    "    netmask 255.255.255.248\n"
                )

                gns3_request(
                    "POST",
                    (
                        f"/v2/projects/{gns3_project_id}"
                        f"/nodes/{node_id}"
                        "/files/etc/network/interfaces"
                    ),
                    data=config,
                    headers={
                        "Content-Type": "text/plain"
                    },
                )

                print(
                    f"Configured {vm_name}: {ip_address}"
                )

            # Save assignments only after all four configurations succeed.
            for vm_name, ip_address in assignments.items():

                node_id = nodes_by_name[vm_name]["node_id"]

                cursor.execute(
                    """
                    INSERT INTO student_vms
                    (
                        username,
                        gns3_project_id,
                        vm_name,
                        node_id,
                        ip_address
                    )
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        username,
                        gns3_project_id,
                        vm_name,
                        node_id,
                        ip_address,
                    ),
                )

            connection.commit()

            print(
                f"Saved {username}'s network: {subnet_cidr}"
            )

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()

    finally:
        # Leave the project closed; do not start its VMs.
        if project_open:
            try:
                gns3_request(
                    "POST",
                    f"/v2/projects/{gns3_project_id}/close",
                )
            except Exception as e:
                print(
                    f"Warning: Could not close GNS3 project: {e}"
                )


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
    gns3_project_id = None
    namespace_created = False

    try:
        #
        # 1. Create the student's GNS3 project
        #

        gns3_project_id = create_gns3_student_project(
            username
        )

        #
        # 2. Allocate a unique subnet
        #

        subnet_cidr, assignments = allocate_student_subnet(
            username,
            gns3_project_id,
        )

        print(
            f"Allocated {subnet_cidr} to {username}"
        )

        #
        # 3. Configure the four GNS3 VMs
        #

        configure_gns3_student_network(
            username,
            gns3_project_id,
            subnet_cidr,
            assignments,
        )

        #
        # 4. Save the student account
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
        # 5. Create the Kubernetes namespace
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

        namespace_created = True

        #
        # 6. Deploy the student's Workpod
        #

        os.environ["NAMESPACE"] = namespace

        subprocess.run(
            "envsubst < /app/manifests/workpod-template.yaml | kubectl apply -f -",
            shell=True,
            check=True,
        )

        print(
            f"Successfully created student {username}"
        )

        print(f"Namespace: {namespace}")
        print(f"GNS3 project: {gns3_project_id}")
        print(f"Subnet: {subnet_cidr}")

        for vm_name, ip_address in assignments.items():
            print(f"{vm_name}: {ip_address}")

        return namespace

    except Exception:
        #
        # Clean up partially created resources if provisioning fails.
        #

        print(
            f"Student creation failed for {username}. "
            "Attempting cleanup..."
        )

        if namespace_created:
            try:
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
            except Exception as cleanup_error:
                print(
                    f"Namespace cleanup failed: {cleanup_error}"
                )

        if gns3_project_id:
            try:
                gns3_request(
                    "DELETE",
                    f"/v2/projects/{gns3_project_id}",
                )
            except Exception as cleanup_error:
                print(
                    f"GNS3 cleanup failed: {cleanup_error}"
                )

        connection = get_connection()

        cursor = connection.cursor()

        cursor.execute(
            "DELETE FROM student_vms WHERE username = ?",
            (username,),
        )

        cursor.execute(
            "DELETE FROM student_networks WHERE username = ?",
            (username,),
        )

        cursor.execute(
            "DELETE FROM users WHERE username = ?",
            (username,),
        )

        connection.commit()
        connection.close()

        raise


def delete_student(username):
    connection = get_connection()
    cursor = connection.cursor()

    try:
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
            raise Exception("Student account not found.")

        namespace = student["namespace"]
        gns3_project_id = student["gns3_project_id"]

        # Delete the student's GNS3 project.
        if gns3_project_id:
            try:
                gns3_request(
                    "DELETE",
                    f"/v2/projects/{gns3_project_id}"
                )
            except requests.HTTPError as e:
                # If the project is already gone, continue cleanup.
                if e.response is None or e.response.status_code != 404:
                    raise

        # Delete the student's Kubernetes namespace.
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

        # Delete persistent VM IP assignments.
        cursor.execute(
            "DELETE FROM student_vms WHERE username = ?",
            (username,),
        )

        # Release the student's allocated subnet.
        cursor.execute(
            "DELETE FROM student_networks WHERE username = ?",
            (username,),
        )

        # Delete the student account.
        cursor.execute(
            """
            DELETE FROM users
            WHERE username = ?
              AND role = 'student'
            """,
            (username,),
        )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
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
