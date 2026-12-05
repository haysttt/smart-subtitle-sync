"""Speech detection: turns audio into a speech / silence "barcode".

Resolution: one cell every 10 ms.
"""

import numpy as np

from .media import SAMPLE_RATE

FRAME = 0.01  # secondes par case

try:
    import webrtcvad
except ImportError:  # fallback if the library is missing
    webrtcvad = None


def speech_track(samples, aggressiveness=3):
    """Returns an array of 0/1, one value per 10 ms slice."""
    step = int(SAMPLE_RATE * FRAME)  # 160 samples
    n = len(samples) // step
    if n == 0:
        return np.zeros(0, dtype=np.float32)
    samples = samples[: n * step]

    if webrtcvad is not None:
        vad = webrtcvad.Vad(aggressiveness)
        raw = samples.tobytes()
        flags = np.fromiter(
            (vad.is_speech(raw[i * step * 2:(i + 1) * step * 2], SAMPLE_RATE) for i in range(n)),
            dtype=np.float32, count=n,
        )
    else:
        frames = samples.reshape(n, step).astype(np.float32)
        energy = np.log10((frames ** 2).mean(axis=1) + 1.0)
        flags = (energy > np.percentile(energy, 60)).astype(np.float32)

    # Light smoothing: fill the tiny gaps (< 200 ms) between words.
    kernel = np.ones(21, dtype=np.float32) / 21
    return (np.convolve(flags, kernel, mode="same") > 0.3).astype(np.float32)


def subtitle_track(events, t_start, t_end, scale=1.0):
    """Subtitle barcode between t_start and t_end (in seconds).

    `events`: list of (start, end) in seconds, in subtitle-file time.
    `scale`: stretch applied to the times before placing them.
    """
    n = int(round((t_end - t_start) / FRAME))
    track = np.zeros(max(n, 0), dtype=np.float32)
    for start, end in events:
        a = int((start * scale - t_start) / FRAME)
        b = int((end * scale - t_start) / FRAME)
        if b <= 0 or a >= n:
            continue
        track[max(a, 0):min(b, n)] = 1.0
    return track
