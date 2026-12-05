#!/usr/bin/env python3
"""
Smart Subtitle Sync — Jalon P0 : test de validation dans Stremio.

Ce petit serveur se fait passer pour un add-on de sous-titres et note tout
ce que Stremio lui envoie. Il ne touche à rien d'autre.

Il répond à ces questions :
  1. Stremio accepte-t-il un add-on installé en local (127.0.0.1) ?
  2. Quelles informations reçoit-on (IMDb, hash, taille, nom du fichier) ?
  3. Retrouve-t-on le torrent en cours dans le serveur de streaming (port 11470) ?
  4. Peut-on lire 30 s d'audio au milieu du film sans gêner la lecture ?
  5. Quand Stremio télécharge-t-il la piste, et combien de temps attend-il ?
  6. Quelle piste Stremio choisit-il tout seul ?

Uniquement la bibliothèque standard de Python : rien à installer.
"""

import json
import os
import shutil
import subprocess
import threading
import time
import urllib.parse
import urllib.request
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = 47810
STREMIO_SERVER = "http://127.0.0.1:11470"
HERE = os.path.dirname(os.path.abspath(__file__))
REPORT_PATH = os.path.join(HERE, "rapport-p0.txt")

# Pistes de test : chacune fait attendre Stremio un temps différent avant
# d'envoyer le fichier. On saura ainsi combien de temps Stremio patiente.
TEST_DELAYS = [0, 5, 15, 30]

MANIFEST = {
    "id": "community.smartsubtitlesync.p0",
    "version": "0.0.1",
    "name": "Smart Sync (test P0)",
    "description": "Test de validation local de Smart Subtitle Sync. Ne corrige rien.",
    "resources": ["subtitles"],
    "types": ["movie", "series"],
    "idPrefixes": ["tt"],
    "catalogs": [],
}

lock = threading.Lock()
started_at = time.time()


def now():
    return datetime.now().strftime("%H:%M:%S")


def log(section, message):
    line = f"[{now()}] [{section}] {message}"
    print(line, flush=True)
    with lock:
        with open(REPORT_PATH, "a", encoding="utf-8") as f:
            f.write(line + "\n")


# ---------------------------------------------------------------- serveur 11470

def fetch_json(url, timeout=5):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def find_engines(obj, found):
    """Parcourt la réponse de /stats.json sans supposer sa forme exacte."""
    if isinstance(obj, dict):
        if "infoHash" in obj or "files" in obj:
            found.append(obj)
        for v in obj.values():
            find_engines(v, found)
    elif isinstance(obj, list):
        for v in obj:
            find_engines(v, found)
    return found


def locate_stream(filename, size):
    """Cherche dans le serveur de streaming le fichier que Stremio est en train de lire."""
    try:
        stats = fetch_json(f"{STREMIO_SERVER}/stats.json")
    except Exception as e:
        log("Q3 serveur", f"ÉCHEC : /stats.json injoignable ({e})")
        return None

    raw = json.dumps(stats, ensure_ascii=False)
    log("Q3 serveur", f"/stats.json répond ({len(raw)} caractères). Début : {raw[:600]}")

    engines = find_engines(stats, [])
    log("Q3 serveur", f"{len(engines)} torrent(s) trouvé(s) dans la réponse")
    for eng in engines:
        ih = eng.get("infoHash") or eng.get("hash")
        files = eng.get("files") or []
        for idx, fobj in enumerate(files):
            if not isinstance(fobj, dict):
                continue
            name = fobj.get("name") or fobj.get("path") or ""
            length = fobj.get("length") or fobj.get("size")
            same_size = size and length and str(length) == str(size)
            same_name = filename and name and os.path.basename(name) == filename
            if same_size or same_name:
                url = f"{STREMIO_SERVER}/{ih}/{idx}"
                log("Q3 serveur", f"OK : fichier retrouvé → {url} ({name}, {length} octets)")
                return url
    log("Q3 serveur", "Fichier non retrouvé par nom/taille. Voir le début de /stats.json ci-dessus.")
    return None


# ---------------------------------------------------------------- audio (FFmpeg)

def ffmpeg_tool(name):
    for candidate in (shutil.which(name), f"/opt/homebrew/bin/{name}", f"/usr/local/bin/{name}"):
        if candidate and os.path.exists(candidate):
            return candidate
    return None


