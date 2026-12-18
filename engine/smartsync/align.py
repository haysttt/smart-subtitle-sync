"""Computing the correction: slide the subtitle barcode over the speech
barcode, slice by slice, until they line up.

Model: time in the video = subtitle time × scale + offset.
  - case A: scale = 1, only the offset changes;
  - case B: scale = a known frame-rate ratio (25 / 23.976, etc.);
  - case C: the slices agree on no single pair (scenes cut or added).
"""

from dataclasses import dataclass, field

import numpy as np

from .speech import FRAME, subtitle_track

# Common frame-rate ratios between two releases of the same video.
FPS_RATIOS = {
    "none": 1.0,
    "25 → 23.976": 25 / 23.976,
    "23.976 → 25": 23.976 / 25,
    "24 → 23.976": 24 / 23.976,
    "23.976 → 24": 23.976 / 24,
    "25 → 24": 25 / 24,
    "24 → 25": 24 / 25,
}

AGREE = 0.50       # two slices "agree" if their offsets differ by less than 500 ms
                   # (real subtitles are timed by hand: ±0.3 s between slices is normal)
# Constant bias of the method, measured on the benchmark (synthetic film: −0.10 s;
# real episode: −0.12 s): the raw estimate places lines slightly too early.
BIAS = 0.12

MIN_SHARPNESS = 0.15  # peak sharp enough to be trusted (the real safeguard: agreement between slices)


@dataclass
class Result:
    kind: str                 # "A", "B", "C", "synced" or "insufficient"
    scale: float = 1.0
    offset: float = 0.0       # seconds
    ratio_name: str = "none"
    confidence: float = 0.0   # 0 to 1
    usable: int = 0           # usable slices
    agreeing: int = 0         # slices that agree with the chosen correction
    message: str = ""
    windows: list = field(default_factory=list)
    # Case C fixed piece by piece: [(start in stretched subtitle time, offset), ...]
    segments: list = field(default_factory=list)

    @property
    def fixed(self):
        return self.kind in ("A", "B", "synced") or (self.kind == "C" and bool(self.segments))


def _xcorr(u, v):
    """Match score of v slid along u ("valid" mode), via FFT."""
    n = len(u) + len(v)
    size = 1 << (n - 1).bit_length()
    fu = np.fft.rfft(u, size)
    fv = np.fft.rfft(v[::-1], size)
    full = np.fft.irfft(fu * fv, size)[: n - 1]
    return full[len(v) - 1: len(u)]


def window_scores(speech, t_audio, events, scale, search):
    """Score curve as a function of the offset, for one slice.

    Returns (offsets, scores): offset = video time − stretched subtitle time.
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
    """Best offset and sharpness of the peak.

    Sharpness = height of the peak above the best rival more than one second
    away, relative to the spread of the scores. 0 = two equal peaks.
    """
    i = int(np.argmax(scores))
    spread = scores.std() or 1.0
    far = np.abs(offsets - offsets[i]) > 1.0
    rival = scores[far].max() if far.any() else np.median(scores)
    return offsets[i], (scores[i] - rival) / spread


def _consensus(measures):
    """Largest group of slices that agree on the same offset."""
    good = [m for m in measures if m["sharpness"] >= MIN_SHARPNESS]
    best_group = []
    for m in good:
        group = [x for x in good if abs(x["offset"] - m["offset"]) < AGREE]
        if (len(group), sum(x["sharpness"] for x in group)) > \
           (len(best_group), sum(x["sharpness"] for x in best_group)):
            best_group = group
    return best_group


def _rival_groups(measures, group):
    """Slices outside the main group that agree with each other (within 1.5 s): a sign that
    part of the video really has another offset (case C). Slices that agree with nobody are
    just noise (music, effects, a scene without subtitles) and say nothing about the release."""
    good = [m for m in measures if m["sharpness"] >= MIN_SHARPNESS and m not in group]
    return [m for m in good
            if any(x is not m and abs(x["offset"] - m["offset"]) < 1.5 for x in good)]


def _refine(group, span=0.5):
    """Refines the offset to 10 ms by adding up the curves of the agreeing slices
    (searched within `span` seconds of their median)."""
    center = float(np.median([m["offset"] for m in group]))
    total = {}
    for m in group:
        offsets, scores = m["curve"]
        keep = np.abs(offsets - center) <= span
        curve = (scores[keep] - scores.mean()) / (scores.std() or 1.0)
        for k, value in zip(np.round(offsets[keep] / FRAME).astype(int), curve):
            total[int(k)] = total.get(int(k), 0.0) + float(value)
    return max(total, key=total.get) * FRAME


def _runs(measures):
    """Groups slices, in time order, into runs that share the same offset.
    Lone slices that agree with nobody are treated as noise and dropped."""
    good = sorted((m for m in measures if m["sharpness"] >= MIN_SHARPNESS), key=lambda m: m["t"])
    runs = []
    for m in good:
        if runs and abs(m["offset"] - np.median([x["offset"] for x in runs[-1]])) < AGREE:
            runs[-1].append(m)
        else:
            runs.append([m])
    runs = [r for r in runs if len(r) >= 2 or r[0]["sharpness"] >= 1.0]
    merged = []
    for r in runs:  # neighbours that agree again once the noise is gone
        # Releases differ by whole scenes (seconds); parts closer than 1.5 s are the same part.
        if merged and abs(np.median([x["offset"] for x in r])
                          - np.median([x["offset"] for x in merged[-1]])) < 1.5:
            merged[-1].extend(r)
        else:
            merged.append(r)
    return merged


def _piecewise(measures, events, scale, length):
    """Case C: the subtitle was made for another release (scenes added or cut).
    Finds the offset of each part and where it changes. Returns (segments, slices used)
    or (None, 0) when the slices don't tell a clear story."""
    runs = _runs(measures)
    if len(runs) < 2:
        return None, 0
    used = sum(len(r) for r in runs)
    if used < 0.6 * len(measures):
        return None, 0

    offsets = [_refine(r, span=1.6) + BIAS for r in runs]
    starts = sorted(s * scale for s, _ in events)
    segments = [(float("-inf"), offsets[0])]
    for i in range(len(runs) - 1):
        # The change happens somewhere between the last slice of this run and the first
        # of the next one: put it in the longest pause between subtitle lines there.
        lo = runs[i][-1]["t"] + length - offsets[i]
        hi = runs[i + 1][0]["t"] - offsets[i + 1]
        lo, hi = min(lo, hi), max(lo, hi)
        best, cut = -1.0, (lo + hi) / 2
        for a, b in zip(starts, starts[1:]):
            if lo <= (a + b) / 2 <= hi and b - a > best:
                best, cut = b - a, (a + b) / 2
        segments.append((cut, offsets[i + 1]))
    return segments, used


