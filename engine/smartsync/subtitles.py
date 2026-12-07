"""Reading, correcting and writing subtitle files (SRT, VTT, ASS…)."""

import copy

import pysubs2


def load(path_or_text, is_text=False):
    if is_text:
        return pysubs2.SSAFile.from_string(path_or_text)
    try:
        return pysubs2.load(path_or_text, encoding="utf-8")
    except UnicodeDecodeError:
        return pysubs2.load(path_or_text, encoding="latin-1")


def dialogue_events(subs):
    """(start, end) in seconds of the dialogue lines, without empty lines or comments."""
    events = []
    for line in subs:
        if line.is_comment or not line.plaintext.strip():
            continue
        events.append((line.start / 1000.0, line.end / 1000.0))
    return events


def apply(subs, scale, offset):
    """Corrected copy: new time = old time × scale + offset (in seconds).

    The original file is never modified.
    """
    fixed = copy.deepcopy(subs)
    for line in fixed:
        line.start = max(0, int(round(line.start * scale + offset * 1000)))
        line.end = max(line.start + 1, int(round(line.end * scale + offset * 1000)))
    return fixed


def apply_result(subs, res):
    """Corrected copy for an alignment result: one offset, or one per part (case C)."""
    if not res.segments:
        return apply(subs, res.scale, res.offset)
    fixed = copy.deepcopy(subs)
    for line in fixed:
        t = line.start / 1000 * res.scale
        offset = res.segments[0][1]
        for start, off in res.segments:
            if t >= start:
                offset = off
        line.start = max(0, int(round((t + offset) * 1000)))
        line.end = max(line.start + 1, int(round((line.end / 1000 * res.scale + offset) * 1000)))
    return fixed


# ----------------------------------------------------------------- SDH / hearing-impaired

import re  # noqa: E402

_BRACKETS = re.compile(r"\[[^\]]*\]|\([^)]*\)|\{\*[^}]*\}|（[^）]*）")
_MUSIC = re.compile(r"[♪♫#]+[^♪♫#\n]*[♪♫#]*|[♪♫]")
# "JOHN:", "MAN 2:", "NARRATOR (V.O.):" at the start of a line, uppercase only
_SPEAKER = re.compile(r"^(\s*-?\s*)[A-ZÀ-ÖØ-Þ][A-ZÀ-ÖØ-Þ0-9 .'’-]{1,30}:\s+", re.M)
_TAGS = re.compile(r"\{[^}]*\}")


def _sdh_parts(text):
    """How much of a line is sound description (0 to 1), from its plain text."""
    plain = _TAGS.sub("", text).replace("\\N", "\n").strip()
    if not plain:
        return 0.0
    removed = _MUSIC.sub("", _BRACKETS.sub("", plain))
    removed = _SPEAKER.sub(r"\1", removed)
    kept = re.sub(r"[\s\-–—:.,!?…]", "", removed)
    total = re.sub(r"[\s\-–—:.,!?…]", "", plain)
    return 1 - len(kept) / len(total) if total else 0.0


def sdh_ratio(subs):
    """Share of lines that contain sound descriptions: ~0 for normal subtitles,
    often 0.2 or more for hearing-impaired (SDH) ones."""
    lines = [line for line in subs if not line.is_comment and line.plaintext.strip()]
    if not lines:
        return 0.0
    return sum(1 for line in lines if _sdh_parts(line.text) > 0.05) / len(lines)


def strip_sdh(subs):
    """Copy without sound descriptions: [dog barking], (music fades), ♪ lyrics ♪,
    and speaker labels like "JOHN:". Lines left empty are removed."""
    clean = copy.deepcopy(subs)
    kept = []
    for line in clean:
        if line.is_comment:
            continue
        rows = []
        for row in line.text.split("\\N"):
            row = _BRACKETS.sub("", row)
            row = _MUSIC.sub("", row)
            row = _SPEAKER.sub(r"\1", row)
            row = re.sub(r"\s{2,}", " ", row).strip()
            row = re.sub(r"\s+([.,…])", r"\1", row)
            if re.fullmatch(r"[-–—\s.,:;!?…]*", _TAGS.sub("", row)):
                continue  # nothing left but punctuation or tags
            rows.append(row)
        if rows:
            # a lone "- " left at the start of a single remaining row is noise
            if len(rows) == 1:
                rows[0] = re.sub(r"^(\{[^}]*\})*\s*[-–—]\s*", lambda m: m.group(1) or "", rows[0])
            line.text = "\\N".join(rows)
            kept.append(line)
    clean.events = kept
    return clean
