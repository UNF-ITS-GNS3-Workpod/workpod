from flask import Flask, render_template
from flask_sock import Sock
from terminal import TerminalManager

app = Flask(__name__)
sock = Sock(app)
terminal = TerminalManager()

@app.route("/")
def index():
    return render_template("index.html")

@sock.route("/terminal")
def websocket(ws):
    process = terminal.start_shell()

    while True:
        data = ws.receive()
        print("Received from browser:", repr(data))

        if data is None:
            break

        process.stdin.write(data)
        process.stdin.flush()

#        output = process.stdout.readline()

#        if output:
#            ws.send(output)

if __name__ == "__main__":
    app.run(debug=True)
