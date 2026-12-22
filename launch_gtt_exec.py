import subprocess
import sys

with open("workspace/gtt_exec.log", "w", encoding="utf-8") as out:
    p = subprocess.Popen(
        [sys.executable, "-u", "execute_gtts.py"],
        stdout=out,
        stderr=subprocess.STDOUT,
        close_fds=True
    )
print(f"Launched GTT Executor Worker PID: {p.pid}")