def test_audio(url):
    ffmpeg, ffprobe = ffmpeg_tool("ffmpeg"), ffmpeg_tool("ffprobe")
    if not ffmpeg or not ffprobe:
        log("Q4 audio", "SAUTÉ : FFmpeg n'est pas installé.")
        return

    try:
        t0 = time.time()
        out = subprocess.run(
            [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "json", url],
            capture_output=True, text=True, timeout=60,
        )
        duration = float(json.loads(out.stdout)["format"]["duration"])
        log("Q4 audio", f"Durée du film lue en {time.time() - t0:.1f} s : {duration / 60:.1f} min")
    except Exception as e:
        log("Q4 audio", f"ÉCHEC lecture de la durée ({e})")
        return

    for label, position in (("début (10 %)", 0.10), ("milieu (50 %)", 0.50), ("fin (90 %)", 0.90)):
        start = duration * position
        t0 = time.time()
        try:
            proc = subprocess.run(
                [ffmpeg, "-v", "error", "-ss", f"{start:.1f}", "-i", url, "-t", "30",
                 "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                capture_output=True, timeout=180,
            )
            seconds_audio = len(proc.stdout) / (16000 * 2)
            ok = seconds_audio > 25
            log("Q4 audio", f"{'OK' if ok else 'PARTIEL'} : 30 s au {label} → "
                            f"{seconds_audio:.1f} s d'audio obtenus en {time.time() - t0:.1f} s"
                            + ("" if ok else f" (erreur : {proc.stderr[-300:].decode('utf-8', 'replace')})"))
        except subprocess.TimeoutExpired:
            log("Q4 audio", f"ÉCHEC : 30 s au {label} → pas de réponse après 180 s")
    log("Q4 audio", "Pendant ce test, la lecture a-t-elle saccadé ? Note-le dans ta réponse.")


def investigate(extra):
    filename = extra.get("filename")
    size = extra.get("videoSize")
    time.sleep(3)  # laisse le torrent démarrer
    url = locate_stream(filename, size)
    if url:
        test_audio(url)


# ---------------------------------------------------------------- piste de test

def build_test_srt(delay):
    """Une réplique toutes les 5 s pendant 4 h, pour voir la piste à l'écran."""
    lines = []
    for i in range(0, 4 * 3600 // 5):
        start, end = i * 5, i * 5 + 4
        fmt = lambda s: f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d},000"
        lines.append(f"{i + 1}\n{fmt(start)} --> {fmt(end)}\n"
                     f"Smart Sync P0 · piste « attente {delay} s » · {fmt(start)[:8]}\n")
    return "\n".join(lines)


# ---------------------------------------------------------------- HTTP

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, code, body, ctype):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self):
        self.send(204, b"", "text/plain")

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        agent = self.headers.get("User-Agent", "?")

        if path == "/manifest.json":
            log("Q1 installation", f"Stremio a lu le manifeste (client : {agent[:80]})")
            return self.send(200, json.dumps(MANIFEST), "application/json")

        if path.startswith("/subtitles/"):
            parts = [urllib.parse.unquote(p) for p in path[len("/subtitles/"):].split("/")]
            kind, media_id = parts[0], parts[1].removesuffix(".json")
            extra = {}
            if len(parts) > 2:
                extra = dict(urllib.parse.parse_qsl(parts[2].removesuffix(".json")))
            log("Q2 requête", f"type={kind} id={media_id} extra={json.dumps(extra, ensure_ascii=False)}")

            subs = [{
                "id": f"smartsync-p0-{d}",
                "url": f"http://127.0.0.1:{PORT}/sub/attente-{d}.srt",
                "lang": "fre",
            } for d in TEST_DELAYS]
            threading.Thread(target=investigate, args=(extra,), daemon=True).start()
            return self.send(200, json.dumps({"subtitles": subs}), "application/json")

        if path.startswith("/sub/attente-"):
            delay = int(path.split("-")[1].split(".")[0])
            log("Q5 téléchargement", f"Stremio demande la piste « attente {delay} s »")
            t0 = time.time()
            time.sleep(delay)
            try:
                self.send(200, build_test_srt(delay), "application/x-subrip; charset=utf-8")
                log("Q5 téléchargement", f"Piste « attente {delay} s » envoyée après {time.time() - t0:.1f} s")
            except (BrokenPipeError, ConnectionResetError):
                log("Q5 téléchargement", f"Stremio a abandonné la piste « attente {delay} s » "
                                         f"avant {delay} s (il a coupé à {time.time() - t0:.1f} s)")
            return

        if path in ("/", "/rapport"):
            try:
                with open(REPORT_PATH, encoding="utf-8") as f:
                    return self.send(200, f.read(), "text/plain; charset=utf-8")
            except FileNotFoundError:
                return self.send(200, "Rien encore. Lance un film dans Stremio.", "text/plain; charset=utf-8")

        self.send(404, "introuvable", "text/plain")


def main():
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write(f"Rapport P0 — Smart Subtitle Sync — {datetime.now():%d/%m/%Y %H:%M}\n\n")
    log("démarrage", f"Add-on de test prêt : http://127.0.0.1:{PORT}/manifest.json")
    log("démarrage", f"FFmpeg : {ffmpeg_tool('ffmpeg') or 'absent'}")
    try:
        fetch_json(f"{STREMIO_SERVER}/settings", timeout=3)
        log("démarrage", "Serveur de streaming Stremio joignable sur le port 11470")
    except Exception as e:
        log("démarrage", f"Serveur de streaming injoignable pour l'instant ({e}). Ouvre Stremio.")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
