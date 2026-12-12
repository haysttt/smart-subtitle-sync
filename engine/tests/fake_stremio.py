"""Fake Stremio streaming server (port 11470) + fake OpenSubtitles (port 11471) for tests."""
import json, os, re, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading

FILM, SUBS_DIR = sys.argv[1], sys.argv[2]
SIZE = os.path.getsize(FILM)

class Stremio(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path == "/stats.json":
            body = json.dumps({"abc": {"infoHash": "abc", "files": [{"name": os.path.basename(FILM), "length": SIZE}]}}).encode()
            self.send_response(200); self.send_header("Content-Length", len(body)); self.end_headers(); self.wfile.write(body); return
        time.sleep(float(os.environ.get("FAKE_DELAY", "0")))  # simulate a torrent that just started
        rng = self.headers.get("Range")
        start, end = 0, SIZE - 1
        if rng:
            m = re.match(r"bytes=(\d+)-(\d*)", rng); start = int(m[1]); end = int(m[2]) if m[2] else SIZE - 1
        self.send_response(206 if rng else 200)
        self.send_header("Accept-Ranges", "bytes"); self.send_header("Content-Length", end - start + 1)
        self.send_header("Content-Range", f"bytes {start}-{end}/{SIZE}"); self.end_headers()
        with open(FILM, "rb") as f:
            f.seek(start); left = end - start + 1
            try:
                while left > 0:
                    chunk = f.read(min(65536, left)); self.wfile.write(chunk); left -= len(chunk)
            except (BrokenPipeError, ConnectionResetError): pass

class OS(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path.startswith("/subtitles/"):
            subs = [{"id": n, "lang": "fra", "url": f"http://127.0.0.1:11471/file/{n}"} for n in sorted(os.listdir(SUBS_DIR))]
            body = json.dumps({"subtitles": subs}).encode()
        else:
            body = open(os.path.join(SUBS_DIR, self.path.split("/")[-1]), "rb").read()
        self.send_response(200); self.send_header("Content-Length", len(body)); self.end_headers(); self.wfile.write(body)

threading.Thread(target=ThreadingHTTPServer(("127.0.0.1", 11471), OS).serve_forever, daemon=True).start()
ThreadingHTTPServer(("127.0.0.1", 11470), Stremio).serve_forever()
