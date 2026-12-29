"""Graphical interface using a local, loopback-only HTTP server."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import webbrowser

from . import __version__, analyze, compare
from .reader import ReaderError, read_card

ASSETS = Path(__file__).with_name("web")
FILES = {"/": ("index.html", "text/html"),
         "/style.css": ("style.css", "text/css"),
         "/app.js": ("app.js", "text/javascript"),
         "/icon.svg": ("icon.svg", "image/svg+xml")}
MAX_BODY = 1024
MAX_DRAIN = 65536


def build_report(values):
    if not isinstance(values, list) or not 1 <= len(values) <= 2:
        raise ValueError("Enter one or two ACL values.")
    results = [analyze(value) for value in values]
    report = {"version": __version__, "analyses": results}
    if len(results) == 2:
        report["comparison"] = compare(*results)
    return report


class Handler(BaseHTTPRequestHandler):
    timeout = 10  # Seconds before an idle connection is dropped.

    def log_message(self, *_):
        pass  # Never log submitted values or request paths.

    def _reply(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; script-src 'self'; style-src 'self'; "
                         "img-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status, payload):
        self._reply(status, json.dumps(payload).encode(), "application/json")

    def _local_host(self):
        return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

    def _body(self):
        """Read the body before any reply; return None if its size is not allowed.

        Closing a socket with unread data can reset the connection on Windows
        before the client receives the error response.
        """
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return None
        data = self.rfile.read(min(max(size, 0), MAX_DRAIN))
        return data if 0 < size <= MAX_BODY else None

    def _read_card(self):
        try:
            report = {"version": __version__, **self.server.read_card()}
        except ReaderError as exc:
            return self._json(503, {"error": exc.code})
        self._json(200, report)

    def do_GET(self):
        if not self._local_host():
            return self._json(403, {"error": "Local host required."})
        if self.path not in FILES:
            return self._json(404, {"error": "Not found."})
        name, mime = FILES[self.path]
        self._reply(200, (ASSETS / name).read_bytes(), mime)

    def do_POST(self):
        body = self._body()
        origin = f"http://127.0.0.1:{self.server.server_port}"
        if not self._local_host() or self.headers.get("Origin") != origin:
            return self._json(403, {"error": "Same-origin requests only."})
        if self.path not in ("/api/analyze", "/api/read"):
            return self._json(404, {"error": "Not found."})
        if self.headers.get_content_type() != "application/json":
            return self._json(415, {"error": "JSON required."})
        try:
            if body is None:
                raise ValueError("Invalid request size.")
            payload = json.loads(body)
            if self.path == "/api/read":
                if payload != {}:
                    raise ValueError("Invalid request.")
                return self._read_card()
            if not isinstance(payload, dict) or set(payload) != {"values"}:
                raise ValueError("Invalid request.")
            self._json(200, build_report(payload["values"]))
        except (ValueError, UnicodeError) as exc:
            self._json(400, {"error": str(exc)})


def make_server(port=0, client=None, reader_port=None):
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.read_card = lambda: read_card(client, reader_port)
    return server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-browser", action="store_true", help="Do not open browser automatically")
    parser.add_argument("--client", help="Proxmark3 client path (or FURIA_PM3_CLIENT)")
    parser.add_argument("--reader-port", help="reader serial port (or FURIA_PM3_PORT); detected if omitted")
    args = parser.parse_args()
    with make_server(client=args.client, reader_port=args.reader_port) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"FURIA ACL Analyzer: {url}\nPress Ctrl+C to stop.")
        if not args.no_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
