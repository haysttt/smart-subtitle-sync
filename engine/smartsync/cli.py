"""Ligne de commande du moteur.

  python -m smartsync sync  --media FILM --sub SOUS-TITRE.srt --out CORRIGE.srt
  python -m smartsync bench [--media FILM | --stremio] [--truth VERITE.srt]
"""

import argparse
import copy
import os
import sys
import tempfile
import time

import numpy as np

from . import align, media, pipeline, subtitles


# ------------------------------------------------------------------ sync

def cmd_sync(args):
    subs = subtitles.load(args.sub)
    events = subtitles.dialogue_events(subs)
    print(f"Sous-titre : {len(events)} répliques")
    windows = pipeline.listen(args.media)
    res = align.estimate(windows, events)
    print_result(res)
    if res.kind in ("A", "B"):
        subtitles.apply(subs, res.scale, res.offset).save(args.out)
        print(f"Fichier corrigé : {args.out} (l'original n'est pas modifié)")


def print_result(res):
    print(f"  Résultat : {res.kind} — {res.message}")
    print(f"  Confiance : {res.confidence:.0%} ({res.agreeing}/{res.usable} passages d'accord)")


# ------------------------------------------------------------------ bench

def distort(truth, kind, cut_at):
    """Fabrique un sous-titre défectueux à partir d'un sous-titre parfait."""
    bad = copy.deepcopy(truth)
    ratio = 25 / 23.976
    keep = []
    for i, line in enumerate(bad):
        s, e = line.start / 1000, line.end / 1000
        if kind == "A":
            s, e = s + 3.2, e + 3.2
        elif kind == "B":
            s, e = s / ratio, e / ratio
        elif kind == "A+B":
            s, e = s / ratio - 1.5, e / ratio - 1.5
        elif kind == "C":
            if cut_at <= s < cut_at + 90:
                continue  # scène retirée
            if s >= cut_at + 90:
                s, e = s - 90, e - 90
        line.start, line.end = int(s * 1000), int(e * 1000)
        keep.append((i, line))
    bad.events = [line for _, line in keep]
    return bad, [i for i, _ in keep]


def errors(fixed, truth, kept_idx):
    return np.array([abs(f.start - truth[i].start) / 1000 for f, i in zip(fixed, kept_idx)])


def cmd_bench(args):
    log_lines = []

    def log(msg=""):
        print(msg, flush=True)
        log_lines.append(msg)

    log("=== Smart Subtitle Sync — banc d'essai P1 ===")
    if args.stremio:
        url, name = pipeline.active_stremio_stream()
        log(f"Épisode en cours dans Stremio : {name}")
    else:
        url, name = args.media, os.path.basename(args.media)
        log(f"Média : {name}")

    duration, streams = media.probe(url)
    log(f"Durée : {duration / 60:.1f} min ; pistes de sous-titres intégrées : "
        f"{', '.join(s['language'] + (' ' + s['title'] if s['title'] else '') for s in streams) or 'aucune'}")

    if args.truth:
        truth_path = args.truth
        log(f"Référence : {truth_path}")
    else:
        if not streams:
            log("ÉCHEC : pas de piste intégrée. Relance avec --truth un sous-titre que tu sais calé.")
            return 1
        pick = next((s for s in streams if s["language"] in ("fre", "fra")), None) \
            or next((s for s in streams if s["language"] == "eng"), streams[0])
        log(f"Référence : piste intégrée « {pick['language']} {pick['title']} » "
            "(timing parfait par définition).")
        log("  Extraction… sur un torrent pas encore téléchargé, cela peut prendre quelques minutes.")
        t0 = time.time()
        truth_path = os.path.join(tempfile.mkdtemp(), "verite.srt")
        media.extract_subtitle(url, pick["index"], truth_path)
        log(f"  Extraite en {time.time() - t0:.0f} s")

    truth = subtitles.load(truth_path)
    truth.events = [l for l in truth if not l.is_comment and l.plaintext.strip()]
    log(f"  {len(truth)} répliques de référence")

    log("\nÉcoute du film (une seule fois pour tous les essais)…")
    windows = pipeline.listen(url, duration, log=log)

    log("\nEssais :")
    summary = []
    for kind in ("aucun", "A", "B", "A+B", "C"):
        bad, kept = distort(truth, kind if kind != "aucun" else "-", duration / 2)
        t0 = time.time()
        res = align.estimate(windows, subtitles.dialogue_events(bad))
        took = time.time() - t0
        before = errors(bad, truth, kept)
        line = f"\n• Défaut {kind:5s} → détecté : {res.kind} ({res.message}) en {took:.1f} s, confiance {res.confidence:.0%}"
        log(line)
        log(f"    Passages : " + ", ".join(
            f"{w['offset']:+.2f}s{'✓' if w['agrees'] else '·'}" for w in res.windows))
        if res.kind in ("A", "B", "déjà calé"):
            fixed = subtitles.apply(bad, res.scale, res.offset)
            after = errors(fixed, truth, kept)
            ok = np.median(after) < 0.15 and np.percentile(after, 95) < 0.40
            log(f"    Écart avant : médiane {np.median(before):.2f} s ; "
                f"après : médiane {np.median(after) * 1000:.0f} ms, 95 % sous {np.percentile(after, 95) * 1000:.0f} ms "
                f"→ {'RÉUSSI' if ok else 'ÉCHEC'}")
            summary.append((kind, "RÉUSSI" if ok else "ÉCHEC"))
        else:
            expected = kind == "C"
            log(f"    Non corrigé → {'ATTENDU (cas C reconnu)' if expected else 'ÉCHEC'}")
            summary.append((kind, "RÉUSSI" if expected else "ÉCHEC"))

    log("\nBilan : " + " | ".join(f"{k} {v}" for k, v in summary))
    out = os.path.join(os.getcwd(), "rapport-p1.txt")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(log_lines) + "\n")
    log(f"Rapport enregistré : {out}")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="smartsync")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sync", help="corriger un sous-titre")
    s.add_argument("--media", required=True)
    s.add_argument("--sub", required=True)
    s.add_argument("--out", required=True)
    b = sub.add_parser("bench", help="banc d'essai sur défauts fabriqués")
    g = b.add_mutually_exclusive_group(required=True)
    g.add_argument("--media")
    g.add_argument("--stremio", action="store_true", help="épisode en cours dans Stremio")
    b.add_argument("--truth", help="sous-titre parfaitement calé (sinon : piste intégrée)")
    sub.add_parser("serve", help="lancer l'add-on Stremio Smart Sync")
    sub.add_parser("watch", help="lancer l'add-on quand Stremio s'ouvre, l'arrêter quand il se ferme")
    args = p.parse_args(argv)
    if args.cmd == "watch":
        from .watcher import watch
        return watch()
    if args.cmd == "serve":
        from .addon import serve
        return serve()
    return cmd_sync(args) if args.cmd == "sync" else cmd_bench(args)


if __name__ == "__main__":
    sys.exit(main() or 0)
