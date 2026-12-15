from account_utils import create_student, delete_student
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    jsonify,
    Response,
)
from flask_sock import Sock
from terminal import TerminalManager
from pathlib import Path

import threading
import time
from database import get_connection
import subprocess
import json
import os
import requests
import base64
import websocket

app = Flask(__name__, static_url_path="/portal-static",)
app.secret_key = "change-this-later-dani"
sock = Sock(app)

#
# gns3 config
#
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


def gns3_request(method, endpoint, **kwargs):

    if not GNS3_PASSWORD:

        raise Exception(
            "GNS3_PASSWORD environment variable is not configured."
        )

    url = f"{GNS3_URL}{endpoint}"

    response = requests.request(
        method,
        url,
        auth=(GNS3_USERNAME, GNS3_PASSWORD),
        timeout=10,
        **kwargs
    )

    response.raise_for_status()

    if response.content:

        return response.json()

    return None

def gns3_proxy_request(path):
    """
    Proxy an HTTP request from the student's browser to the private GNS3 server.
    """

    if not session.get("logged_in"):
        return Response("Unauthorized", status=401)

    if not session.get("gns3_authorized"):
        return Response("GNS3 authorization required", status=403)

    if session.get("gns3_authorized_user") != session.get("username"):
        return Response("Forbidden", status=403)

    connection = get_connection()

    student = connection.execute(
        """
        SELECT gns3_project_id
        FROM users
        WHERE username = ?
        """,
        (session["username"],),
    ).fetchone()

    connection.close()

    if not student or not student["gns3_project_id"]:
        return Response("No GNS3 project assigned", status=404)

    project_id = student["gns3_project_id"]

    # prevent a student from requesting another student's project.
    if f"/project/{project_id}" not in f"/{path}":
        if "/project/" in f"/{path}":
            return Response("Forbidden", status=403)

    target_url = f"{GNS3_URL}/{path}"

    try:
        upstream = requests.request(
            method=request.method,
            url=target_url,
            headers={
                key: value
                for key, value in request.headers
                if key.lower() not in {
                    "host",
                    "content-length",
                }
            },
            data=request.get_data(),
            params=request.args,
            auth=(GNS3_USERNAME, GNS3_PASSWORD),
            allow_redirects=False,
            timeout=30,
        )

    except requests.RequestException as error:
        print("GNS3 proxy error:", error)
        return Response(
            "Unable to reach GNS3.",
            status=502,
        )

    excluded_headers = {
        "content-encoding",
        "content-length",
        "transfer-encoding",
        "connection",
    }

    response_headers = [
        (key, value)
        for key, value in upstream.headers.items()
        if key.lower() not in excluded_headers
    ]

    return Response(
        upstream.content,
        status=upstream.status_code,
        headers=response_headers,
    )

def get_gns3_projects():

    return gns3_request(
        "GET",
        "/v2/projects"
    )


def get_gns3_project(project_id):

    return gns3_request(
        "GET",
        f"/v2/projects/{project_id}"
    )


def get_gns3_project_nodes(project_id):

    return gns3_request(
        "GET",
        f"/v2/projects/{project_id}/nodes"
    )

def get_student_pods(namespace):

    result = subprocess.run(
        [
            "kubectl",
            "get",
            "pods",
            "-n",
            namespace,
            "-o",
            "json",
        ],
        capture_output=True,
        text=True,
    )

    if result.returncode != 0:
        return []

    data = json.loads(result.stdout)

    pods = []

    for item in data["items"]:

        pods.append(
            {
                "name": item["metadata"]["name"],
                "status": item["status"]["phase"],
            }
        )

    return pods

