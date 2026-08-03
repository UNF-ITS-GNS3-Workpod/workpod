from account_utils import create_student
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    jsonify,
)
from flask_sock import Sock
from terminal import TerminalManager

import threading
import time
from database import get_connection
import subprocess
import json
import os

app = Flask(__name__)
app.secret_key = "change-this-later-dani"
sock = Sock(app)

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

    os.environ["NAMESPACE"] = namespace
    os.environ["VM"] = vm

    subprocess.run(
        """
        envsubst '$NAMESPACE $VM' < ../manifests/single-vm-template.yaml | kubectl apply -f -
        """,
        shell=True,
        check=True,
    )


def stop_vm(namespace, vm):

    subprocess.run(
        [
            "kubectl",
            "delete",
            "pod",
            vm,
            "-n",
            namespace,
            "--ignore-not-found",
        ],
        check=True,
    )


def reset_vm(namespace, vm):

    stop_vm(namespace, vm)

    start_vm(namespace, vm)


def destroy_vm(namespace, vm):

    stop_vm(namespace, vm)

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
        ORDER BY last_name, first_name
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

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )
