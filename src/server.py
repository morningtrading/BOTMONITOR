from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path


class ReusableHTTPServer(HTTPServer):
    allow_reuse_address = True


class DashboardHandler(BaseHTTPRequestHandler):
    def __init__(self, *args, state=None, base_dir=None, **kwargs):
        self.state = state
        self.base_dir = Path(base_dir)
        super().__init__(*args, **kwargs)

    def log_message(self, fmt, *args):
        return

    def _send(self, code: int, ctype: str, body: bytes):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/api/status":
            with self.state["lock"]:
                data = dict(self.state["data"])
            self._send(200, "application/json", json.dumps(data).encode("utf-8"))
            return

        if path in ("/", "/index.html"):
            path = "/BOTMONITOR_index.html"

        fp = self.base_dir / path.lstrip("/")
        if not fp.exists() or not fp.is_file():
            self._send(404, "text/plain", b"Not found")
            return

        ctype = "text/html; charset=utf-8" if fp.suffix == ".html" else "application/octet-stream"
        self._send(200, ctype, fp.read_bytes())


def make_handler(state: dict, base_dir: str):
    def _handler(*args, **kwargs):
        return DashboardHandler(*args, state=state, base_dir=base_dir, **kwargs)
    return _handler