def start_vm(namespace, vm):
    template_path = (
        Path(__file__).resolve().parent
        / "manifests"
        / "single-vm-template.yaml"
    )

    if not template_path.is_file():
        raise FileNotFoundError(
            f"VM template not found: {template_path}"
        )

    env = os.environ.copy()
    env["NAMESPACE"] = namespace
    env["VM"] = vm

    with template_path.open("r") as template:
        subprocess.run(
            [
                "sh",
                "-c",
                "envsubst '$NAMESPACE $VM' | kubectl apply -f -",
            ],
            stdin=template,
            env=env,
            check=True,
            text=True,
        )

def stop_vm(namespace, vm):
    subprocess.run(
        ["kubectl", "get", "pod", vm, "-n", namespace],
        check=True,
        capture_output=True,
        text=True,
    )

    subprocess.run(
        [
            "kubectl", "exec", "-n", namespace, vm,
            "--", "sh", "-c", "kill -STOP -1",
        ],
        check=True,
    )

    subprocess.run(
        [
            "kubectl", "annotate", "pod", vm,
            "-n", namespace,
            "workpods.unf.edu/vm-state=stopped",
            "--overwrite",
        ],
        check=True,
    )


def reset_vm(namespace, vm):
    subprocess.run(
        [
            "kubectl", "delete", "pod", vm,
            "-n", namespace,
            "--ignore-not-found",
            "--wait=true",
        ],
        check=True,
    )

    start_vm(namespace, vm)


def destroy_vm(namespace, vm):
    subprocess.run(
        [
            "kubectl", "delete", "pod", vm,
            "-n", namespace,
            "--ignore-not-found",
            "--wait=true",
        ],
        check=True,
    )

@app.post("/admin/create_student")
def admin_create_student():

    if session.get("role") != "admin":
        return "",403

    try:

        data = request.get_json()

        namespace = create_student(

            data["username"],
            data["password"],
            data["first_name"],
            data["last_name"],

        )

        return jsonify(

            success=True,
            namespace=namespace,

        )

    except Exception as e:

        return jsonify(

            success=False,
            error=str(e),

        ),400

@app.post("/admin/delete_student")
def admin_delete_student():

    if session.get("role") != "admin":
        return "", 403

    try:

        data = request.get_json()

        username = data["username"]

        delete_student(username)

        return jsonify(
            success=True
        )

    except Exception as e:

        return jsonify(
            success=False,
            error=str(e)
        ), 400

def get_all_student_status():

    connection = get_connection()

    students = connection.execute(
        """
        SELECT
            first_name,
            last_name,
            username,
            namespace
        FROM users
        WHERE role = 'student'
        ORDER BY namespace ASC
        """
    ).fetchall()

    connection.close()

    results = []

    for student in students:

        pods = get_student_pods(student["namespace"])

        results.append(
            {
                "first_name": student["first_name"],
                "last_name": student["last_name"],
                "username": student["username"],
                "namespace": student["namespace"],
                "pods": pods,
            }
        )

    return results

@app.route("/")
def login():
    if session.get("logged_in"):
        return redirect(url_for("dashboard"))

    error = request.args.get("error")

    return render_template(
        "login.html",
        error=error
    )

@app.route("/signin", methods=["POST"])
def signin():

    username = request.form["username"]
    password = request.form["password"]

    connection = get_connection()

    user = connection.execute(
    """
    SELECT *
    FROM users
    WHERE username = ?
    AND password = ?
    """,
    (username, password)
    ).fetchone()


    connection.close()

    if user:
        session["logged_in"] = True
        session["username"] = user["username"]
        session["first_name"] = user["first_name"]
        session["last_name"] = user["last_name"]
        session["role"] = user["role"]
        session["namespace"] = user["namespace"]

        if user["role"] == "admin":
            return redirect(url_for("admin_dashboard"))

        return redirect(url_for("dashboard"))

    return redirect(url_for("login", error=1))

@app.route("/logout")
def logout():
    session.clear()

    return redirect(url_for("login"))

@app.route("/dashboard")
def dashboard():
    pods = get_student_pods(session["namespace"])

    print(pods)

    return render_template(
        "index.html",
        first_name=session["first_name"],
        last_name=session["last_name"],
        pods=pods,
    )

