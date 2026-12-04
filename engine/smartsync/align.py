"""Calcul de la correction : on fait coïncider le code-barres des sous-titres
avec celui de la parole, passage par passage.

Modèle : temps dans le film = temps du sous-titre × étirement + décalage.
  - cas A : étirement = 1, seul le décalage change ;
  - cas B : étirement = un rapport de cadence connu (25 / 23,976, etc.) ;
  - cas C : les passages ne s'accordent sur aucun couple (coupures / scènes en plus).
"""

from dataclasses import dataclass, field

import numpy as np

from .speech import FRAME, subtitle_track

# Rapports de cadence courants entre deux versions d'un même film.
FPS_RATIOS = {
    "aucun": 1.0,
    "25 → 23,976": 25 / 23.976,
    "23,976 → 25": 23.976 / 25,
    "24 → 23,976": 24 / 23.976,
    "23,976 → 24": 23.976 / 24,
    "25 → 24": 25 / 24,
    "24 → 25": 24 / 25,
}

AGREE = 0.30       # deux passages « d'accord » si leurs décalages diffèrent de moins de 300 ms
# Biais constant de la méthode, mesuré au banc P1 (faux film : −0,10 s ;
# From S01E01 : −0,12 s) : le moteur recale les répliques un peu trop tôt.
BIAS = 0.12

MIN_SHARPNESS = 0.15  # pic assez net pour être cru (le vrai garde-fou : l'accord entre passages)


@dataclass
class Result:
    kind: str                 # "A", "B", "C", "déjà calé" ou "insuffisant"
    scale: float = 1.0
    offset: float = 0.0       # secondes
    ratio_name: str = "aucun"
    confidence: float = 0.0   # 0 à 1
    usable: int = 0           # passages exploitables
    agreeing: int = 0         # passages d'accord avec la correction retenue
    message: str = ""
    windows: list = field(default_factory=list)


def _xcorr(u, v):
    """Score de correspondance de v glissé le long de u (mode « valid »), par FFT."""
    n = len(u) + len(v)
    size = 1 << (n - 1).bit_length()
    fu = np.fft.rfft(u, size)
    fv = np.fft.rfft(v[::-1], size)
    full = np.fft.irfft(fu * fv, size)[: n - 1]
    return full[len(v) - 1: len(u)]


def window_scores(speech, t_audio, events, scale, search):
    """Courbe de score en fonction du décalage pour un passage.

    Renvoie (décalages, scores) : décalage = temps film − temps sous-titre étiré.
    """
    length = len(speech) * FRAME
    ts0 = t_audio - search
    u = subtitle_track(events, ts0, t_audio + length + search, scale)
    if len(u) <= len(speech) or u.sum() == 0:
        return None
    v = speech - speech.mean()
    u = u - u.mean()
    scores = _xcorr(u, v)
    offsets = search - np.arange(len(scores)) * FRAME
    return offsets, scores


def _best(offsets, scores):
    """Meilleur décalage et netteté du pic.

    Netteté = hauteur du pic au-dessus du meilleur concurrent situé à plus
    d'une seconde, rapportée à la dispersion des scores. 0 = deux pics à égalité.
    """
    i = int(np.argmax(scores))
    spread = scores.std() or 1.0
    far = np.abs(offsets - offsets[i]) > 1.0
    rival = scores[far].max() if far.any() else np.median(scores)
    return offsets[i], (scores[i] - rival) / spread


def _consensus(measures):
    """Plus grand groupe de passages qui s'accordent sur le même décalage."""
    good = [m for m in measures if m["sharpness"] >= MIN_SHARPNESS]
    best_group = []
    for m in good:
        group = [x for x in good if abs(x["offset"] - m["offset"]) < AGREE]
        if (len(group), sum(x["sharpness"] for x in group)) > \
           (len(best_group), sum(x["sharpness"] for x in best_group)):
            best_group = group
    return best_group


def _refine(group):
    """Affine le décalage à 10 ms près en additionnant les courbes des passages d'accord."""
    center = float(np.median([m["offset"] for m in group]))
    total = {}
    for m in group:
        offsets, scores = m["curve"]
        keep = np.abs(offsets - center) <= 0.5
        curve = (scores[keep] - scores.mean()) / (scores.std() or 1.0)
        for k, value in zip(np.round(offsets[keep] / FRAME).astype(int), curve):
            total[int(k)] = total.get(int(k), 0.0) + float(value)
    return max(total, key=total.get) * FRAME


def estimate(windows, events, search=90.0):
    """`windows` : liste de (temps de début dans le film, code-barres de parole)."""
    # Passages sans parole, ou « tout parole » (musique, bruit) : inutilisables.
    windows = [(t, s) for t, s in windows if len(s) > 1000 and 0.05 < s.mean() < 0.85]
    if len(windows) < 3:
        return Result("insuffisant", usable=len(windows),
                      message="Pas assez de parole détectée dans les passages lus.")

    candidates = []
    for name, scale in FPS_RATIOS.items():
        measures = []
        for t, speech in windows:
            ws = window_scores(speech, t, events, scale, search)
            if ws is None:
                continue
            offset, sharpness = _best(*ws)
            measures.append({"t": t, "offset": float(offset), "sharpness": float(sharpness), "curve": ws})
        group = _consensus(measures)
        candidates.append((len(group), sum(m["sharpness"] for m in group), name, scale, measures, group))

    candidates.sort(key=lambda c: (c[0], c[1]), reverse=True)
    n_group, _, name, scale, measures, group = candidates[0]
    usable = len(measures)
    detail = [{"t": round(m["t"], 1), "offset": round(m["offset"], 2),
               "sharpness": round(m["sharpness"], 1), "agrees": m in group} for m in measures]

    if usable < 3:
        return Result("insuffisant", usable=usable, windows=detail,
                      message="Trop peu de répliques face aux passages lus.")

    ratio = n_group / usable
    if n_group < 3 or ratio < 0.6:
        return Result("C", usable=usable, agreeing=n_group, windows=detail,
                      confidence=round(ratio, 2),
                      message="Les passages ne s'accordent sur aucun décalage unique : "
                              "sous-titre probablement fait pour une autre version (scènes coupées "
                              "ou ajoutées). Correction par morceaux prévue au prochain jalon.")

    offset = _refine(group) + BIAS
    sharp = np.mean([m["sharpness"] for m in group])
    confidence = round(float(ratio * min(1.0, 0.5 + sharp)), 2)

    if scale == 1.0 and abs(offset) < 0.15:
        kind, msg = "déjà calé", "Le sous-titre est déjà synchronisé (écart < 150 ms)."
        offset = 0.0  # on ne touche pas à un sous-titre déjà bon
    elif scale == 1.0:
        kind, msg = "A", f"Décalage constant de {offset:+.2f} s."
    else:
        kind, msg = "B", f"Dérive de cadence ({name}) et décalage de {offset:+.2f} s."

    return Result(kind, scale=scale, offset=round(offset, 3), ratio_name=name,
                  confidence=confidence, usable=usable, agreeing=n_group,
                  message=msg, windows=detail)
