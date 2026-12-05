"""Add-on Stremio « Smart Sync » : sert des sous-titres recalés automatiquement.

Déroulé :
  1. Stremio demande des sous-titres au lancement d'un épisode → on répond tout
     de suite avec une piste « Smart Sync » par langue, et l'analyse démarre.
  2. L'analyse retrouve le fichier dans le serveur de streaming, écoute 7
     passages, récupère les sous-titres d'OpenSubtitles et recale chacun.
  3. Quand Stremio télécharge la piste, on envoie la meilleure version recalée
     (attente maximale ~25 s : Stremio patiente au moins 30 s).

  python -m smartsync serve
"""

import gzip
import hashlib
import json
import os
import sys
import threading
import time
import traceback
import urllib.parse
import urllib.request
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import __version__, align, media, pipeline, subtitles

PORT = 47810
OPENSUBTITLES = "https://opensubtitles-v3.strem.io"
if sys.platform == "win32":
    DATA_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "SmartSubtitleSync")
elif sys.platform == "darwin":
    DATA_DIR = os.path.expanduser("~/Library/Application Support/SmartSubtitleSync")
else:
    DATA_DIR = os.path.expanduser("~/.local/share/SmartSubtitleSync")
SETTINGS_PATH = os.path.join(DATA_DIR, "settings.json")
DEFAULT_SETTINGS = {"languages": ["fra"], "max_candidates": 8, "wait_seconds": 20}
LANG_ALIASES = {"fra": {"fra", "fre", "fr"}, "eng": {"eng", "en"}, "spa": {"spa", "es"},
                "deu": {"deu", "ger", "de"}, "ita": {"ita", "it"}, "por": {"por", "pt"}}

MANIFEST = {
    "id": "community.smartsubtitlesync",
    "version": __version__,
    "name": "Smart Sync",
    "description": "Sous-titres recalés automatiquement sur l'audio de ton fichier. Tourne sur ton Mac.",
    "resources": ["subtitles"],
    "types": ["movie", "series"],
    "idPrefixes": ["tt"],
    "catalogs": [],
}

jobs = {}
jobs_by_token = {}
jobs_lock = threading.Lock()


def log(msg):
    line = f"[{datetime.now():%H:%M:%S}] {msg}"
    print(line, flush=True)
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(os.path.join(DATA_DIR, "journal.txt"), "a", encoding="utf-8") as f:
        f.write(line + "\n")


def settings():
    s = dict(DEFAULT_SETTINGS)
    try:
        with open(SETTINGS_PATH, encoding="utf-8") as f:
            s.update(json.load(f))
    except FileNotFoundError:
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
            json.dump(s, f, indent=2)
    return s


try:
    import certifi
    import ssl
    SSL_CONTEXT = ssl.create_default_context(cafile=certifi.where())
except ImportError:
    SSL_CONTEXT = None


def save_settings(cfg):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)


def current_job():
    return max(jobs.values(), key=lambda j: j.started, default=None)