def estimate(windows, events, search=90.0):
    """`windows`: list of (start time in the video, speech barcode)."""
    # Passages sans parole, ou « tout parole » (musique, bruit) : inutilisables.
    windows = [(t, s) for t, s in windows if len(s) > 1000 and 0.05 < s.mean() < 0.85]
    if len(windows) < 3:
        return Result("insufficient", usable=len(windows),
                      message="Not enough speech detected in the slices read.")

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
        return Result("insufficient", usable=usable, windows=detail,
                      message="Too few subtitle lines over the slices read.")

    ratio = n_group / usable
    # Case C only when other slices agree on another offset; scattered noise doesn't count.
    rivals = _rival_groups(measures, group)
    if n_group < 3 or (ratio < 0.6 and len(rivals) >= 2) or len(rivals) >= n_group:
        # Case C: try a correction piece by piece, at every frame-rate ratio.
        length = max(len(s) for _, s in windows) * FRAME
        best = None
        for _, _, c_name, c_scale, c_measures, _ in candidates:
            segments, used = _piecewise(c_measures, events, c_scale, length)
            if segments and (best is None or used > best[0]):
                best = (used, c_name, c_scale, segments, len(c_measures))
        if best:
            used, c_name, c_scale, segments, n = best
            return Result("C", scale=c_scale, ratio_name=c_name, segments=segments,
                          offset=round(segments[0][1], 3), usable=n, agreeing=used,
                          confidence=round(used / n * 0.8, 2), windows=detail,
                          message=f"Different release: re-timed in {len(segments)} parts "
                                  f"({', '.join(f'{o:+.2f} s' for _, o in segments)}).")
        return Result("C", usable=usable, agreeing=n_group, windows=detail,
                      confidence=round(ratio, 2),
                      message="The slices don't agree on a single offset: the subtitle was "
                              "probably made for another release (scenes cut or added).")

    offset = _refine(group) + BIAS
    sharp = np.mean([m["sharpness"] for m in group])
    clean = n_group / max(1, n_group + len(rivals))  # noise slices don't lower confidence much
    confidence = round(float(min(1.0, 0.5 * ratio + 0.5 * clean) * min(1.0, 0.5 + sharp)), 2)

    if scale == 1.0 and abs(offset) < 0.15:
        kind, msg = "synced", "Already in sync (< 150 ms)."
        offset = 0.0  # leave a good subtitle untouched
    elif scale == 1.0:
        kind, msg = "A", f"Constant offset of {offset:+.2f} s."
    else:
        kind, msg = "B", f"Frame-rate drift ({name}) and offset of {offset:+.2f} s."

    return Result(kind, scale=scale, offset=round(offset, 3), ratio_name=name,
                  confidence=confidence, usable=usable, agreeing=n_group,
                  message=msg, windows=detail)
