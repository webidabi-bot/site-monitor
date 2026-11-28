"""Loopback-only dashboard and manual check endpoint."""
import argparse
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from monitor import MAX_BYTES, parse_json, run_checks

ROOT = Path(__file__).resolve().parent


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass  # Do not log site lists or query strings.

    def respond(self, code, data, mime='application/json'):
        body = data if isinstance(data, bytes) else json.dumps(data, allow_nan=False).encode()
        self.send_response(code)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'self'; img-src 'self' data:; script-src 'self'; style-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):
        port = self.server.server_port
        return self.headers.get('Host') in (f'127.0.0.1:{port}', f'localhost:{port}')

    def do_GET(self):
        if not self.allowed():
            return self.respond(403, {'error': 'Use the local dashboard address.'})
        paths = {'/': ('static/index.html', 'text/html; charset=utf-8'), '/app.js': ('static/app.js', 'text/javascript; charset=utf-8'), '/styles.css': ('static/styles.css', 'text/css; charset=utf-8'), '/example.json': ('examples/sites.json', 'application/json')}
        if self.path not in paths:
            return self.respond(404, {'error': 'Not found.'})
        path, mime = paths[self.path]
        self.respond(200, (ROOT / path).read_bytes(), mime)

    def do_POST(self):
        if not self.allowed() or self.headers.get('Origin') not in (f'http://127.0.0.1:{self.server.server_port}', f'http://localhost:{self.server.server_port}'):
            return self.respond(403, {'error': 'Checks must be started from this local dashboard.'})
        if self.path != '/api/check':
            return self.respond(404, {'error': 'Not found.'})
        if self.headers.get('Content-Type', '').split(';')[0] != 'application/json':
            return self.respond(415, {'error': 'Use application/json.'})
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= MAX_BYTES:
                raise ValueError('Request must contain at most 256 KiB of JSON.')
            config = parse_json(self.rfile.read(length))
            if not self.server.check_lock.acquire(blocking=False):
                return self.respond(409, {'error': 'A check is already running. Wait for it to finish.'})
            try:
                report = run_checks(config)
            finally:
                self.server.check_lock.release()
            self.respond(200, report)
        except ValueError as error:
            self.respond(400, {'error': str(error)})


def make_server(port=8100):
    server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    server.check_lock = threading.Lock()
    return server


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Run the local Site Monitor dashboard.')
    parser.add_argument('--port', type=int, default=8100)
    args = parser.parse_args()
    with make_server(args.port) as server:
        print(f'Site Monitor: http://127.0.0.1:{server.server_port}/', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
