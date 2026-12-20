"""Local web server for the AI Resume Analyzer.

Run with:  python app.py   then open http://127.0.0.1:8000
"""

import base64
import binascii
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from src.analyzer import MAX_FILE_BYTES, ResumeError, analyse, use_claude

PORT = int(os.environ.get("PORT", "8000"))
STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/img/hero.svg": ("img/hero.svg", "image/svg+xml"),
    "/img/robot.svg": ("img/robot.svg", "image/svg+xml"),
}
MAX_BODY = MAX_FILE_BYTES * 4 // 3 + 10_000


class Handler(BaseHTTPRequestHandler):
    def send(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status, payload):
        self.send(status, json.dumps(payload).encode("utf-8"), "application/json")

    def local_request(self):
        # Only answer requests addressed to this machine (protects the API key from other sites).
        host = self.headers.get("Host", "").rsplit(":", 1)[0]
        return host in ("127.0.0.1", "localhost")

    def do_GET(self):
        if self.path == "/api/mode" and self.local_request():
            self.send_json(200, {"engine": "claude" if use_claude() else "offline"})
            return
        entry = FILES.get(self.path.split("?")[0])
        if not entry or not self.local_request():
            self.send_json(404, {"error": "Not found"})
            return
        name, content_type = entry
        with open(os.path.join(STATIC_DIR, name), "rb") as handle:
            self.send(200, handle.read(), content_type)

    def do_POST(self):
        if self.path != "/api/analyze" or not self.local_request():
            self.send_json(404, {"error": "Not found"})
            return
        if self.headers.get_content_type() != "application/json":
            self.send_json(415, {"error": "Send JSON"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= MAX_BODY:
                self.send_json(413, {"error": "The file is larger than 10 MB."})
                return
            payload = json.loads(self.rfile.read(length))
            data = base64.b64decode(payload["data"], validate=True)
            report = analyse(str(payload["filename"]), data, str(payload.get("role", "")))
        except ResumeError as exc:
            self.send_json(400, {"error": str(exc)})
        except (ValueError, KeyError, TypeError, binascii.Error):
            self.send_json(400, {"error": "The request was not valid."})
        except Exception:
            self.log_error("analysis failed")
            self.send_json(500, {"error": "Something went wrong on the server."})
        else:
            self.send_json(200, report)


if __name__ == "__main__":
    print(f"AI Resume Analyzer running at http://127.0.0.1:{PORT}")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
