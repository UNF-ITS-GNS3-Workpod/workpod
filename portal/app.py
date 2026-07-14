from flask import Flask, render_template
from flask_sock import Sock

app = Flask(__name__)
sock = Sock(app)

@app.route("/")
def index():
    return render_template("index.html")

@sock.route("/terminal")
def terminal(ws):
    print("Client connected!")

    while True:
        data = ws.receive()

        if data is None:
            break

        print(f"Received: {data}")

        ws.send(f"You typed: {data}")

if __name__ == "__main__":
    app.run(debug=True)
