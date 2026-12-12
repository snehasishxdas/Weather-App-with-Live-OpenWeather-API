"""Unified entry point for Web Dashboard (default), CLI, and Tkinter modes."""

from __future__ import annotations

import argparse
from http.server import BaseHTTPRequestHandler

from server import handle_get_request


class handler(BaseHTTPRequestHandler):
    """Vercel-compatible top-level BaseHTTPRequestHandler entrypoint."""

    def do_GET(self) -> None:
        handle_get_request(self)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="AeroCast — Live OpenWeather API App (Web Dashboard, CLI, or Tkinter)"
    )
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument("--web", action="store_true", help="Launch Web Dashboard (default)")
    mode_group.add_argument("--cli", action="store_true", help="Launch interactive CLI mode")
    mode_group.add_argument("--tk", action="store_true", help="Launch Tkinter desktop GUI")

    parser.add_argument("--city", type=str, default=None, help="City for single-shot CLI lookup")
    parser.add_argument(
        "--units",
        choices=("metric", "imperial"),
        default="metric",
        help="Units for CLI mode (default: metric)",
    )
    parser.add_argument("--port", type=int, default=8000, help="Port for Web Dashboard (default: 8000)")
    parser.add_argument("--no-browser", action="store_true", help="Do not auto-open browser in web mode")

    args = parser.parse_args()

    if args.cli:
        from cli import run_cli

        run_cli(initial_city=args.city, units=args.units)
    elif args.tk:
        from gui_tk import run_tkinter

        run_tkinter()
    else:
        from server import run_server

        run_server(port=args.port, open_browser=not args.no_browser)


if __name__ == "__main__":
    main()
