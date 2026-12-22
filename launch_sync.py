import subprocess
import sys

with open("workspace/auth.log", "w", encoding="utf-8") as out:
    p = subprocess.Popen(
        [sys.executable, "-u", ".agents/skills/zerodha-kite-executor/tools/fetch_live_holdings.py"],
        stdout=out,
        stderr=subprocess.STDOUT,
        close_fds=True
    )
print(f"Launched sync worker PID: {p.pid}")