@app.route("/terminal/<pod>")
def terminal(pod):

    if not session.get("logged_in"):
        return redirect(url_for("login"))

    pods = get_student_pods(session["namespace"])

    return render_template(
        "terminal.html",
        pod=pod,
        pods=pods,
    )

@sock.route("/ws/<pod>")
def websocket(ws, pod):

    namespace = session["namespace"]

    terminal = TerminalManager(pod, namespace, session["username"],)

    child = terminal.start_shell()

    def read_terminal():
        while True:
            try:
                output = child.read_nonblocking(size=1024, timeout=0.1)

                if output:
                    ws.send(output)

            except Exception:
                time.sleep(0.01)

    threading.Thread(target=read_terminal, daemon=True).start()

    while True:
        data = ws.receive()

        if data is None:
            break

        child.send(data)

@app.route("/api/pods")
def api_pods():

    if not session.get("logged_in"):
        return {"error": "Unauthorized"}, 401

    pods = get_student_pods(session["namespace"])

    return {"pods": pods}

@app.route("/admin/gns3_test")
def gns3_test():

    if session.get("role") != "admin":
        return "", 403

    try:

        projects = get_gns3_projects()

        return jsonify(
            success=True,
            projects=projects
        )

    except Exception as e:

        return jsonify(
            success=False,
            error=str(e)
        ), 500

@app.route("/api/my_gns3_project")
def my_gns3_project():

    if not session.get("logged_in"):
        return {"error": "Unauthorized"}, 401

    connection = get_connection()

    student = connection.execute(
        """
        SELECT
            username,
            gns3_project_id
        FROM users
        WHERE username = ?
        """,
        (session["username"],),
    ).fetchone()

    connection.close()

    if not student:
        return {"error": "User not found"}, 404

    if not student["gns3_project_id"]:
        return {
            "error": "No GNS3 project assigned."
        }, 404

    project = get_gns3_project(
        student["gns3_project_id"]
    )

    return jsonify(
        success=True,
        project=project
    )


@app.route("/gns3_access", methods=["POST"])
def gns3_access():

    if not session.get("logged_in"):
        return jsonify(success=False, error="Please log in again."), 401

    password = request.form.get("password", "")

    connection = get_connection()

    student = connection.execute(
        """
        SELECT username, password, gns3_project_id
        FROM users
        WHERE username = ?
        """,
        (session["username"],),
    ).fetchone()

    connection.close()

    if not student:
        return jsonify(success=False, error="User not found."), 404

    if password != student["password"]:
        return jsonify(success=False, error="Incorrect password."), 401

    if not student["gns3_project_id"]:
        return jsonify(success=False, error="No GNS3 project assigned."), 404

    session["gns3_authorized"] = True
    session["gns3_authorized_user"] = student["username"]

    browser_host = request.host.split(":")[0]

    if browser_host in {"localhost", "127.0.0.1"}:
        gns3_browser_host = "127.0.0.1"
    else:
        gns3_browser_host = browser_host

    gns3_url = (
        f"http://{gns3_browser_host}:3080"
        f"/static/web-ui/server/1/project/{student['gns3_project_id']}"
    )

    return jsonify(success=True, url=gns3_url)

@app.route("/gns3")
def gns3_proxy_root():
    return redirect(url_for("my_gns3"))

@app.route("/my_gns3")
def my_gns3():
    if not session.get("logged_in"):
        return redirect(url_for("login"))

    if not session.get("gns3_authorized"):
        return redirect(url_for("dashboard"))

    if session.get("gns3_authorized_user") != session.get("username"):
        return "Forbidden", 403

    connection = get_connection()

    student = connection.execute(
        """
        SELECT gns3_project_id
        FROM users
        WHERE username = ?
        """,
        (session["username"],),
    ).fetchone()

    connection.close()

    if not student:
        return "User not found.", 404

    if not student["gns3_project_id"]:
        return "No GNS3 project assigned.", 404

    project_id = student["gns3_project_id"]

    browser_host = request.host.split(":")[0]

    if browser_host in {"localhost", "127.0.0.1"}:
        gns3_browser_host = "127.0.0.1"
    else:
        gns3_browser_host = browser_host

    return redirect(
        f"http://{gns3_browser_host}:3080"
        f"/static/web-ui/server/1/project/{project_id}"
    )

