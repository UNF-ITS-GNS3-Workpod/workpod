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

app = Flask(__name__)
app.secret_key = "change-this-later-dani"
sock = Sock(app)

@app.route("/")
def login():
    if session.get("logged_in"):
        return redirect(url_for("dashboard"))

    return render_template("login.html")

@app.route("/signin", methods=["POST"])
def signin():
    session["logged_in"] = True

    return redirect(url_for("dashboard"))

@app.route("/dashboard")
def dashboard():
    if not session.get("logged_in"):
        return redirect(url_for("login"))

    return render_template("index.html")

@app.route("/terminal/<pod>")
def terminal(pod):
   return render_template("terminal.html", pod=pod)

@sock.route("/ws/<pod>")
def websocket(ws, pod):

    terminal = TerminalManager(pod)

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
    app.run(debug=True)
