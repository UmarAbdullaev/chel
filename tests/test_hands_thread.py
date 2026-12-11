"""Her media keys from a thread that Windows already set up as STA, like her talking thread is: no "wrong thread" error.
It only lists the players, it presses nothing. Umar's run on 11 December logged 0x8001010e twice for each media action.
Run: .venv\\Scripts\\python.exe tests\\test_hands_thread.py"""

import subprocess
import sys
from pathlib import Path

CHEL = Path(__file__).parents[1]
INSIDE = r'''
import ctypes, faulthandler, sys, threading
sys.path.insert(0, sys.argv[1])
faulthandler.enable()
import hands
def talking():
    ctypes.windll.ole32.CoInitializeEx(None, 2)  # STA, as her talking thread is
    for _ in range(3):
        print("players:", hands.alone(lambda: len(hands.listed())), flush=True)
one = threading.Thread(target=talking)
one.start()
one.join()
'''

done = subprocess.run([sys.executable, "-c", INSIDE, str(CHEL / "code")], capture_output=True, text=True, timeout=60)
assert "players:" in done.stdout, done.stdout + done.stderr
assert "0x8001010e" not in done.stderr, done.stderr[:600]
print("All passed.")
