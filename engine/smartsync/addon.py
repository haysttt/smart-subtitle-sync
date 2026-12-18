"""Stremio add-on "Smart Sync": serves automatically re-timed subtitles.

Flow:
  1. When an episode starts, Stremio asks for subtitles. We answer at once with
     one "Smart Sync" track per language, and the analysis starts.
  2. The analysis finds the video in Stremio's streaming server, listens to 7
     slices, downloads OpenSubtitles candidates and re-times each of them.
  3. When Stremio downloads the track, it gets the best re-timed version
     (we wait up to ~20 s; Stremio waits at least 30 s).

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
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import __version__, align, i18n, media, pipeline, subtitles
from .i18n import Text, t

PORT = 47810
OPENSUBTITLES = "https://opensubtitles-v3.strem.io"
if sys.platform == "win32":
    DATA_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "SmartSubtitleSync")
elif sys.platform == "darwin":
    DATA_DIR = os.path.expanduser("~/Library/Application Support/SmartSubtitleSync")
else:
    DATA_DIR = os.path.expanduser("~/.local/share/SmartSubtitleSync")
SETTINGS_PATH = os.path.join(DATA_DIR, "settings.json")
LOG_PATH = os.path.join(DATA_DIR, "log.txt")
HISTORY_PATH = os.path.join(DATA_DIR, "history.jsonl")

# Subtitle language codes used by OpenSubtitles, and the variants they may come as.
LANG_ALIASES = {"fra": {"fra", "fre", "fr"}, "eng": {"eng", "en"}, "spa": {"spa", "spn", "es"},
                "deu": {"deu", "ger", "de"}, "ita": {"ita", "it"}, "por": {"por", "pt"},
                "pob": {"pob", "pt-br"}, "nld": {"nld", "dut", "nl"}, "pol": {"pol", "pl"},
                "tur": {"tur", "tr"}, "rus": {"rus", "ru"}, "ara": {"ara", "ar"}}


def default_settings():
    return {
        "languages": [i18n.DEFAULT_SUBTITLE_LANGUAGE[i18n.system_language()]],
        "ui_language": None,      # None = follow the system
        "max_candidates": 8,
        "wait_seconds": 20,
        "always_on": False,
        "remove_sdh": True,       # remove [sound descriptions], ♪ lyrics ♪ and SPEAKER: labels
    }


def manifest():
    return {
        "id": "community.smartsubtitlesync",
        "version": __version__,
        "name": "Smart Sync",
        "description": t("addon_description"),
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
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def settings():
    s = default_settings()
    try:
        with open(SETTINGS_PATH, encoding="utf-8") as f:
            s.update(json.load(f))
    except (FileNotFoundError, ValueError):
        save_settings(s)
    i18n.set_language(s.get("ui_language"))
    return s


def save_settings(cfg):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
    i18n.set_language(cfg.get("ui_language"))


def current_job():
    return max(jobs.values(), key=lambda j: j.started, default=None)


try:
    import ssl

    import certifi
    SSL_CONTEXT = ssl.create_default_context(cafile=certifi.where())
except ImportError:
    SSL_CONTEXT = None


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


# ------------------------------------------------------------------ analysis

class Job:
    def __init__(self, key, kind, media_id, extra, languages):
        self.key, self.kind, self.media_id, self.extra = key, kind, media_id, extra
        # Short track address with no spaces or special characters: Stremio passes it
        # through its streaming server, which handles encoded file names badly.
        self.token = hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]
        self.languages = languages
        self.done = threading.Event()
        self.results = {}    # language → {"srt": text, "label": ..., "result": ...}
        self.base = {}       # language → (original, re-timed) for preview and fine-tuning
        self.manual_ms = {}  # language → manual offset added by the user
        self.served_early = set()  # languages Stremio downloaded before the analysis finished
        self.served = {}           # language → offset applied in the version Stremio got (None = raw)
        self.parsed = None         # candidates, once downloaded (used by the quick estimate)
        self.status = Text("status_starting")
        self.started = time.time()

    def run(self):
        try:
            self._run()
        except Exception as e:
            self.status = Text("status_error", error=str(e))
            log(f"[{self.media_id}] ERROR {e}\n{traceback.format_exc()}")
        finally:
            self.done.set()

    def _run(self):
        cfg = settings()
        time.sleep(1.5)  # Stremio's 2nd request (size + hash) arrives right after the 1st
        log(f"[{self.media_id}] New video: {self.extra.get('filename', self.media_id)}")

        # Listening starts right away, in parallel with the subtitle downloads.
        listened = {}
        listener = threading.Thread(target=self._listen, args=(listened,), daemon=True)
        listener.start()

        # 1. Candidate subtitles (OpenSubtitles, like Stremio's official add-on).
        self.status = Text("status_searching")
        query = urllib.parse.urlencode({k: v for k, v in self.extra.items()
                                        if k in ("videoHash", "videoSize", "filename")})
        url = f"{OPENSUBTITLES}/subtitles/{self.kind}/{self.media_id}" + (f"/{query}" if query else "") + ".json"
        found = json.loads(http_get(url)).get("subtitles", [])
        candidates = {}
        for lang in self.languages:
            codes = LANG_ALIASES.get(lang, {lang})
            candidates[lang] = [s for s in found if s.get("lang") in codes][: cfg["max_candidates"]]
            log(f"[{self.media_id}] {len(candidates[lang])} '{lang}' subtitle(s) found")

        def download(s):
            try:
                return s.get("id"), decode(http_get(s["url"]))
            except Exception as e:
                log(f"[{self.media_id}] could not download {s.get('id')}: {e}")
                return None

        texts = {}
        with ThreadPoolExecutor(max_workers=8) as pool:
            for lang, subs_list in candidates.items():
                texts[lang] = [x for x in pool.map(download, subs_list) if x]

        # Parse every candidate once. Without sound descriptions when asked (the default):
        # hearing-impaired files are cleaned, and normal files are preferred.
        parsed = {}
        for lang, lst in texts.items():
            parsed[lang] = []
            for sub_id, text in lst:
                try:
                    subs = subtitles.load(text, is_text=True)
                except Exception as e:
                    log(f"[{self.media_id}] candidate {sub_id} unreadable: {e}")
                    continue
                sdh = 0.0
                try:
                    sdh = subtitles.sdh_ratio(subs)
                    if cfg.get("remove_sdh", True):
                        cleaned = subtitles.strip_sdh(subs)
                        if len(cleaned) >= 0.3 * len(subs):  # never strip a file down to almost nothing
                            subs = cleaned
                except Exception as e:
                    log(f"[{self.media_id}] candidate {sub_id}: cleaning skipped ({e})")
                parsed[lang].append((sub_id, subs, sdh))
            if cfg.get("remove_sdh", True):
                parsed[lang].sort(key=lambda c: c[2] > 0.1)  # stable: keeps OpenSubtitles' order otherwise

        # Immediate fallback: the first candidate, already shifted like the previous episode
        # when it comes from the same release and the same batch of subtitles.
        for lang, lst in parsed.items():
            if not lst:
                continue
            prior = previous_episode_offset(self.media_id, self.extra.get("filename"), lang,
                                            [c[0] for c in lst])
            if prior:
                offset, sub_id = prior
                first = next(c[1] for c in lst if c[0] == sub_id)
                shifted = subtitles.apply(first, 1.0, offset)
                self.base[lang] = (first, shifted)
                self.results[lang] = {"srt": shifted.to_string("srt"), "applied": offset,
                                      "label": Text("label_prior", offset=offset), "result": None}
                log(f"[{self.media_id}] {lang}: provisional offset {offset:+.2f} s from the previous episode")
            else:
                first = lst[0][1]
                self.base[lang] = (first, first)
                self.results[lang] = {"srt": first.to_string("srt"), "applied": None,
                                      "label": Text("label_pending"), "result": None}
        self.parsed = parsed
        log(f"[{self.media_id}] subtitles ready after {time.time() - self.started:.1f} s, listening…")

        self.status = Text("status_listening")
        listener.join(timeout=120)
        windows = listened.get("windows")
        if not windows:
            reason = listened.get("error", Text("status_listen_failed"))
            self.status = Text("status_not_synced", reason=reason)
            for entry in self.results.values():
                entry["label"] = Text("status_not_synced", reason=reason)
            log(f"[{self.media_id}] {self.status}")
            return

        # 2. Re-time every candidate, keep the best.
        self.status = Text("status_syncing")
        best = self._pick(parsed, windows)

        # Subtitles from another release (case C) need more slices to find where they differ.
        missing = [lang for lang in parsed if parsed[lang] and lang not in best]
        if missing and listened.get("stream"):
            log(f"[{self.media_id}] no clean match for {', '.join(missing)}: listening to 9 more slices…")
            try:
                windows = windows + pipeline.listen(listened["stream"], listened.get("duration"),
                                                    fractions=pipeline.EXTRA_FRACTIONS,
                                                    log=lambda m: log(f"[{self.media_id}] {m.strip()}"))
                windows.sort(key=lambda w: w[0])
                best.update(self._pick({lang: parsed[lang] for lang in missing}, windows))
            except Exception as e:
                log(f"[{self.media_id}] extra listening failed: {e}")

        for lang in parsed:
            if lang in best:
                sub_id, subs, res = best[lang]
                fixed = subtitles.apply_result(subs, res)
                if res.kind == "C":
                    label = Text("label_parts", n=len(res.segments))
                else:
                    label = {"A": Text("label_offset", offset=res.offset),
                             "B": Text("label_fps", ratio=res.ratio_name, offset=res.offset),
                             "synced": Text("label_synced")}[res.kind]
                got = self.served.get(lang, "never")
                if lang in self.served_early and not (
                        res.kind in ("A", "synced") and got not in (None, "never") and abs(got - res.offset) < 0.25):
                    label = Text("label_reselect", label=label)
                self.base[lang] = (subs, fixed)
                self.results[lang] = {"srt": fixed.to_string("srt"), "label": label, "result": res,
                                      "applied": res.offset if res.kind in ("A", "synced") else None}
                self._save(lang, sub_id, fixed, res)
                log(f"[{self.media_id}] ✅ {lang}: candidate {sub_id} kept, {res.kind} ({res.message}) "
                    f"confidence {res.confidence:.0%}, ready after {time.time() - self.started:.0f} s")
            elif lang in self.results:
                kept = self.results[lang].get("applied")
                if kept is None:
                    self.results[lang]["label"] = Text("label_no_match")
                log(f"[{self.media_id}] ⚠️ {lang}: no candidate could be re-timed, "
                    + ("sending the first one as-is" if kept is None else f"keeping {kept:+.2f} s"))
        self.status = Text("status_done")

    def _pick(self, parsed, windows):
        """Best re-timed candidate per language: {lang: (sub_id, subs, result)}."""
        chosen = {}
        for lang, lst in parsed.items():
            best = None
            for sub_id, subs, sdh in lst:
                try:
                    res = align.estimate(windows, subtitles.dialogue_events(subs))
                except Exception as e:
                    log(f"[{self.media_id}] candidate {sub_id} failed: {e}")
                    continue
                log(f"[{self.media_id}] candidate {sub_id} (sound descriptions {sdh:.0%}) → {res.kind} "
                    f"({res.message}) confidence {res.confidence:.0%} | slices: "
                    + ", ".join(f"{w['t']:.0f}s:{w['offset']:+.2f}{'✓' if w['agrees'] else '·'}" for w in res.windows))
                if not res.fixed:
                    continue
                # Prefer: normal subtitles, a single offset over a piecewise fix, then confidence.
                score = (sdh <= 0.1, res.kind != "C", res.confidence, res.kind == "synced")
                if best is None or score > best[0]:
                    best = (score, sub_id, subs, res)
                if res.kind == "synced" and res.confidence >= 0.9:
                    break  # can't do better
            if best:
                chosen[lang] = best[1:]
        return chosen

    def set_manual(self, lang, ms):
        if lang not in self.base:
            return False
        _, fixed = self.base[lang]
        self.manual_ms[lang] = int(ms)
        shifted = subtitles.apply(fixed, 1.0, ms / 1000) if ms else fixed
        self.results[lang]["srt"] = shifted.to_string("srt")
        log(f"[{self.media_id}] fine-tune {lang}: {ms:+d} ms")
        return True

    def restart(self):
        if not self.done.is_set():
            return False
        self.done.clear()
        self.results, self.base, self.manual_ms, self.served_early = {}, {}, {}, set()
        self.served, self.parsed = {}, None
        self.status, self.started = Text("status_starting"), time.time()
        threading.Thread(target=self.run, daemon=True).start()
        return True

    def summary(self):
        out = {"token": self.token, "media": self.media_id, "title": self.extra.get("filename", self.media_id),
               "status": str(self.status), "done": self.done.is_set(),
               "elapsed": round(time.time() - self.started, 1), "tracks": {}}
        for lang, entry in self.results.items():
            res = entry["result"]
            track = {"label": str(entry["label"]), "manual_ms": self.manual_ms.get(lang, 0),
                     "kind": res.kind if res else None, "fixed": bool(res and res.fixed),
                     "offset": res.offset if res else 0,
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
                out["error"] = Text("status_no_file")
                return
            t0 = time.time()
            out["stream"] = stream
            out["duration"], _ = media.probe(stream)
            out["windows"] = pipeline.listen(stream, out["duration"], on_progress=self._quick, log=lambda m: log(f"[{self.media_id}] {m.strip()}"))
            log(f"[{self.media_id}] listening done in {time.time() - t0:.1f} s")
        except Exception as e:
            log(f"[{self.media_id}] listening failed: {e}")
            out["error"] = Text("status_listen_failed")

    def _quick(self, windows):
        """While slices arrive: as soon as 3 slices agree on one offset for a candidate,
        serve that version right away (the full analysis confirms or improves it later)."""
        if self.done.is_set() or not self.parsed or len(windows) < 3:
            return
        for lang, lst in self.parsed.items():
            entry = self.results.get(lang)
            if not lst or entry is None or entry.get("quick"):
                continue
            for sub_id, subs, sdh in lst[:3]:
                try:
                    res = align.estimate(windows, subtitles.dialogue_events(subs))
                except Exception:
                    continue
                if res.kind in ("A", "synced") and res.agreeing >= 3:
                    fixed = subtitles.apply(subs, 1.0, res.offset)
                    self.base[lang] = (subs, fixed)
                    self.results[lang] = {"srt": fixed.to_string("srt"), "applied": res.offset, "quick": True,
                                          "label": Text("label_quick", offset=res.offset), "result": None}
                    log(f"[{self.media_id}] {lang}: quick result from {len(windows)} slices: "
                        f"{res.offset:+.2f} s (candidate {sub_id}), after {time.time() - self.started:.0f} s")
                    break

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
        folder = os.path.join(DATA_DIR, "corrected")
        os.makedirs(folder, exist_ok=True)
        safe = "".join(c if c.isalnum() or c in "-_." else "_" for c in self.media_id)
        fixed.save(os.path.join(folder, f"{safe}.{lang}.srt"))
        with open(HISTORY_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps({
                "date": datetime.now().isoformat(timespec="seconds"), "media": self.media_id,
                "file": self.extra.get("filename"), "release": release_tag(self.extra.get("filename")),
                "language": lang, "subtitle": sub_id,
                "kind": res.kind, "offset_s": res.offset, "ratio": res.ratio_name,
                "confidence": res.confidence,
            }, ensure_ascii=False) + "\n")


def release_tag(filename):
    """The release part of a file name, e.g. "1080p AMZN WEB-DL x265 t3nzin" from
    "Show - S01E05 - Title (1080p AMZN WEB-DL x265 t3nzin).mkv". Same tag = same release."""
    import re
    groups = re.findall(r"[\(\[]([^()\[\]]{6,})[\)\]]", filename or "")
    return groups[-1].strip().lower() if groups else ""


def previous_episode_offset(media_id, filename, lang, sub_ids):
    """Offset found for an earlier episode of the same series, same release, with a subtitle
    from the same batch (OpenSubtitles ids close to each other). Returns (offset, sub_id) or None."""
    series, tag = media_id.split(":")[0], release_tag(filename)
    if ":" not in media_id or not tag:
        return None
    try:
        with open(HISTORY_PATH, encoding="utf-8") as f:
            history = [json.loads(line) for line in f if line.strip()]
    except (FileNotFoundError, ValueError):
        return None
    for h in reversed(history):
        if (h.get("media", "").split(":")[0] == series and h.get("media") != media_id
                and h.get("language") == lang and h.get("kind") in ("A", "synced")
                and release_tag(h.get("file")) == tag):
            for sub_id in sub_ids:
                try:
                    if abs(int(sub_id) - int(h.get("subtitle"))) <= 50:
                        return h.get("offset_s", 0.0), sub_id
                except (TypeError, ValueError):
                    continue
    return None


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
            job.extra.update(extra)  # Stremio's 2nd request brings size and hash
        return job


def srt_message(text):
    return f"1\n00:00:01,000 --> 00:00:10,000\n{text}\n"


# ------------------------------------------------------------------ HTTP

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, code, body, ctype):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        if not self.path.startswith("/api/"):  # the API stays private: no access from web pages
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self):
        if self.path.startswith("/api/"):
            return self.send(403, b"", "text/plain")
        self.send(204, b"", "text/plain")

    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        if self.headers.get("X-SmartSync") != "1":
            return self.send(403, "forbidden", "text/plain")
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0)) or 0) or b"{}")
        except ValueError:
            return self.send(400, "invalid JSON", "text/plain")
        job = jobs_by_token.get(body.get("token", ""))
        if path == "/api/offset" and job:
            ok = job.set_manual(body.get("lang", job.languages[0]), int(body.get("ms", 0)))
            return self.send(200 if ok else 404, json.dumps({"ok": ok}), "application/json")
        if path == "/api/resync" and job:
            return self.send(200, json.dumps({"ok": job.restart()}), "application/json")
        if path == "/api/settings":
            cfg = settings()
            if isinstance(body.get("languages"), list) and body["languages"]:
                cfg["languages"] = [str(x) for x in body["languages"]][:4]
            if "remove_sdh" in body:
                cfg["remove_sdh"] = bool(body["remove_sdh"])
            if "ui_language" in body:
                cfg["ui_language"] = body["ui_language"] if body["ui_language"] in i18n.SUPPORTED else None
            save_settings(cfg)
            return self.send(200, json.dumps(cfg), "application/json")
        self.send(404, json.dumps({"ok": False}), "application/json")

    def api_status(self):
        current = current_job()
        try:
            urllib.request.urlopen(f"{pipeline.STREMIO_SERVER}/settings", timeout=1).close()
            streaming = True
        except Exception:
            streaming = False
        data = {"version": __version__, "streaming_server": streaming,
                "languages": settings()["languages"], "remove_sdh": settings().get("remove_sdh", True),
                "current": current.summary() if current else None}
        return self.send(200, json.dumps(data, ensure_ascii=False), "application/json")

    def api_history(self):
        try:
            with open(HISTORY_PATH, encoding="utf-8") as f:
                lines = [json.loads(line) for line in f if line.strip()][-30:]
        except FileNotFoundError:
            lines = []
        return self.send(200, json.dumps(lines[::-1], ensure_ascii=False), "application/json")

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if path not in ("/", "/status") and not path.startswith("/api/"):
            log(f"← {path[:120]} (client: {self.headers.get('User-Agent', '?')[:40]})")
        try:
            if path == "/manifest.json":
                return self.send(200, json.dumps(manifest(), ensure_ascii=False), "application/json")
            if path.startswith("/subtitles/"):
                return self.subtitles(path)
            if path.startswith("/sub/"):
                return self.subtitle_file(path)
            if path in ("/", "/status"):
                return self.status_page()
            if path == "/api/status":
                return self.api_status()
            if path == "/api/history":
                return self.api_history()
            self.send(404, "not found", "text/plain")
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
            log(f"Track requested for an unknown analysis ({token}): Smart Sync restarted?")
            return self.send(200, srt_message(t("sub_restarted")), "application/x-subrip; charset=utf-8")
        job.done.wait(timeout=settings()["wait_seconds"])
        entry = job.results.get(lang)
        if not job.done.is_set():
            job.served_early.add(lang)  # the final version may need a re-select
            job.served[lang] = entry.get("applied") if entry else None
        srt = entry["srt"] if entry else srt_message(t("sub_none", status=job.status))
        log(f"[{job.media_id}] Stremio received the {lang} track ({entry['label'] if entry else 'empty'})")
        self.send(200, srt, "application/x-subrip; charset=utf-8")

    def status_page(self):
        lines = [f"Smart Sync {__version__} — running", ""]
        for job in list(jobs.values())[-10:]:
            lines.append(f"• {job.extra.get('filename', job.media_id)} — {job.status}")
            for lang, e in job.results.items():
                lines.append(f"    {lang}: {e['label']}")
        return self.send(200, "\n".join(lines), "text/plain; charset=utf-8")


def make_server():
    cfg = settings()
    log(f"Smart Sync {__version__} ready — subtitle languages: {', '.join(cfg['languages'])}, "
        f"interface: {i18n.language()}")
    log(f"Add-on address: http://127.0.0.1:{PORT}/manifest.json")
    log(f"Settings: {SETTINGS_PATH}")
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    server.daemon_threads = True
    return server


def serve():
    make_server().serve_forever()