@app.route("/admin")
def admin_dashboard():

    if not session.get("logged_in"):
        return redirect(url_for("login"))

    if session.get("role") != "admin":
        return redirect(url_for("dashboard"))

    students = get_all_student_status()

    return render_template(
        "admin.html",
        first_name=session["first_name"],
        students=students,
    )

@app.post("/admin/start_vm")
def admin_start_vm():

    if session.get("role") != "admin":
        return "", 403

    data = request.get_json()

    start_vm(
        data["namespace"],
        data["vm"],
    )

    return jsonify(success=True)


@app.post("/admin/stop_vm")
def admin_stop_vm():

    if session.get("role") != "admin":
        return "", 403

    data = request.get_json()

    stop_vm(
        data["namespace"],
        data["vm"],
    )

    return jsonify(success=True)


@app.post("/admin/reset_vm")
def admin_reset_vm():

    if session.get("role") != "admin":
        return "", 403

    data = request.get_json()

    reset_vm(
        data["namespace"],
        data["vm"],
    )

    return jsonify(success=True)


@app.post("/admin/destroy_vm")
def admin_destroy_vm():

    if session.get("role") != "admin":
        return "", 403

    data = request.get_json()

    destroy_vm(
        data["namespace"],
        data["vm"],
    )

    return jsonify(success=True)

def get_authorized_gns3_project_id():
    """Return the logged-in student's assigned GNS3 project ID."""
    if not session.get("logged_in"):
        return None

    if not session.get("gns3_authorized"):
        return None

    if session.get("gns3_authorized_user") != session.get("username"):
        return None

    connection = get_connection()
    student = connection.execute(
        """
        SELECT gns3_project_id
        FROM users
        WHERE username = ?
        """,
        (session["username"],),
    ).fetchone()
    connection.close()

    if not student:
        return None

    return student["gns3_project_id"]


def gns3_api_path_allowed(path, project_id):
    """
    Limit the browser-facing GNS3 API to the student's own project.

    The Web UI needs a few server/compute endpoints, but project data and
    project mutations must stay inside the student's assigned project.
    """
    if not project_id:
        return False

    normalized = path.strip("/")

    # The Web UI may ask for the project list. Return only the student's
    # project rather than exposing every student's project.
    if normalized == "projects":
        return request.method == "GET"

    if normalized.startswith("projects/"):
        parts = normalized.split("/")
        if len(parts) >= 2:
            requested_project_id = parts[1]
            return requested_project_id == project_id

    # These are server/compute endpoints used by the GNS3 Web UI.
    # Project-specific mutations still have the project ID in their path
    # and are checked above.
    allowed_prefixes = (
        "version",
        "computes",
        "compute/capabilities",
        "compute/notifications",
        "compute/projects/" + project_id,
        "templates",
        "symbols",
        "settings",
    )

    return normalized.startswith(allowed_prefixes)


