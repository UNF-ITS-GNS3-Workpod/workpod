const term = new Terminal({
    cursorBlink: true
});

term.open(document.getElementById("terminal"));
term.focus();

const socket = new WebSocket("ws://127.0.0.1:5000/terminal");

socket.onopen = () => {
    console.log("Connected to backend.");
};

socket.onmessage = (event) => {
    term.write(event.data);
};

term.onData((data) => {
    console.log("Typed", JSON.stringify(data));
    socket.send(data);
});
