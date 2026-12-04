"""Fabrique un faux film pour tester le moteur sans vrai film.

Les dialogues sont simulés par un son voisé (fondamentale + harmoniques,
rythme de syllabes) sur un fond de bruit et de « musique ». La piste de
sous-titres intégrée suit les dialogues, avec un peu d'imprécision comme
dans un vrai fichier.

  python make_synthetic_film.py SORTIE.mkv [durée en minutes]
"""

import os
import subprocess
import sys
import tempfile
import wave

import numpy as np

SR = 16000
rng = np.random.default_rng(42)


def voice(duration):
    t = np.arange(int(duration * SR)) / SR
    f0 = rng.uniform(100, 210) * (1 + 0.08 * np.sin(2 * np.pi * rng.uniform(0.3, 0.8) * t))
    phase = 2 * np.pi * np.cumsum(f0) / SR
    sig = sum(np.sin(k * phase) / k ** 1.2 for k in range(1, 18))
    syllables = 0.5 + 0.5 * np.sin(2 * np.pi * rng.uniform(3.5, 6) * t) ** 2
    return sig * syllables * np.hanning(len(t)) ** 0.1


def main(out, minutes=20):
    total = minutes * 60
    audio = 0.02 * rng.standard_normal(total * SR)                   # bruit de fond
    t = np.arange(total * SR) / SR
    music = 0.04 * (np.sin(2 * np.pi * 110 * t) + np.sin(2 * np.pi * 164.8 * t)) \
        * (np.sin(2 * np.pi * t / 240) > 0.6)                         # nappes musicales par moments
    audio += music

    events, cursor = [], 5.0
    while cursor < total - 10:
        cursor += rng.choice([rng.uniform(0.4, 3), rng.uniform(5, 25)], p=[0.8, 0.2])
        length = rng.uniform(0.8, 4.5)
        if cursor + length > total - 5:
            break
        a = int(cursor * SR)
        audio[a:a + int(length * SR)] += 0.3 * voice(length)
        jitter = rng.normal(0, 0.12, 2)
        events.append((cursor + jitter[0], cursor + length + 0.3 + jitter[1]))
        cursor += length

    pcm = np.clip(audio / np.abs(audio).max() * 0.9 * 32767, -32768, 32767).astype(np.int16)
    tmp = tempfile.mkdtemp()
    wav, srt = os.path.join(tmp, "a.wav"), os.path.join(tmp, "s.srt")
    with wave.open(wav, "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(SR), w.writeframes(pcm.tobytes())

    def fmt(s):
        ms = int(round(max(s, 0) * 1000))
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"

    with open(srt, "w", encoding="utf-8") as f:
        for i, (s, e) in enumerate(events, 1):
            f.write(f"{i}\n{fmt(s)} --> {fmt(e)}\nRéplique {i}\n\n")

    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=black:s=160x90:r=1:d={total}",
                    "-i", wav, "-i", srt, "-map", "0", "-map", "1", "-map", "2",
                    "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", "-c:s", "srt",
                    "-metadata:s:s:0", "language=eng", "-shortest", out], check=True)
    print(f"{out} : {minutes} min, {len(events)} répliques")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 20)