def http_get(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": f"SmartSubtitleSync/{__version__}"})
    with urllib.request.urlopen(req, timeout=timeout, context=SSL_CONTEXT) as r:
        data = r.read()
    if data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    return data


def decode(data):
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", "replace")


# ------------------------------------------------------------------ analyse

class Job:
    def __init__(self, key, kind, media_id, extra, languages):
        self.key, self.kind, self.media_id, self.extra = key, kind, media_id, extra
        # Adresse de piste sans espaces ni caractères spéciaux : Stremio la fait passer
        # par son serveur de streaming, qui supporte mal les noms de fichiers encodés.
        self.token = hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]
        self.languages = languages
        self.done = threading.Event()
        self.results = {}   # langue → {"srt": texte, "label": ..., "result": ...}
        self.base = {}      # langue → (sous-titre d'origine, sous-titre recalé) pour l'aperçu et le réglage manuel
        self.manual_ms = {} # langue → décalage manuel ajouté par l'utilisateur
        self.status = "démarrage"
        self.started = time.time()

    def run(self):
        try:
            self._run()
        except Exception as e:
            self.status = f"erreur : {e}"
            log(f"[{self.media_id}] ERREUR {e}\n{traceback.format_exc()}")
        finally:
            self.done.set()

    def _run(self):
        cfg = settings()
        time.sleep(1.5)  # la 2e requête de Stremio (taille + hash) arrive juste après la 1re
        name = self.extra.get("filename", self.media_id)
        log(f"[{self.media_id}] Nouvel épisode : {name}")

        # L'écoute du film démarre tout de suite, en parallèle des téléchargements.
        listened = {}
        listener = threading.Thread(target=self._listen, args=(listened,), daemon=True)
        listener.start()

        # 1. Sous-titres candidats (OpenSubtitles, comme l'add-on officiel).
        self.status = "recherche des sous-titres"
        query = urllib.parse.urlencode({k: v for k, v in self.extra.items()
                                        if k in ("videoHash", "videoSize", "filename")})
        url = f"{OPENSUBTITLES}/subtitles/{self.kind}/{self.media_id}" + (f"/{query}" if query else "") + ".json"
        found = json.loads(http_get(url)).get("subtitles", [])
        candidates = {}
        for lang in self.languages:
            codes = LANG_ALIASES.get(lang, {lang})
            candidates[lang] = [s for s in found if s.get("lang") in codes][: cfg["max_candidates"]]
            log(f"[{self.media_id}] {len(candidates[lang])} sous-titre(s) « {lang} » trouvé(s)")

        def download(s):
            try:
                return s.get("id"), decode(http_get(s["url"]))
            except Exception as e:
                log(f"[{self.media_id}] téléchargement {s.get('id')} impossible : {e}")
                return None

        texts = {}
        with ThreadPoolExecutor(max_workers=8) as pool:
            for lang, subs_list in candidates.items():
                texts[lang] = [t for t in pool.map(download, subs_list) if t]

        # Version de secours immédiate : le premier candidat tel quel.
        for lang, lst in texts.items():
            if lst:
                first = subtitles.load(lst[0][1], is_text=True)
                self.base[lang] = (first, first)
                self.results[lang] = {"srt": first.to_string("srt"),
                                      "label": "non recalé (analyse en cours)", "result": None}
        log(f"[{self.media_id}] sous-titres prêts en {time.time() - self.started:.1f} s, écoute du film…")

        self.status = "écoute des passages"
        listener.join(timeout=120)
        windows = listened.get("windows")
        if not windows:
            self.status = listened.get("error", "écoute du film impossible") + " : sous-titres non recalés"
            log(f"[{self.media_id}] {self.status}")
            return

        # 4. Recalage de chaque candidat, on garde le meilleur.
        self.status = "recalage"
        for lang, lst in texts.items():
            best = None
            for sub_id, text in lst:
                try:
                    subs = subtitles.load(text, is_text=True)
                    res = align.estimate(windows, subtitles.dialogue_events(subs))
                except Exception as e:
                    log(f"[{self.media_id}] candidat {sub_id} illisible : {e}")
                    continue
                log(f"[{self.media_id}] candidat {sub_id} → {res.kind} ({res.message}) confiance {res.confidence:.0%}")
                if res.kind not in ("A", "B", "déjà calé"):
                    continue
                score = (res.confidence, res.kind == "déjà calé")
                if best is None or score > best[0]:
                    best = (score, sub_id, subs, res)
                if res.kind == "déjà calé" and res.confidence >= 0.9:
                    break  # impossible de faire mieux
            if best:
                _, sub_id, subs, res = best
                fixed = subtitles.apply(subs, res.scale, res.offset)
                label = {"A": f"décalé de {res.offset:+.2f} s", "B": f"cadence {res.ratio_name}, {res.offset:+.2f} s",
                         "déjà calé": "déjà calé"}[res.kind]
                self.base[lang] = (subs, fixed)
                self.results[lang] = {"srt": fixed.to_string("srt"), "label": label, "result": res}
                self._save(lang, sub_id, fixed, res)
                log(f"[{self.media_id}] ✅ {lang} : candidat {sub_id} retenu, {label}, "
                    f"confiance {res.confidence:.0%}, prêt en {time.time() - self.started:.0f} s")
            else:
                log(f"[{self.media_id}] ⚠️ {lang} : aucun candidat recalable (autre version ?) — "
                    "envoi du premier sous-titre tel quel")
        self.status = "terminé"

    def set_manual(self, lang, ms):
        if lang not in self.base:
            return False
        _, fixed = self.base[lang]
        self.manual_ms[lang] = int(ms)
        shifted = subtitles.apply(fixed, 1.0, ms / 1000) if ms else fixed
        self.results[lang]["srt"] = shifted.to_string("srt")
        log(f"[{self.media_id}] réglage manuel {lang} : {ms:+d} ms")
        return True

    def restart(self):
        if not self.done.is_set():
            return False
        self.done.clear()
        self.results, self.base, self.manual_ms = {}, {}, {}
        self.status, self.started = "démarrage", time.time()
        threading.Thread(target=self.run, daemon=True).start()
        return True

    def summary(self):
        out = {"token": self.token, "media": self.media_id, "title": self.extra.get("filename", self.media_id),
               "status": self.status, "done": self.done.is_set(),
               "elapsed": round(time.time() - self.started, 1), "tracks": {}}
        for lang, entry in self.results.items():
            res = entry["result"]
            track = {"label": entry["label"], "manual_ms": self.manual_ms.get(lang, 0),
                     "kind": res.kind if res else None, "offset": res.offset if res else 0,
                     "ratio": res.ratio_name if res else None,
                     "confidence": res.confidence if res else 0, "preview": []}
            if lang in self.base:
                orig, fixed = self.base[lang]
                shift = self.manual_ms.get(lang, 0)
                pairs = [(o, f) for o, f in zip(orig, fixed) if o.start > 60000 and o.plaintext.strip()][:5]
                track["preview"] = [{"before": o.start, "after": f.start + shift,
                                     "text": o.plaintext.replace("\n", " ")[:80]} for o, f in pairs]
            out["tracks"][lang] = track
        return out

    def _listen(self, out):
        try:
            stream = None
            for _ in range(30):
                stream = self._find_stream()
                if stream:
                    break
                time.sleep(1)
            if not stream:
                out["error"] = "fichier introuvable dans Stremio (flux non torrent ?)"
                return
            t0 = time.time()
            out["windows"] = pipeline.listen(stream, log=lambda m: log(f"[{self.media_id}] {m.strip()}"))
            log(f"[{self.media_id}] écoute terminée en {time.time() - t0:.1f} s")
        except Exception as e:
            out["error"] = f"écoute impossible ({e})"

    def _find_stream(self):
        try:
            with urllib.request.urlopen(f"{pipeline.STREMIO_SERVER}/stats.json", timeout=5) as r:
                stats = json.loads(r.read().decode("utf-8", "replace"))
        except Exception:
            return None
        size, fname = self.extra.get("videoSize"), self.extra.get("filename")
        for eng in (stats.values() if isinstance(stats, dict) else stats):
            for idx, f in enumerate(eng.get("files") or []):
                same_size = size and str(f.get("length")) == str(size)
                same_name = fname and os.path.basename(f.get("name", "")) == fname
                if same_size or same_name:
                    return f"{pipeline.STREMIO_SERVER}/{eng.get('infoHash')}/{idx}"
        return None

    def _save(self, lang, sub_id, fixed, res):
        folder = os.path.join(DATA_DIR, "corriges")
        os.makedirs(folder, exist_ok=True)
        safe = "".join(c if c.isalnum() or c in "-_." else "_" for c in self.media_id)
        fixed.save(os.path.join(folder, f"{safe}.{lang}.srt"))
        with open(os.path.join(DATA_DIR, "historique.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps({
                "date": datetime.now().isoformat(timespec="seconds"), "media": self.media_id,
                "fichier": self.extra.get("filename"), "langue": lang, "sous_titre": sub_id,
                "type": res.kind, "decalage_s": res.offset, "cadence": res.ratio_name,
                "confiance": res.confidence,
            }, ensure_ascii=False) + "\n")


