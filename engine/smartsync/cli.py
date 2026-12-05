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
    print(f"Subtitle: {len(events)} lines")
    windows = pipeline.listen(args.media)
    res = align.estimate(windows, events)
    print_result(res)
    if res.kind in ("A", "B"):
        subtitles.apply(subs, res.scale, res.offset).save(args.out)
        print(f"Corrected file: {args.out} (the original is left untouched)")


def print_result(res):
    print(f"  Result: {res.kind} — {res.message}")
    print(f"  Confidence: {res.confidence:.0%} ({res.agreeing}/{res.usable} slices agree)")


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

    log("=== Smart Subtitle Sync — benchmark ===")
    if args.stremio:
        url, name = pipeline.active_stremio_stream()
        log(f"Playing in Stremio: {name}")
    else:
        url, name = args.media, os.path.basename(args.media)
        log(f"Media: {name}")

    duration, streams = media.probe(url)
    log(f"Duration: {duration / 60:.1f} min; built-in subtitle tracks: "
        f"{', '.join(s['language'] + (' ' + s['title'] if s['title'] else '') for s in streams) or 'none'}")

    if args.truth:
        truth_path = args.truth
        log(f"Reference: {truth_path}")
    else:
        if not streams:
            log("FAILED: no built-in subtitle track. Run again with --truth and a subtitle you know is in sync.")
            return 1
        pick = next((s for s in streams if s["language"] in ("fre", "fra")), None) \
            or next((s for s in streams if s["language"] == "eng"), streams[0])
        log(f"Reference: built-in track '{pick['language']} {pick['title']}' "
            "(perfect timing by definition).")
        log("  Extracting… on a torrent not downloaded yet, this can take a few minutes.")
        t0 = time.time()
        truth_path = os.path.join(tempfile.mkdtemp(), "verite.srt")
        media.extract_subtitle(url, pick["index"], truth_path)
        log(f"  Extracted in {time.time() - t0:.0f} s")

    truth = subtitles.load(truth_path)
    truth.events = [l for l in truth if not l.is_comment and l.plaintext.strip()]
    log(f"  {len(truth)} reference lines")

    log("\nListening to the video (once for all tests)…")
    windows = pipeline.listen(url, duration, log=log)

    log("\nTests:")
    summary = []
    for kind in ("none", "A", "B", "A+B", "C"):
        bad, kept = distort(truth, kind if kind != "none" else "-", duration / 2)
        t0 = time.time()
        res = align.estimate(windows, subtitles.dialogue_events(bad))
        took = time.time() - t0
        before = errors(bad, truth, kept)
        line = f"\n• Defect {kind:5s} → detected: {res.kind} ({res.message}) in {took:.1f} s, confidence {res.confidence:.0%}"
        log(line)
        log("    Slices: " + ", ".join(
            f"{w['offset']:+.2f}s{'✓' if w['agrees'] else '·'}" for w in res.windows))
        if res.kind in ("A", "B", "synced"):
            fixed = subtitles.apply(bad, res.scale, res.offset)
            after = errors(fixed, truth, kept)
            ok = np.median(after) < 0.15 and np.percentile(after, 95) < 0.40
            log(f"    Error before: median {np.median(before):.2f} s; "
                f"after: median {np.median(after) * 1000:.0f} ms, 95 % under {np.percentile(after, 95) * 1000:.0f} ms "
                f"→ {'PASS' if ok else 'FAIL'}")
            summary.append((kind, "PASS" if ok else "FAIL"))
        else:
            expected = kind == "C"
            log(f"    Not corrected → {'EXPECTED (case C detected)' if expected else 'FAIL'}")
            summary.append((kind, "PASS" if expected else "FAIL"))

    log("\nSummary: " + " | ".join(f"{k} {v}" for k, v in summary))
    out = os.path.join(os.getcwd(), "benchmark-report.txt")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(log_lines) + "\n")
    log(f"Report saved: {out}")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="smartsync")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sync", help="re-time a subtitle file")
    s.add_argument("--media", required=True)
    s.add_argument("--sub", required=True)
    s.add_argument("--out", required=True)
    b = sub.add_parser("bench", help="benchmark on artificially broken subtitles")
    g = b.add_mutually_exclusive_group(required=True)
    g.add_argument("--media")
    g.add_argument("--stremio", action="store_true", help="use the episode playing in Stremio")
    b.add_argument("--truth", help="a perfectly timed subtitle (default: the built-in track)")
    sub.add_parser("serve", help="run the Smart Sync Stremio add-on")
    args = p.parse_args(argv)
    if args.cmd == "serve":
        from .addon import serve
        return serve()
    return cmd_sync(args) if args.cmd == "sync" else cmd_bench(args)


if __name__ == "__main__":
    sys.exit(main() or 0)
