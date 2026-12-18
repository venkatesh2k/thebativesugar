"""Preview the production build with its clean URL rewrites."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit
import os

DIST = Path(__file__).resolve().parents[1] / "dist"
if not (DIST / "_redirects").exists():
    raise SystemExit("Run python3 tools/build.py first.")
RULES = {}
for line in (DIST / "_redirects").read_text().splitlines():
    source, target, status = line.split()
    RULES[unquote(source)] = (target, int(status.rstrip("!")))

class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        rule = RULES.get(unquote(url.path).rstrip("/") or "/")
        if rule:
            target, status = rule
            if status == 404:
                body = (DIST / target.lstrip("/")).read_bytes()
                self.send_response(404)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if status == 301:
                self.send_response(301)
                self.send_header("Location", target)
                self.end_headers()
                return
            self.path = target
        super().do_GET()

if __name__ == "__main__":
    os.chdir(DIST)
    print("Preview at http://localhost:8000", flush=True)
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