def get_job(kind, media_id, extra):
    key = f"{media_id}|{extra.get('filename', '')}"
    with jobs_lock:
        job = jobs.get(key)
        if job is None:
            job = Job(key, kind, media_id, extra, settings()["languages"])
            jobs[key] = job
            jobs_by_token[job.token] = job
            threading.Thread(target=job.run, daemon=True).start()
        elif "videoSize" in extra and "videoSize" not in job.extra:
            job.extra.update(extra)  # la 2e requête de Stremio apporte taille et hash
        return job


# ------------------------------------------------------------------ HTTP

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, code, body, ctype):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        if not self.path.startswith("/api/"):  # l'API reste privée : pas d'accès depuis une page web
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self):
        if self.path.startswith("/api/"):
            return self.send(403, b"", "text/plain")  # l'API n'est pas ouverte aux pages web
        self.send(204, b"", "text/plain")

    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        if self.headers.get("X-SmartSync") != "1":
            return self.send(403, "interdit", "text/plain")
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0)) or 0) or b"{}")
        except ValueError:
            return self.send(400, "JSON invalide", "text/plain")
        job = jobs_by_token.get(body.get("token", ""))
        if path == "/api/offset" and job:
            ok = job.set_manual(body.get("lang", "fra"), int(body.get("ms", 0)))
            return self.send(200 if ok else 404, json.dumps({"ok": ok}), "application/json")
        if path == "/api/resync" and job:
            return self.send(200, json.dumps({"ok": job.restart()}), "application/json")
        if path == "/api/settings":
            cfg = settings()
            if isinstance(body.get("languages"), list) and body["languages"]:
                cfg["languages"] = [str(x) for x in body["languages"]][:4]
            save_settings(cfg)
            return self.send(200, json.dumps(cfg), "application/json")
        self.send(404, json.dumps({"ok": False}), "application/json")

    def api_status(self):
        current = max(jobs.values(), key=lambda j: j.started, default=None)
        try:
            urllib.request.urlopen(f"{pipeline.STREMIO_SERVER}/settings", timeout=1).close()
            streaming = True
        except Exception:
            streaming = False
        data = {"version": __version__, "streaming_server": streaming,
                "languages": settings()["languages"], "current": current.summary() if current else None}
        return self.send(200, json.dumps(data, ensure_ascii=False), "application/json")

    def api_history(self):
        try:
            with open(os.path.join(DATA_DIR, "historique.jsonl"), encoding="utf-8") as f:
                lines = [json.loads(l) for l in f if l.strip()][-30:]
        except FileNotFoundError:
            lines = []
        return self.send(200, json.dumps(lines[::-1], ensure_ascii=False), "application/json")

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if path not in ("/", "/statut") and not path.startswith("/api/"):
            log(f"← {path[:120]} (client : {self.headers.get('User-Agent', '?')[:40]})")
        try:
            if path == "/manifest.json":
                return self.send(200, json.dumps(MANIFEST), "application/json")
            if path.startswith("/subtitles/"):
                return self.subtitles(path)
            if path.startswith("/sub/"):
                return self.subtitle_file(path)
            if path in ("/", "/statut"):
                return self.status_page()
            if path == "/api/status":
                return self.api_status()
            if path == "/api/history":
                return self.api_history()
            self.send(404, "introuvable", "text/plain")
        except (BrokenPipeError, ConnectionResetError):
            pass

    def subtitles(self, path):
        parts = [urllib.parse.unquote(p) for p in path[len("/subtitles/"):].split("/")]
        kind, media_id = parts[0], parts[1].removesuffix(".json")
        extra = dict(urllib.parse.parse_qsl(parts[2].removesuffix(".json"))) if len(parts) > 2 else {}
        job = get_job(kind, media_id, extra)
        tracks = [{"id": f"smartsync-{lang}", "lang": lang,
                   "url": f"http://127.0.0.1:{PORT}/sub/{job.token}/{lang}.srt"} for lang in job.languages]
        self.send(200, json.dumps({"subtitles": tracks}), "application/json")

    def subtitle_file(self, path):
        _, _, token, fname = path.split("/", 3)
        lang = fname.removesuffix(".srt").removesuffix(".vtt")
        job = jobs_by_token.get(token)
        if job is None:
            log(f"Piste demandée pour une analyse inconnue ({token}) : Smart Sync a redémarré ? Relance l'épisode.")
            srt = "1\n00:00:01,000 --> 00:00:10,000\nSmart Sync a redémarré : relance l'épisode.\n"
            return self.send(200, srt, "application/x-subrip; charset=utf-8")
        job.done.wait(timeout=settings()["wait_seconds"])
        entry = job.results.get(lang)
        if entry is None:
            srt = f"1\n00:00:01,000 --> 00:00:10,000\nSmart Sync : pas de sous-titre ({job.status}).\n"
        else:
            srt = entry["srt"]
        log(f"[{job.media_id}] Stremio a reçu la piste {lang} ({entry['label'] if entry else 'vide'})")
        self.send(200, srt, "application/x-subrip; charset=utf-8")

    def status_page(self):
        lines = [f"Smart Sync {__version__} — en marche", ""]
        for job in list(jobs.values())[-10:]:
            lines.append(f"• {job.extra.get('filename', job.media_id)} — {job.status}")
            for lang, e in job.results.items():
                lines.append(f"    {lang} : {e['label']}")
        return self.send(200, "\n".join(lines), "text/plain; charset=utf-8")


def make_server():
    cfg = settings()
    log(f"Smart Sync {__version__} prêt — langues : {', '.join(cfg['languages'])}")
    log(f"Adresse de l'add-on : http://127.0.0.1:{PORT}/manifest.json")
    log(f"Réglages : {SETTINGS_PATH}")
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    server.daemon_threads = True
    return server


def serve():
    make_server().serve_forever()
