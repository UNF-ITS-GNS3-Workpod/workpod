import subprocess


class TerminalManager:
    def start_shell(self):
        command = [
            "kubectl",
            "exec",
            "-i",
            "-n",
            "student01",
            "vm1",
            "--",
            "bash",
        ]

        process = subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )

        return process
