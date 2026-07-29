import pexpect


class TerminalManager:

    def __init__(self, pod, namespace, username):
        self.pod = pod
        self.namespace = namespace
        self.username = username

    def start_shell(self):

        print(f"Opening terminal for {self.namespace}/{self.pod}")

        pod_name = self.pod.replace("vm", "Pod")

        prompt = f"{self.username}@{pod_name}:\\w\\$ "

        child = pexpect.spawn(
            "kubectl",
            [
                "exec",
                "-it",
                "-n",
                self.namespace,
                self.pod,
                "--",
                "env",
                f"PS1={prompt}",
                "bash",
                "--noprofile",
                "--norc",
                "-i",
            ],
            encoding="utf-8",
            echo=False,
        )

        return child
