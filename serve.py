#!/usr/bin/env python3
"""Tiny static server for the GATE PYQ app: binds 0.0.0.0 and disables caching.

    python3 serve.py            # -> http://localhost:8000
    python3 serve.py 9000       # custom port

python -m http.server sends Last-Modified but no Cache-Control, so a browser can
silently reuse an old index.html (it revalidates and gets 304 "not modified").
That is how an updated build can look unchanged. This server:

  * sends Cache-Control: no-store / no-cache so nothing is kept, and
  * ignores If-Modified-Since / If-None-Match so every request returns a full 200.

Net effect: you always get the current files, no hard-reload gymnastics needed.
"""
import http.server, socketserver, sys, os

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
os.chdir(os.path.dirname(os.path.abspath(__file__)) or '.')


class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate, max-age=0')
        self.send_header('Pragma', 'no-cache')
        self.send_header('Expires', '0')
        super().end_headers()

    def send_head(self):
        # never answer 304: always hand back the current bytes
        for h in ('If-Modified-Since', 'If-None-Match'):
            if h in self.headers:
                del self.headers[h]
        return super().send_head()

    def guess_type(self, path):
        if path.endswith('.webp'):
            return 'image/webp'
        return super().guess_type(path)


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


if __name__ == '__main__':
    need = os.path.join('data', 'pyq.js')
    with Server(('0.0.0.0', PORT), Handler) as httpd:
        print(f"GATE PYQ app  ->  http://localhost:{PORT}   (LAN: http://<this-machine-ip>:{PORT})")
        print(f"question bank : {need} {'found' if os.path.exists(need) else 'MISSING - run data/build_archive.py'}")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print('\nstopped')