def rewrite_gns3_web_response(body, content_type):
    """
    Make the bundled GNS3 Web UI use the portal as its API/WebSocket origin.

    GNS3 2.2's bundled Web UI can contain localhost:3080 URLs. If those
    remain unchanged, the student's browser bypasses Flask and talks
    directly to GNS3.
    """
    if not body:
        return body

    content_type = (content_type or "").lower()
    if not any(
        content_type.startswith(prefix)
        for prefix in (
            "text/html",
            "text/javascript",
            "application/javascript",
            "application/x-javascript",
            "text/css",
        )
    ):
        return body

    try:
        text = body.decode("utf-8")
    except UnicodeDecodeError:
        return body

    portal_origin = request.host_url.rstrip("/")

    replacements = {
        "http://127.0.0.1:3080": portal_origin,
        "http://localhost:3080": portal_origin,
        "ws://127.0.0.1:3080": portal_origin.replace("http://", "ws://").replace(
            "https://", "wss://"
        ),
        "ws://localhost:3080": portal_origin.replace("http://", "ws://").replace(
            "https://", "wss://"
        ),
        "https://127.0.0.1:3080": portal_origin,
        "https://localhost:3080": portal_origin,
        "wss://127.0.0.1:3080": portal_origin.replace("http://", "ws://").replace(
            "https://", "wss://"
        ),
        "wss://localhost:3080": portal_origin.replace("http://", "ws://").replace(
            "https://", "wss://"
        ),
    }

    for old, new in replacements.items():
        text = text.replace(old, new)

    return text.encode("utf-8")


@app.route(
    "/static/web-ui/<path:path>",
    methods=["GET", "OPTIONS"],
)
def gns3_static_proxy(path):
    project_id = get_authorized_gns3_project_id()

    if not project_id:
        if not session.get("logged_in"):
            return Response("Unauthorized", status=401)
        return Response("GNS3 authorization required", status=403)

    target_url = f"{GNS3_URL}/static/web-ui/{path}"

    try:
        upstream = requests.get(
            target_url,
            auth=(GNS3_USERNAME, GNS3_PASSWORD),
            headers={"Accept-Encoding": "identity"},
            timeout=30,
        )
    except requests.RequestException as error:
        print("GNS3 static proxy error:", error)
        return Response("Unable to reach GNS3.", status=502)

    content_type = upstream.headers.get(
        "Content-Type",
        "application/octet-stream",
    )
    body = rewrite_gns3_web_response(upstream.content, content_type)

    response_headers = {
        key: value
        for key, value in upstream.headers.items()
        if key.lower()
        not in {
            "content-encoding",
            "content-length",
            "transfer-encoding",
            "connection",
        }
    }

    return Response(
        body,
        status=upstream.status_code,
        headers=response_headers,
        content_type=content_type,
    )

@app.route(
    "/v2/<path:path>",
    methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]
)
def gns3_api_proxy(path):
    if not session.get("logged_in"):
        return Response("Unauthorized", status=401)

    if not session.get("gns3_authorized"):
        return Response("GNS3 authorization required", status=403)

    if session.get("gns3_authorized_user") != session.get("username"):
        return Response("Forbidden", status=403)

    connection = get_connection()

    student = connection.execute(
        """
        SELECT gns3_project_id
        FROM users
        WHERE username = ?
        """,
        (session["username"],),
    ).fetchone()

    connection.close()

    if not student or not student["gns3_project_id"]:
        return Response("No GNS3 project assigned", status=404)

    project_id = student["gns3_project_id"]

    # ---------------------------------------------------------
    # IMPORTANT:
    # GNS3 Web UI calls /v2/projects when it loads.
    # Return ONLY this student's project.
    # ---------------------------------------------------------
    if request.method == "GET" and path == "projects":
        try:
            project = gns3_request(
                "GET",
                f"/v2/projects/{project_id}",
            )

            return jsonify([project])

        except requests.RequestException as error:
            print("GNS3 project lookup error:", error)
            return Response(
                "Unable to load GNS3 project.",
                status=502,
            )

    # Prevent access to another project's API endpoint.
    if path.startswith("projects/"):
        requested_project_id = path.split("/")[1]

        if requested_project_id != project_id:
            return Response("Forbidden", status=403)

    target_url = f"{GNS3_URL}/v2/{path}"

    try:
        upstream = requests.request(
            method=request.method,
            url=target_url,
            headers={
                key: value
                for key, value in request.headers
                if key.lower() not in {
                    "host",
                    "content-length",
                }
            },
            data=request.get_data(),
            params=request.args,
            auth=(GNS3_USERNAME, GNS3_PASSWORD),
            allow_redirects=False,
            timeout=30,
        )

    except requests.RequestException as error:
        print("GNS3 API proxy error:", error)

        return Response(
            "Unable to reach GNS3.",
            status=502,
        )

    excluded_headers = {
        "content-encoding",
        "content-length",
        "transfer-encoding",
        "connection",
    }

    response_headers = [
        (key, value)
        for key, value in upstream.headers.items()
        if key.lower() not in excluded_headers
    ]

    return Response(
        upstream.content,
        status=upstream.status_code,
        headers=response_headers,
    )

