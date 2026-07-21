from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
)
from flask_sock import Sock
from terminal import TerminalManager
import threading
import time
from database import get_connection

app = Flask(__name__)
app.secret_key = "change-this-later-dani"
sock = Sock(app)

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
        session["namespace"] = user["namespace"]

        return redirect(url_for("dashboard"))

    return redirect(url_for("login", error=1))

@app.route("/logout")
def logout():
    session.clear()

    return redirect(url_for("login"))

@app.route("/dashboard")
def dashboard():
    if not session.get("logged_in"):
        return redirect(url_for("login"))

    return render_template("index.html", username=session["username"],)

@app.route("/terminal/<pod>")
def terminal(pod):
   return render_template("terminal.html", pod=pod)

@sock.route("/ws/<pod>")
def websocket(ws, pod):

    namespace = session["namespace"]

    terminal = TerminalManager(pod, namespace,)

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


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )
