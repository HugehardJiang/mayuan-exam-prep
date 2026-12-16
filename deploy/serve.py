#!/usr/bin/env python3
"""High-concurrency in-memory asyncio HTTP/1.1 static server with pre-gzip, ETag & /healthz."""

from __future__ import annotations

import argparse
import asyncio
import dataclasses
import email.utils
import gzip
import hashlib
import json
import mimetypes
import posixpath
import signal
import socket
import sys
import time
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
    ".xml": "application/xml; charset=utf-8",
    ".wasm": "application/wasm",
}

COMPRESSIBLE_EXTS = frozenset(
    {
        ".html",
        ".htm",
        ".js",
        ".mjs",
        ".css",
        ".svg",
        ".webmanifest",
        ".json",
        ".txt",
        ".xml",
    }
)

for _ext, _mime in EXPLICIT_MIME_TYPES.items():
    mimetypes.add_type(_mime, _ext)

KEEPALIVE_TIMEOUT_SEC = 15.0
MAX_REQUESTS_PER_CONN = 1000
MAX_HEADER_BYTES = 16384


@dataclasses.dataclass(frozen=True)
class AssetEntry:
    raw: bytes
    gz: bytes | None
    etag: str
    cache_control: str
    compressible: bool
    raw_head_ka: bytes
    raw_head_close: bytes
    gz_head_ka: bytes | None
    gz_head_close: bytes | None
    head_304_ka: bytes
    head_304_close: bytes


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


def guess_content_type(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in EXPLICIT_MIME_TYPES:
        return EXPLICIT_MIME_TYPES[ext]
    guessed, _ = mimetypes.guess_type(str(path))
    return guessed or "application/octet-stream"


def cache_control_for(url_path: str) -> str:
    if url_path in ("", "/", "/index.html"):
        return "no-cache"
    name = posixpath.basename(url_path)
    if name in NO_CACHE_FILENAMES:
        return "no-cache"
    if url_path.startswith("/data/"):
        return "no-cache"
    if url_path.startswith("/assets/"):
        return "public, max-age=31536000, immutable"
    return "public, max-age=86400"


def build_asset_entry(
    raw: bytes,
    content_type: str,
    last_modified: str,
    cache_control: str,
    compressible: bool,
) -> AssetEntry:
    etag = f'"{hashlib.sha256(raw).hexdigest()[:16]}"'
    gz: bytes | None = None
    if compressible and len(raw) >= 256:
        compressed = gzip.compress(raw, compresslevel=9)
        if len(compressed) < len(raw):
            gz = compressed

    vary_line = "Vary: Accept-Encoding\r\n" if compressible else ""

    def make_200(length: int, is_gz: bool, conn: str) -> bytes:
        enc_line = "Content-Encoding: gzip\r\n" if is_gz else ""
        return (
            "HTTP/1.1 200 OK\r\n"
            f"Content-Type: {content_type}\r\n"
            f"Content-Length: {length}\r\n"
            f"Last-Modified: {last_modified}\r\n"
            f"ETag: {etag}\r\n"
            f"Cache-Control: {cache_control}\r\n"
            f"{enc_line}"
            f"{vary_line}"
            "X-Content-Type-Options: nosniff\r\n"
            f"Connection: {conn}\r\n"
            "\r\n"
        ).encode("ascii")

    def make_304(conn: str) -> bytes:
        return (
            "HTTP/1.1 304 Not Modified\r\n"
            f"ETag: {etag}\r\n"
            f"Cache-Control: {cache_control}\r\n"
            f"{vary_line}"
            "X-Content-Type-Options: nosniff\r\n"
            f"Connection: {conn}\r\n"
            "\r\n"
        ).encode("ascii")

    return AssetEntry(
        raw=raw,
        gz=gz,
        etag=etag,
        cache_control=cache_control,
        compressible=compressible,
        raw_head_ka=make_200(len(raw), False, "keep-alive"),
        raw_head_close=make_200(len(raw), False, "close"),
        gz_head_ka=make_200(len(gz), True, "keep-alive") if gz is not None else None,
        gz_head_close=make_200(len(gz), True, "close") if gz is not None else None,
        head_304_ka=make_304("keep-alive"),
        head_304_close=make_304("close"),
    )


def load_static_assets(serve_dir: Path, app_version: str) -> tuple[dict[str, AssetEntry], AssetEntry]:
    assets: dict[str, AssetEntry] = {}
    total_raw = 0
    total_gz = 0

    for file_path in sorted(serve_dir.rglob("*")):
        if not file_path.is_file():
            continue
        rel = file_path.relative_to(serve_dir).as_posix()
        url_path = f"/{rel}"
        raw = file_path.read_bytes()
        stat = file_path.stat()
        last_mod = email.utils.formatdate(stat.st_mtime, usegmt=True)
        ctype = guess_content_type(file_path)
        cc = cache_control_for(url_path)
        compressible = file_path.suffix.lower() in COMPRESSIBLE_EXTS
        entry = build_asset_entry(raw, ctype, last_mod, cc, compressible)
        assets[url_path] = entry
        total_raw += len(raw)
        total_gz += len(entry.gz) if entry.gz is not None else len(raw)

    if "/index.html" not in assets:
        raise FileNotFoundError(f"index.html not found in {serve_dir}")

    assets["/"] = assets["/index.html"]

    health_payload = json.dumps(
        {"status": "ok", "version": app_version},
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    health_entry = build_asset_entry(
        health_payload,
        "application/json; charset=utf-8",
        email.utils.formatdate(time.time(), usegmt=True),
        "no-cache",
        True,
    )

    sys.stdout.write(
        f"Preloaded {len(assets) - 1} files into RAM "
        f"({total_raw / 1024:.1f} KiB raw -> {total_gz / 1024:.1f} KiB pre-gzip)\n"
    )
    sys.stdout.flush()
    return assets, health_entry


def etag_matches(if_none_match: str, etag: str) -> bool:
    if not if_none_match:
        return False
    stripped = if_none_match.strip()
    if stripped == "*":
        return True
    for candidate in stripped.split(","):
        token = candidate.strip()
        if token.startswith("W/"):
            token = token[2:].strip()
        if token == etag:
            return True
    return False


def build_error_response(status_line: str, body: bytes, keep_alive: bool) -> bytes:
    conn = "keep-alive" if keep_alive else "close"
    return (
        f"HTTP/1.1 {status_line}\r\n"
        "Content-Type: text/plain; charset=utf-8\r\n"
        f"Content-Length: {len(body)}\r\n"
        "X-Content-Type-Options: nosniff\r\n"
        f"Connection: {conn}\r\n"
        "\r\n"
    ).encode("ascii") + body


ERR_400_CLOSE = build_error_response("400 Bad Request", b"Bad Request\n", False)
ERR_404_KA = build_error_response("404 Not Found", b"File not found\n", True)
ERR_404_CLOSE = build_error_response("404 Not Found", b"File not found\n", False)
ERR_405_KA = build_error_response("405 Method Not Allowed", b"Method Not Allowed\n", True)
ERR_405_CLOSE = build_error_response("405 Method Not Allowed", b"Method Not Allowed\n", False)


def resolve_route(clean_path: str, assets: dict[str, AssetEntry]) -> AssetEntry | None:
    if clean_path in ("", "/"):
        return assets.get("/index.html")

    if "\\" in clean_path:
        return None
    parts = [p for p in clean_path.split("/") if p]
    if any(p in (".", "..") for p in parts):
        return None

    normalized = "/" + "/".join(parts)
    entry = assets.get(normalized)
    if entry is not None:
        return entry

    dir_index = normalized.rstrip("/") + "/index.html"
    entry = assets.get(dir_index)
    if entry is not None:
        return entry

    # SPA fallback for extensionless paths; missing assets with '.' return 404.
    if "." not in posixpath.basename(normalized):
        return assets.get("/index.html")
    return None


class AsyncHttpServer:
    def __init__(
        self,
        assets: dict[str, AssetEntry],
        health_entry: AssetEntry,
        access_log: bool = False,
    ) -> None:
        self.assets = assets
        self.health_entry = health_entry
        self.access_log = access_log

    async def handle_client(
        self,
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
    ) -> None:
        sock = writer.get_extra_info("socket")
        if sock is not None:
            try:
                sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            except OSError:
                pass

        peer = writer.get_extra_info("peername")
        peer_ip = peer[0] if isinstance(peer, tuple) and peer else "-"

        try:
            for req_idx in range(MAX_REQUESTS_PER_CONN):
                try:
                    raw_head = await asyncio.wait_for(
                        reader.readuntil(b"\r\n\r\n"),
                        timeout=KEEPALIVE_TIMEOUT_SEC,
                    )
                except (
                    asyncio.TimeoutError,
                    asyncio.IncompleteReadError,
                    ConnectionResetError,
                    BrokenPipeError,
                ):
                    break
                except asyncio.LimitOverrunError:
                    writer.write(ERR_400_CLOSE)
                    await writer.drain()
                    break

                if len(raw_head) > MAX_HEADER_BYTES:
                    writer.write(ERR_400_CLOSE)
                    await writer.drain()
                    break

                lines = raw_head[:-4].split(b"\r\n")
                if not lines or not lines[0]:
                    writer.write(ERR_400_CLOSE)
                    await writer.drain()
                    break

                req_parts = lines[0].decode("latin-1").split(" ")
                if len(req_parts) != 3:
                    writer.write(ERR_400_CLOSE)
                    await writer.drain()
                    break

                method, target, version = req_parts
                accept_encoding = ""
                if_none_match = ""
                conn_header = ""
                xff = ""
                x_real_ip = ""
                content_length = 0

                for header_line in lines[1:]:
                    colon = header_line.find(b":")
                    if colon <= 0:
                        continue
                    name = header_line[:colon].strip().lower()
                    val = header_line[colon + 1 :].strip().decode("latin-1")
                    if name == b"accept-encoding":
                        accept_encoding = val
                    elif name == b"if-none-match":
                        if_none_match = val
                    elif name == b"connection":
                        conn_header = val.lower()
                    elif name == b"content-length":
                        try:
                            content_length = max(0, int(val))
                        except ValueError:
                            content_length = 0
                    elif self.access_log:
                        if name == b"x-forwarded-for":
                            xff = val
                        elif name == b"x-real-ip":
                            x_real_ip = val

                if content_length > 0:
                    if content_length > 65536:
                        writer.write(ERR_400_CLOSE)
                        await writer.drain()
                        break
                    await asyncio.wait_for(
                        reader.readexactly(content_length),
                        timeout=KEEPALIVE_TIMEOUT_SEC,
                    )

                is_last = req_idx + 1 >= MAX_REQUESTS_PER_CONN
                if version == "HTTP/1.0":
                    keep_alive = ("keep-alive" in conn_header) and not is_last
                else:
                    keep_alive = ("close" not in conn_header) and not is_last

                if method not in ("GET", "HEAD"):
                    writer.write(ERR_405_KA if keep_alive else ERR_405_CLOSE)
                    await writer.drain()
                    if self.access_log:
                        self._log(xff, x_real_ip, peer_ip, method, target, 405)
                    if not keep_alive:
                        break
                    continue

                raw_path = urlsplit(target).path
                clean_path = unquote(raw_path)

                if clean_path == "/healthz":
                    entry: AssetEntry | None = self.health_entry
                else:
                    entry = resolve_route(clean_path, self.assets)

                if entry is None:
                    writer.write(ERR_404_KA if keep_alive else ERR_404_CLOSE)
                    await writer.drain()
                    if self.access_log:
                        self._log(xff, x_real_ip, peer_ip, method, target, 404)
                    if not keep_alive:
                        break
                    continue

                if if_none_match and etag_matches(if_none_match, entry.etag):
                    writer.write(entry.head_304_ka if keep_alive else entry.head_304_close)
                    await writer.drain()
                    if self.access_log:
                        self._log(xff, x_real_ip, peer_ip, method, target, 304)
                    if not keep_alive:
                        break
                    continue

                use_gz = (
                    entry.gz is not None
                    and entry.gz_head_ka is not None
                    and entry.gz_head_close is not None
                    and "gzip" in accept_encoding.lower()
                )
                if use_gz:
                    headers = entry.gz_head_ka if keep_alive else entry.gz_head_close
                    body = entry.gz
                else:
                    headers = entry.raw_head_ka if keep_alive else entry.raw_head_close
                    body = entry.raw

                assert headers is not None and body is not None
                writer.write(headers)
                if method == "GET":
                    writer.write(body)
                await writer.drain()

                if self.access_log:
                    self._log(xff, x_real_ip, peer_ip, method, target, 200)

                if not keep_alive:
                    break
        except (ConnectionResetError, BrokenPipeError, asyncio.IncompleteReadError):
            pass
        finally:
            try:
                writer.close()
                await writer.wait_closed()
            except Exception:
                pass

    @staticmethod
    def _log(
        xff: str,
        x_real_ip: str,
        peer_ip: str,
        method: str,
        target: str,
        status: int,
    ) -> None:
        client = xff.split(",")[0].strip() if xff else (x_real_ip or peer_ip)
        sys.stdout.write(f'{client} "{method} {target}" {status}\n')
        sys.stdout.flush()


def default_dist_dir() -> Path:
    script_dir = Path(__file__).resolve().parent
    for candidate in (script_dir.parent / "dist", script_dir / "dist", Path("dist")):
        if candidate.is_dir():
            return candidate
    return Path("dist")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="High-concurrency in-memory asyncio static server with /healthz"
    )
    parser.add_argument("--host", default="0.0.0.0", help="Bind address (default: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=19178, help="Listen port (default: 19178)")
    parser.add_argument("--dir", type=Path, default=default_dist_dir(), help="Static root directory")
    parser.add_argument(
        "--access-log",
        action="store_true",
        help="Enable per-request stdout access logging (disabled by default for peak throughput)",
    )
    return parser.parse_args(argv)


async def run_server(args: argparse.Namespace) -> int:
    serve_dir = args.dir.resolve()
    if not (serve_dir / "index.html").is_file():
        sys.stderr.write(f"Error: index.html not found in {serve_dir}\n")
        return 1

    app_version = resolve_version(serve_dir)
    assets, health_entry = load_static_assets(serve_dir, app_version)
    http_server = AsyncHttpServer(assets, health_entry, access_log=args.access_log)

    server = await asyncio.start_server(
        http_server.handle_client,
        host=args.host,
        port=args.port,
        backlog=2048,
        reuse_address=True,
        limit=65536,
    )

    stop_event = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, stop_event.set)
        except NotImplementedError:
            pass

    sys.stdout.write(
        f"mayuan-exam-prep ({app_version}) serving {serve_dir} on http://{args.host}:{args.port} (asyncio)\n"
    )
    sys.stdout.flush()

    try:
        await stop_event.wait()
    finally:
        server.close()
        await server.wait_closed()
    return 0


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        return asyncio.run(run_server(args))
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