@sock.route("/v2/<path:path>")
def gns3_websocket_proxy(ws, path):
    """
    Proxy GNS3 Web UI WebSocket traffic through the authenticated portal.

    This is required because requests-based HTTP proxying cannot carry the
    live notification WebSockets used by GNS3.
    """
    project_id = get_authorized_gns3_project_id()

    if not project_id:
        try:
            ws.close()
        except Exception:
            pass
        return

    normalized = path.strip("/")

    if not gns3_api_path_allowed(normalized, project_id):
        try:
            ws.close()
        except Exception:
            pass
        return

    scheme = "wss" if GNS3_URL.startswith("https://") else "ws"
    gns3_base = GNS3_URL.split("://", 1)[1].rstrip("/")
    upstream_url = f"{scheme}://{gns3_base}/v2/{normalized}"

    auth_value = base64.b64encode(
        f"{GNS3_USERNAME}:{GNS3_PASSWORD}".encode()
    ).decode()

    upstream = None

    try:
        upstream = websocket.create_connection(
            upstream_url,
            timeout=30,
            origin=request.host_url.rstrip("/"),
            header=[
                f"Authorization: Basic {auth_value}",
            ],
        )

        def portal_to_gns3():
            try:
                while True:
                    message = ws.receive()
                    if message is None:
                        break
                    upstream.send(message)
            except Exception:
                pass

        threading.Thread(
            target=portal_to_gns3,
            daemon=True,
        ).start()

        while True:
            message = upstream.recv()
            if message is None:
                break
            ws.send(message)

    except Exception as error:
        print("GNS3 WebSocket proxy error:", error)
    finally:
        try:
            if upstream is not None:
                upstream.close()
        except Exception:
            pass

        try:
            ws.close()
        except Exception:
            pass

@app.post("/admin/create_vm")
def admin_create_vm():
    if not session.get("logged_in") or session.get("role") != "admin":
        return jsonify(
            success=False,
            error="Admin login required."
        ), 403

    try:
        data = request.get_json(silent=True) or {}
        namespace = data.get("namespace", "").strip()

        if not namespace:
            return jsonify(
                success=False,
                error="Missing student namespace."
            ), 400

        # Only allow namespaces assigned to student accounts.
        connection = get_connection()
        try:
            student = connection.execute(
                """
                SELECT namespace
                FROM users
                WHERE namespace = ? AND role = 'student'
                """,
                (namespace,)
            ).fetchone()
        finally:
            connection.close()

        if not student:
            return jsonify(
                success=False,
                error="Student namespace not found."
            ), 404

        # Find the lowest-numbered available VM slot.
        existing_pods = {
            pod["name"] for pod in get_student_pods(namespace)
        }

        vm = next(
            (
                f"vm{i}"
                for i in range(1, 5)
                if f"vm{i}" not in existing_pods
            ),
            None
        )

        if vm is None:
            return jsonify(
                success=False,
                error="This student already has all 4 VMs."
            ), 400

        start_vm(namespace, vm)

        return jsonify(
            success=True,
            namespace=namespace,
            vm=vm
        )

    except Exception as e:
        app.logger.exception("Failed to create VM")
        return jsonify(
            success=False,
            error=str(e)
        ), 500

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )
