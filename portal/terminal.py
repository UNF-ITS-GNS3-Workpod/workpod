import pexpect


class TerminalManager:

    def __init__(self, pod):
        self.pod = pod

    def start_shell(self):

        print(f"Opening terminal for {self.pod}")

        child = pexpect.spawn(
            "kubectl",
            [
                "exec",
                "-it",
                "-n",
                "student01",
                self.pod,
                "--",
                "bash",
            ],
            encoding="utf-8",
            echo=False,
        )

        return child
