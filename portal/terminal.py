import pexpect


class TerminalManager:

    def start_shell(self):
        command = (
            "kubectl exec -it "
            "-n student01 "
            "vm1 "
            "-- bash"
        )

        child = pexpect.spawn(
            command,
            encoding="utf-8",
            echo=False,
        )

        return child
