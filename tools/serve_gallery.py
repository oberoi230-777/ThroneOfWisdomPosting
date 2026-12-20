#!/usr/bin/env python3
"""Static file server with HTTP Range support, for the reel gallery.

Serves the repository root; '/' redirects to /studio/reels.html.  Range
support keeps <video> seeking and streaming smooth.  Run:
    python tools/serve_gallery.py [port]
"""
import os
import re
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer


class LimitedReader:
    def __init__(self, f, length):
        self.f, self.remaining = f, length

    def read(self, n=-1):
        if self.remaining <= 0:
            return b""
        if n is None or n < 0:
            n = self.remaining
        data = self.f.read(min(n, self.remaining))
        self.remaining -= len(data)
        return data

    def close(self):
        self.f.close()


class RangeHandler(SimpleHTTPRequestHandler):
    def send_head(self):
        if self.path in ("/", ""):
            self.send_response(302)
            self.send_header("Location", "/studio/reels.html")
            self.end_headers()
            return None
        path = self.translate_path(self.path)
        if os.path.isdir(path):
            return super().send_head()
        try:
            f = open(path, "rb")
        except OSError:
            self.send_error(404, "File not found")
            return None
        size = os.fstat(f.fileno()).st_size
        ctype = self.guess_type(path)
        rng = self.headers.get("Range")
        m = re.match(r"bytes=(\d*)-(\d*)", rng) if rng else None
        if m:
            start = int(m.group(1)) if m.group(1) else 0
            end = int(m.group(2)) if m.group(2) else size - 1
            end = min(end, size - 1)
            length = end - start + 1
            self.send_response(206)
            self.send_header("Content-Type", ctype)
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.send_header("Content-Length", str(length))
            self.send_header("Cache-Control", "no-store, max-age=0")
            self.send_header("Pragma", "no-cache")
            self.end_headers()
            f.seek(start)
            return LimitedReader(f, length)
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(size))
        self.send_header("Cache-Control", "no-store, max-age=0")
        self.send_header("Pragma", "no-cache")
        self.end_headers()
        return f

    def log_message(self, fmt, *args):
        pass  # keep the process log clean


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    handler = partial(RangeHandler, directory=root)
    server = ThreadingHTTPServer(("0.0.0.0", port), handler)
    print(f"Reel gallery on http://0.0.0.0:{port}/studio/reels.html (root: {root})")
    server.serve_forever()
