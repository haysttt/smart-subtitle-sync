"""Détection de parole : transforme l'audio en « code-barres » parole / silence.

Résolution : une case toutes les 10 ms.
"""

import numpy as np

from .media import SAMPLE_RATE

FRAME = 0.01  # secondes par case

try:
    import webrtcvad
except ImportError:  # repli si la bibliothèque n'est pas installée
    webrtcvad = None


def speech_track(samples, aggressiveness=3):
    """Renvoie un tableau de 0/1, une valeur par tranche de 10 ms."""
    step = int(SAMPLE_RATE * FRAME)  # 160 échantillons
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

    # Lissage léger : on bouche les micro-trous (< 200 ms) entre deux mots.
    kernel = np.ones(21, dtype=np.float32) / 21
    return (np.convolve(flags, kernel, mode="same") > 0.3).astype(np.float32)


def subtitle_track(events, t_start, t_end, scale=1.0):
    """Code-barres des sous-titres entre t_start et t_end (en secondes).

    `events` : liste de (début, fin) en secondes, temps du fichier de sous-titres.
    `scale` : étirement appliqué aux temps avant de les placer.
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
