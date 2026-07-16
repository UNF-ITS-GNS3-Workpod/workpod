from flask import Flask, render_template
from flask_sock import Sock
from terminal import TerminalManager
import threading
import time

app = Flask(__name__)
sock = Sock(app)

@app.route("/")
def index():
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
