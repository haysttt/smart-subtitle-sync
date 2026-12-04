"""Enchaînement complet : passages audio → parole → correction."""

import json
import time
import urllib.request

from . import align, media, speech

WINDOW_FRACTIONS = [0.06, 0.20, 0.34, 0.48, 0.62, 0.76, 0.90]
WINDOW_LENGTH = 45.0
STREMIO_SERVER = "http://127.0.0.1:11470"
VIDEO_EXT = (".mkv", ".mp4", ".avi", ".m4v", ".mov", ".webm", ".ts")


def listen(media_url, duration=None, log=print):
    """Lit les passages et renvoie [(temps, code-barres de parole), ...]."""
    if duration is None:
        duration, _ = media.probe(media_url)
    starts = [round(duration * f, 1) for f in WINDOW_FRACTIONS]
    t0 = time.time()
    raw = media.read_windows(media_url, starts, WINDOW_LENGTH)
    log(f"  {len(raw)} passages de {WINDOW_LENGTH:.0f} s lus en {time.time() - t0:.1f} s")
    t0 = time.time()
    tracks = [(t, speech.speech_track(samples)) for t, samples in raw]
    log(f"  Parole détectée en {time.time() - t0:.1f} s "
        f"(part de parole par passage : {', '.join(f'{s.mean():.0%}' for _, s in tracks)})")
    return tracks


def active_stremio_stream(server=STREMIO_SERVER):
    """Adresse du fichier vidéo que Stremio est en train de lire (le plus gros du torrent actif)."""
    with urllib.request.urlopen(f"{server}/stats.json", timeout=5) as r:
        stats = json.loads(r.read().decode("utf-8", "replace"))
    engines = stats.values() if isinstance(stats, dict) else stats
    best = None
    for eng in engines:
        ih = eng.get("infoHash")
        for idx, f in enumerate(eng.get("files") or []):
            name, size = f.get("name", ""), f.get("length", 0)
            if name.lower().endswith(VIDEO_EXT) and (best is None or size > best[2]):
                best = (f"{server}/{ih}/{idx}", name, size)
    if best is None:
        raise RuntimeError("Aucune vidéo en cours dans Stremio. Lance un épisode puis réessaie.")
    return best[0], best[1]
