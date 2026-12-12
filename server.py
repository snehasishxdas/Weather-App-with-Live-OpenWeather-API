"""Local & Vercel Python HTTP server exposing /api/weather, /api/health, and public/ assets."""

from __future__ import annotations

import json
import mimetypes
import os
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from weather_service import build_health_http_response, build_weather_http_response

PUBLIC_DIR = Path(__file__).resolve().parent / "public"


def _send_json(req: BaseHTTPRequestHandler, status_code: int, payload: dict[str, Any]) -> None:
    body = json.dumps(payload).encode("utf-8")
    req.send_response(status_code)
    req.send_header("Content-Type", "application/json; charset=utf-8")
    req.send_header("Content-Length", str(len(body)))
    req.send_header("Cache-Control", "no-store")
    req.end_headers()
    req.wfile.write(body)


def _serve_public(req: BaseHTTPRequestHandler, rel_path: str) -> None:
    clean_rel = "index.html" if rel_path in ("", "/") else rel_path.lstrip("/")
    target = (PUBLIC_DIR / clean_rel).resolve()

    # Guard against path traversal outside public/
    if PUBLIC_DIR.resolve() not in target.parents and target != PUBLIC_DIR.resolve():
        _send_json(req, 403, {"error": "Forbidden"})
        return

    if not target.is_file():
        _send_json(req, 404, {"error": "Asset not found"})
        return

    content_type, _ = mimetypes.guess_type(str(target))
    data = target.read_bytes()
    req.send_response(200)
    req.send_header("Content-Type", f"{content_type or 'application/octet-stream'}; charset=utf-8")
    req.send_header("Content-Length", str(len(data)))
    req.end_headers()
    req.wfile.write(data)


def handle_get_request(req: BaseHTTPRequestHandler) -> None:
    """Shared GET router for both local server and Vercel handler."""
    parsed = urlparse(req.path)

    if parsed.path == "/api/health":
        status_code, payload = build_health_http_response()
        _send_json(req, status_code, payload)
        return

    if parsed.path == "/api/weather":
        status_code, payload = build_weather_http_response(parsed.query)
        _send_json(req, status_code, payload)
        return

    _serve_public(req, parsed.path)


class handler(BaseHTTPRequestHandler):
    """HTTP request handler recognized by Vercel's Python AST entrypoint scanner."""

    server_version = "AeroCastWeather/1.0"

    def log_message(self, format: str, *args: Any) -> None:
        """Keep server logs concise and clean."""
        print(f"[Server] {self.address_string()} - {format % args}")

    def do_GET(self) -> None:
        handle_get_request(self)


WeatherRequestHandler = handler


def run_server(host: str = "127.0.0.1", port: int = 8000, open_browser: bool = True) -> None:
    """Start the HTTP server and optionally launch the default web browser."""
    server_port = int(os.getenv("PORT", port))
    httpd = ThreadingHTTPServer((host, server_port), handler)
    url = f"http://{host}:{server_port}"
    print(f"AeroCast Weather Dashboard running at {url}")
    print("Press Ctrl+C to stop.")

    if open_browser:
        webbrowser.open(url)

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
    finally:
        httpd.server_close()


if __name__ == "__main__":
    run_server(open_browser=True)
