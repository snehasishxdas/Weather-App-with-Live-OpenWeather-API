"""Vercel Python serverless function for GET /api/weather."""

from __future__ import annotations

import json
import sys
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from weather_service import build_weather_http_response


class handler(BaseHTTPRequestHandler):
    """Handle /api/weather requests on Vercel."""

    def do_GET(self) -> None:
        query_string = urlparse(self.path).query
        status_code, payload = build_weather_http_response(query_string)
        body = json.dumps(payload).encode("utf-8")

        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)
