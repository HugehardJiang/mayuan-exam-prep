#!/usr/bin/env python3
"""Lightweight multi-threaded static file server with /healthz for Mayuan Exam Prep."""

from __future__ import annotations

import argparse
import functools
import json
import mimetypes
import signal
import sys
import threading
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

NO_CACHE_FILENAMES = frozenset({"index.html", "sw.js", "manifest.webmanifest"})

EXPLICIT_MIME_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".htm": "text/html; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".mjs": "application/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".svg": "image/svg+xml",
    ".webmanifest": "application/manifest+json; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".ico": "image/x-icon",
    ".woff2": "font/woff2",
    ".woff": "font/woff",
    ".txt": "text/plain; charset=utf-8",
    ".wasm": "application/wasm",
}

for ext, mime in EXPLICIT_MIME_TYPES.items():
    mimetypes.add_type(mime, ext)


def resolve_version(serve_dir: Path) -> str:
    """Resolve app version from VERSION files adjacent to dist/ or serve.py."""
    candidates = [
        serve_dir / "VERSION",
        serve_dir.parent / "VERSION",
        Path(__file__).resolve().parent.parent / "VERSION",
        Path(__file__).resolve().parent / "VERSION",
    ]
    for candidate in candidates:
        if candidate.is_file():
            text = candidate.read_text(encoding="utf-8").strip()
            if text:
                return text
    return "unknown"


class MayuanRequestHandler(SimpleHTTPRequestHandler):
    """Static HTTP handler with strict MIME types, caching headers, and /healthz."""

    extensions_map = {
        **SimpleHTTPRequestHandler.extensions_map,
        **EXPLICIT_MIME_TYPES,
    }

    def __init__(self, *args, directory: str, app_version: str, **kwargs) -> None:
        self.app_version = app_version
        self._serve_root = Path(directory).resolve()
        super().__init__(*args, directory=directory, **kwargs)

    def end_headers(self) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()

    def _send_healthz(self, send_body: bool) -> None:
        payload = json.dumps(
            {"status": "ok", "version": self.app_version},
            ensure_ascii=False,
            separators=(",", ":"),
        ).encode("utf-8")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        if send_body:
            self.wfile.write(payload)

    def _cache_control_for(self, req_path: str) -> str:
        clean = req_path.split("?", 1)[0]
        if clean in ("", "/"):
            return "no-cache"
        name = Path(clean).name
        if name in NO_CACHE_FILENAMES:
            return "no-cache"
        return "public, max-age=86400"

    def _rewrite_spa_if_needed(self) -> None:
        parsed_path = unquote(urlsplit(self.path).path)
        if parsed_path in ("", "/"):
            self.path = "/index.html"
            return

        rel = parsed_path.lstrip("/")
        candidate = (self._serve_root / rel).resolve()
        try:
            candidate.relative_to(self._serve_root)
        except ValueError:
            return

        if candidate.is_file():
            return

        if candidate.is_dir() and (candidate / "index.html").is_file():
            return

        # SPA route fallback for extensionless paths; missing assets still 404.
        if "." not in Path(parsed_path).name:
            self.path = "/index.html"

    def send_head(self):  # type: ignore[override]
        self._rewrite_spa_if_needed()
        path = self.translate_path(self.path)
        target = Path(path)
        if target.is_dir():
            index = target / "index.html"
            if index.is_file():
                target = index
            else:
                self.send_error(HTTPStatus.NOT_FOUND, "File not found")
                return None

        if not target.is_file():
            self.send_error(HTTPStatus.NOT_FOUND, "File not found")
            return None

        ctype = self.guess_type(str(target))
        try:
            f = target.open("rb")
        except OSError:
            self.send_error(HTTPStatus.NOT_FOUND, "File not found")
            return None

        try:
            fs = target.stat()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(fs.st_size))
            self.send_header("Last-Modified", self.date_time_string(fs.st_mtime))
            self.send_header("Cache-Control", self._cache_control_for(self.path))
            self.end_headers()
            return f
        except Exception:
            f.close()
            raise

    def do_GET(self) -> None:
        if urlsplit(self.path).path == "/healthz":
            self._send_healthz(send_body=True)
            return
        super().do_GET()

    def do_HEAD(self) -> None:
        if urlsplit(self.path).path == "/healthz":
            self._send_healthz(send_body=False)
            return
        super().do_HEAD()

    def _client_ip(self) -> str:
        xff = self.headers.get("X-Forwarded-For", "").split(",")[0].strip()
        if xff:
            return xff
        x_real = self.headers.get("X-Real-IP", "").strip()
        if x_real:
            return x_real
        return self.address_string()

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        message = format % args
        sys.stdout.write(f"[{self.log_date_time_string()}] {self._client_ip()} {message}\n")
        sys.stdout.flush()


class ReusableThreadingHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


def default_dist_dir() -> Path:
    script_dir = Path(__file__).resolve().parent
    for candidate in (script_dir.parent / "dist", script_dir / "dist", Path("dist")):
        if candidate.is_dir():
            return candidate
    return Path("dist")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Serve built dist/ directory with /healthz")
    parser.add_argument("--host", default="0.0.0.0", help="Bind address (default: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=19178, help="Listen port (default: 19178)")
    parser.add_argument("--dir", type=Path, default=default_dist_dir(), help="Static root directory")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    serve_dir = args.dir.resolve()
    if not (serve_dir / "index.html").is_file():
        sys.stderr.write(f"Error: index.html not found in {serve_dir}\n")
        return 1

    app_version = resolve_version(serve_dir)
    handler = functools.partial(
        MayuanRequestHandler,
        directory=str(serve_dir),
        app_version=app_version,
    )
    server = ReusableThreadingHTTPServer((args.host, args.port), handler)

    stop_event = threading.Event()

    def handle_signal(_signum: int, _frame) -> None:
        stop_event.set()

    signal.signal(signal.SIGTERM, handle_signal)
    signal.signal(signal.SIGINT, handle_signal)

    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    sys.stdout.write(
        f"mayuan-exam-prep ({app_version}) serving {serve_dir} on http://{args.host}:{args.port}\n"
    )
    sys.stdout.flush()

    try:
        while server_thread.is_alive() and not stop_event.wait(timeout=0.5):
            pass
    except KeyboardInterrupt:
        stop_event.set()
    finally:
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=3)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
