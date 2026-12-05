"""Media access: duration, reading audio slices, built-in subtitle tracks.

The media can be a local file or an HTTP address (Stremio's streaming
server on 127.0.0.1:11470 accepts range requests, so a slice can be read
without downloading the whole file).
"""

import json
import os
import shutil
import sys
import subprocess
from concurrent.futures import ThreadPoolExecutor

import numpy as np

SAMPLE_RATE = 16000

# On Windows every FFmpeg call would open a console window: hide it.
NO_WINDOW = {"creationflags": 0x08000000} if sys.platform == "win32" else {}


def tool(name):
    for candidate in (shutil.which(name), f"/opt/homebrew/bin/{name}", f"/usr/local/bin/{name}",
                      shutil.which(name + ".exe")):
        if candidate and os.path.exists(candidate):
            return candidate
    raise RuntimeError(f"{name} introuvable : installe FFmpeg (brew install ffmpeg)")


def probe(media):
    """Duration in seconds and list of text subtitle tracks."""
    out = subprocess.run(
        [tool("ffprobe"), "-v", "error", "-show_entries",
         "format=duration:stream=index,codec_type,codec_name:stream_tags=language,title",
         "-of", "json", media],
        capture_output=True, text=True, timeout=120, **NO_WINDOW,
    )
    info = json.loads(out.stdout or "{}")
    duration = float(info.get("format", {}).get("duration", 0))
    text_codecs = {"subrip", "ass", "ssa", "webvtt", "mov_text", "text"}
    subs = [
        {
            "index": s["index"],
            "codec": s.get("codec_name"),
            "language": s.get("tags", {}).get("language", "und"),
            "title": s.get("tags", {}).get("title", ""),
        }
        for s in info.get("streams", [])
        if s.get("codec_type") == "subtitle" and s.get("codec_name") in text_codecs
    ]
    return duration, subs


def read_audio(media, start, length):
    """Reads `length` seconds of audio from `start`, mono 16 kHz (int16)."""
    proc = subprocess.run(
        [tool("ffmpeg"), "-v", "error", "-ss", f"{max(0.0, start):.3f}", "-i", media,
         "-t", f"{length:.3f}", "-vn", "-sn", "-dn", "-ac", "1", "-ar", str(SAMPLE_RATE),
         "-f", "s16le", "-"],
        capture_output=True, timeout=300, **NO_WINDOW,
    )
    return np.frombuffer(proc.stdout, dtype=np.int16)


def read_windows(media, starts, length, parallel=3):
    """Reads several slices in parallel. Returns [(start, samples), ...]."""
    with ThreadPoolExecutor(max_workers=parallel) as pool:
        results = list(pool.map(lambda s: read_audio(media, s, length), starts))
    return list(zip(starts, results))


def extract_subtitle(media, stream_index, out_path):
    """Extracts a built-in subtitle track as SRT.

    Note: on a torrent this reads the whole file.
    """
    subprocess.run(
        [tool("ffmpeg"), "-v", "error", "-y", "-i", media, "-map", f"0:{stream_index}",
         "-c:s", "srt", out_path],
        check=True, capture_output=True, timeout=3600, **NO_WINDOW,
    )
    return out_path
