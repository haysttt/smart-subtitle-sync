"""Lecture, correction et écriture des fichiers de sous-titres (SRT, VTT, ASS…)."""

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
    """(début, fin) en secondes des répliques, sans les lignes vides ni les commentaires."""
    events = []
    for line in subs:
        if line.is_comment or not line.plaintext.strip():
            continue
        events.append((line.start / 1000.0, line.end / 1000.0))
    return events


def apply(subs, scale, offset):
    """Copie corrigée : nouveau temps = ancien temps × scale + offset (en secondes).

    Le fichier d'origine n'est jamais modifié.
    """
    fixed = copy.deepcopy(subs)
    for line in fixed:
        line.start = max(0, int(round(line.start * scale + offset * 1000)))
        line.end = max(line.start + 1, int(round(line.end * scale + offset * 1000)))
    return fixed
