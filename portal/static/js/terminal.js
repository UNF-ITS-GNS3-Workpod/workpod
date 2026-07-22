const term = new Terminal({
    cursorBlink: true
});

const fitAddon = new FitAddon.FitAddon();

term.loadAddon(fitAddon);

term.open(document.getElementById("terminal"));

fitAddon.fit();

term.focus();

window.addEventListener("resize", () => {
    fitAddon.fit();
});

const socket = new WebSocket(
    "ws://" + window.location.host + "/ws/" + POD_NAME
);

socket.onopen = () => {
    console.log("Connected to backend.");
};

socket.onmessage = (event) => {
    term.write(event.data);

    fitAddon.fit();
};

socket.onclose = () => {
    term.write("\r\n\r\n*** Connection closed ***\r\n");
};

socket.onerror = () => {
    term.write("\r\n\r\n*** Connection error ***\r\n");
};

term.onData((data) => {
    socket.send(data);
});
