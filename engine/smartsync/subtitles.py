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
