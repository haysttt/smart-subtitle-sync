"""Full chain: audio slices → speech → correction."""

import json
import time
import urllib.request

from . import align, media, speech

WINDOW_FRACTIONS = [0.06, 0.20, 0.34, 0.48, 0.62, 0.76, 0.90]
# Extra slices, in between, when the subtitle comes from another release (case C).
EXTRA_FRACTIONS = [0.02, 0.11, 0.15, 0.27, 0.41, 0.55, 0.69, 0.83, 0.97]
WINDOW_LENGTH = 45.0  # shorter slices load faster but are much less reliable on real audio
STREMIO_SERVER = "http://127.0.0.1:11470"
VIDEO_EXT = (".mkv", ".mp4", ".avi", ".m4v", ".mov", ".webm", ".ts")


def listen(media_url, duration=None, log=print, fractions=None, on_progress=None):
    """Reads the slices and returns [(time, speech barcode), ...].
    `on_progress(tracks_so_far)` is called each time a slice arrives."""
    if duration is None:
        duration, _ = media.probe(media_url)
    starts = [round(duration * f, 1) for f in (fractions or WINDOW_FRACTIONS)]
    t0 = time.time()
    done = {}

    def arrived(start, samples):
        done[start] = speech.speech_track(samples)
        if on_progress:
            on_progress(sorted(done.items()))

    media.read_windows(media_url, starts, WINDOW_LENGTH, on_window=arrived)
    log(f"  {len(starts)} slices of {WINDOW_LENGTH:.0f} s read in {time.time() - t0:.1f} s")
    tracks = sorted(done.items())
    log(f"  speech share per slice: {', '.join(f'{s.mean():.0%}' for _, s in tracks)}")
    return tracks


def active_stremio_stream(server=STREMIO_SERVER):
    """Address of the video Stremio is playing (the largest file of the active torrent)."""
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
        raise RuntimeError("No video playing in Stremio. Start an episode and try again.")
    return best[0], best[1]
