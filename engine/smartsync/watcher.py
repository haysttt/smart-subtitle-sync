"""Surveillance de Stremio : démarre l'add-on Smart Sync quand Stremio s'ouvre,
et l'arrête quand Stremio se ferme.

Lancé en arrière-plan par macOS à l'ouverture de session (LaunchAgent).
Coût au repos : une vérification toutes les 2 secondes, quasi nulle.

  python -m smartsync watch
"""

import os
import subprocess
import sys
import time
from datetime import datetime

from .addon import DATA_DIR

CHECK_EVERY = 2  # secondes


def log(msg):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(os.path.join(DATA_DIR, "surveillance.txt"), "a", encoding="utf-8") as f:
        f.write(f"[{datetime.now():%d/%m %H:%M:%S}] {msg}\n")


def stremio_running():
    # L'exécutable de l'app se trouve dans …/Stremio.app/Contents/MacOS/
    out = subprocess.run(["pgrep", "-if", r"Stremio\.app/Contents/MacOS/"],
                         capture_output=True, text=True)
    return out.returncode == 0


def watch():
    log("Surveillance démarrée")
    server = None
    while True:
        running = stremio_running()
        if running and (server is None or server.poll() is not None):
            log("Stremio ouvert → démarrage de Smart Sync")
            server = subprocess.Popen([sys.executable, "-m", "smartsync", "serve"],
                                      cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elif not running and server is not None and server.poll() is None:
            log("Stremio fermé → arrêt de Smart Sync")
            server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()
            server = None
        time.sleep(CHECK_EVERY)
