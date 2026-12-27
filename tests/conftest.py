"""Finds the app, whose code the sources need, and has a server on this computer in place of the sites."""

import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

ROOT = Path(__file__).resolve().parents[1]
APP = Path(os.environ.get("AUDIOTHECARY") or ROOT.parent / "audiothecary")
if not (APP / "converter").is_dir():
    pytest.exit(f"The tests need the code of the app in {APP}, or in the folder that AUDIOTHECARY names.", 2)
sys.path.insert(0, str(APP))

from converter.online import lookup, source_files

source_files._Finder.folder = ROOT      # so that "from sources import yenpress" takes the file from here

from sources import sevenseas, yenpress


@pytest.fixture
def server(monkeypatch):
    """answers is a list of (code, headers, body), and asked the requests that came in."""
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            waiting = running.answers[0][2] if running.answers else None
            if self.path.split("?")[0].endswith("/media") and "source_url" not in str(waiting):
                self.send_response(200)         # the test is not about the covers of Seven Seas
                self.end_headers()
                self.wfile.write(b"[]")
                return
            running.asked.append((urlsplit(self.path).path, parse_qs(urlsplit(self.path).query),
                                  dict(self.headers)))
            code, headers, body = running.answers.pop(0)
            self.send_response(code)
            for name, value in headers.items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(body if isinstance(body, bytes) else json.dumps(body).encode())

        def do_POST(self):
            running.sent.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self.do_GET()

        def log_message(self, *_):
            pass

    running = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    running.asked, running.answers, running.sent = [], [], []
    monkeypatch.setattr(lookup, "_answers", {})
    monkeypatch.setattr(lookup, "_paces", {})
    threading.Thread(target=running.serve_forever, daemon=True).start()
    running.address = f"http://127.0.0.1:{running.server_port}"
    for module in (yenpress, sevenseas):
        monkeypatch.setattr(module, "SITE", running.address)
        monkeypatch.setattr(module.source, "hosts", (running.address,), raising=False)
        monkeypatch.setattr(module.source, "pause", 0, raising=False)
    monkeypatch.setattr(yenpress, "SEARCH", running.address)
    yield running
    running.shutdown()
    running.server_close()
