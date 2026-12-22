import subprocess
import sys

with open("workspace/buy_gtt_exec.log", "w", encoding="utf-8") as out:
    p = subprocess.Popen(
        [sys.executable, "-u", "execute_buy_gtts.py"],
        stdout=out,
        stderr=subprocess.STDOUT,
        close_fds=True
    )
print(f"Launched BUY GTT Executor Worker PID: {p.pid}")
