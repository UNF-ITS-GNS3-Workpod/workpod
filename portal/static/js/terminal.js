const term = new Terminal({
    cursorBlink: true
});

term.open(document.getElementById("terminal"));

const socket = new WebSocket("ws://127.0.0.1:5000/terminal");

socket.onopen = () => {
    term.writeln("Connected to backend!");
    term.write("$ ");
};

socket.onmessage = (event) => {
    term.write("\r\n");
    term.writeln(event.data);
    term.write("$ ");
};

term.onData((data) => {
    socket.send(data);
});
