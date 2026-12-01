#!/usr/bin/env python3
"""Rebuilds the site data and serves SQL Hero at http://localhost:8000 (Ctrl+C to stop)."""
import functools
import socket
import http.server
import socketserver
import sys
import webbrowser
from pathlib import Path

import build_site

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
build_site.main()  # fresh seed data on every start
handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(Path(__file__).parent / "site"))
handler.func.extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".wasm": "application/wasm"}
socketserver.TCPServer.allow_reuse_address = True
with socketserver.TCPServer(("", PORT), handler) as httpd:
    print(f"SQL Hero running at http://localhost:{PORT}")
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sk:
            sk.connect(("8.8.8.8", 80))
            print(f"On your phone (same Wi-Fi): http://{sk.getsockname()[0]}:{PORT}")
    except OSError:
        pass
    webbrowser.open(f"http://localhost:{PORT}")
    httpd.serve_forever()
