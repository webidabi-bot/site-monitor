import copy
import json
import socket
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from monitor import classify, parse_json, probe, run_checks, validate_config
from server import make_server


class Fixture(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        if self.path == '/slow':
            time.sleep(.15)
        if self.path == '/timeout':
            time.sleep(.4)
        code = {'/missing': 404, '/error': 500, '/auth': 401, '/rate': 429, '/redirect': 302}.get(self.path, 200)
        self.send_response(code)
        if code == 302:
            self.send_header('Location', '/healthy')
        self.end_headers()


def start(server):
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = start(ThreadingHTTPServer(('127.0.0.1', 0), Fixture))
        cls.base = f'http://127.0.0.1:{cls.fixture.server_port}'
        cls.dashboard = start(make_server(0))
        cls.origin = f'http://127.0.0.1:{cls.dashboard.server_port}'

    @classmethod
    def tearDownClass(cls):
        for server in [cls.fixture, cls.dashboard]:
            server.shutdown()
            server.server_close()

    def site(self, path='/healthy'):
        return {'id': 'example', 'name': 'Fictional test', 'url': self.base + path}

    def test_validation_and_immutability(self):
        config = {'sites': [self.site()]}
        before = copy.deepcopy(config)
        result = validate_config(config)
        self.assertEqual(config, before)
        self.assertEqual(result['slowMs'], 800)
        for invalid in [None, [], {}, {'sites': []}, {'sites': [self.site()] * 51}, {'sites': [self.site(), self.site()]}, {'sites': [self.site()], 'extra': 1}, {'sites': [self.site()], 'slowMs': True}, {'sites': [self.site()], 'timeoutSeconds': float('nan')}, {'sites': [self.site()], 'timeoutSeconds': 20}]:
            with self.assertRaises(ValueError):
                validate_config(invalid)
        for url in ['file:///etc/passwd', 'ftp://example.com', 'https://user:pass@example.com', 'http://example.com:bad', 'http://example.com/#fragment', 'http://example.com/\n', 'https://']:
            with self.assertRaises(ValueError):
                validate_config({'sites': [{**self.site(), 'url': url}]})

    def test_json_boundaries(self):
        for value in [b'{', b'\xff', b' ' * (256 * 1024 + 1), b'{"slowMs":NaN}']:
            with self.assertRaises(ValueError):
                parse_json(value)

    def test_http_results_and_redirect_not_followed(self):
        for path, status, code in [('/healthy', 'up', 200), ('/missing', 'down', 404), ('/error', 'down', 500), ('/auth', 'down', 401), ('/rate', 'down', 429), ('/redirect', 'redirect', 302)]:
            result = probe(self.site(path), 1, 1000)
            self.assertEqual((result['status'], result['http']), (status, code))
            self.assertIsInstance(result['ms'], int)
            self.assertIsNone(result['error'])
            if code == 302:
                self.assertEqual(result['redirectTo'], '/healthy')

    def test_slow_timeout_and_connection_error(self):
        self.assertEqual(probe(self.site('/slow'), 1, 50)['status'], 'slow')
        result = probe(self.site('/timeout'), .1, 800)
        self.assertEqual(result['status'], 'down')
        self.assertIsNone(result['http'])
        self.assertIsNone(result['ms'])
        self.assertTrue(result['error'])
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
        failed = probe({**self.site(), 'url': f'http://127.0.0.1:{port}/'}, .1, 800)
        self.assertEqual(failed['status'], 'down')
        self.assertTrue(failed['error'])

    def test_threshold_boundary(self):
        self.assertEqual(classify(200, 800, 800), 'up')
        self.assertEqual(classify(200, 801, 800), 'slow')
        self.assertEqual(classify(302, 2000, 800), 'redirect')

    def test_report_order_and_serialization(self):
        config = {'sites': [self.site('/slow'), {**self.site(), 'id': 'second'}], 'slowMs': 50, 'timeoutSeconds': 1}
        before = copy.deepcopy(config)
        report = run_checks(config)
        self.assertEqual(config, before)
        self.assertEqual([s['id'] for s in report['sites']], ['example', 'second'])
        self.assertEqual(report['schema'], 1)
        self.assertEqual(json.loads(json.dumps(report)), report)

    def request(self, body, origin=None, mime='application/json'):
        request = urllib.request.Request(self.origin + '/api/check', data=body, headers={'Origin': origin or self.origin, 'Content-Type': mime})
        try:
            with urllib.request.urlopen(request) as response:
                return response.status, json.load(response)
        except urllib.error.HTTPError as error:
            with error:
                return error.code, json.load(error)

    def test_dashboard_api_and_invalid_input(self):
        with urllib.request.urlopen(self.origin + '/') as response:
            self.assertIn(b'Site Monitor', response.read())
        code, report = self.request(json.dumps({'sites': [self.site()]}).encode())
        self.assertEqual(code, 200)
        self.assertEqual(report['sites'][0]['status'], 'up')
        self.assertEqual(self.request(b'{')[0], 400)
        self.assertEqual(self.request(b'{}')[0], 400)
        self.assertEqual(self.request(b'{}', origin='https://example.com')[0], 403)
        self.assertEqual(self.request(b'{}', mime='text/plain')[0], 415)
        self.dashboard.check_lock.acquire()
        try:
            self.assertEqual(self.request(b'{}')[0], 409)
        finally:
            self.dashboard.check_lock.release()
        for path in ['/monitor.py', '/.git/config', '/../../etc/passwd']:
            try:
                urllib.request.urlopen(self.origin + path)
                self.fail('Source path exposed')
            except urllib.error.HTTPError as error:
                error.close()


if __name__ == '__main__':
    unittest.main()
