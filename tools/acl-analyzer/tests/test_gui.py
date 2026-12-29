import http.client
import json
import threading
import unittest
from furia_acl import __version__
from furia_acl.gui import ASSETS, build_report, make_server


class GuiReportTests(unittest.TestCase):
    def test_valid_pair(self):
        r = build_report(["FF0780", "0F078F"])
        self.assertEqual(len(r["comparison"]["changes"]), 4)
        self.assertTrue(r["comparison"]["comparable"])

    def test_invalid_pair(self):
        r = build_report(["FF0780", "FE0780"])
        self.assertFalse(r["comparison"]["comparable"])
        self.assertEqual(r["analyses"][1]["conditions"], [])

    def test_bad_inputs(self):
        for value in ([], ["x"], ["FF0780"] * 3, None, [123], "FF0780"):
            with self.assertRaises(ValueError):
                build_report(value)


class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = make_server()
        cls.port = cls.server.server_port
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def request(self, method, path, payload=None, **extra):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=3)
        headers = {"Origin": f"http://127.0.0.1:{self.port}", "Content-Type": "application/json"}
        headers.update(extra)
        try:
            conn.request(method, path, payload, headers)
            r = conn.getresponse()
            return r.status, r.read(), dict(r.getheaders())
        finally:
            conn.close()

    def test_static_and_csp(self):
        for path in ("/", "/app.js", "/style.css", "/icon.svg"):
            status, body, headers = self.request("GET", path)
            self.assertEqual(status, 200)
            self.assertTrue(body)
            self.assertIn("default-src 'none'", headers["Content-Security-Policy"])
        self.assertEqual(self.request("GET", "/../core.py")[0], 404)

    def test_valid_api(self):
        status, body, _ = self.request("POST", "/api/analyze", '{"values":["FF0780"]}')
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(body)["analyses"][0]["valid"])

    def test_invalid_api(self):
        for payload in ('{}', '{"values":["bad"]}', 'no json', 'x'*1025):
            self.assertEqual(self.request("POST", "/api/analyze", payload)[0], 400)

    def test_rejected_body_still_gets_a_reply(self):
        # Unread request data used to reset some connections on Windows.
        for _ in range(100):
            self.assertEqual(self.request("POST", "/api/analyze", "x" * 60000)[0], 400)
            self.assertEqual(self.request("POST", "/unknown", "x" * 1025)[0], 404)

    def test_bad_content_length(self):
        for size in ("abc", "-1", "0"):
            self.assertEqual(self.request("POST", "/api/analyze", None, **{"Content-Length": size})[0], 400)

    def test_displayed_version(self):
        self.assertIn(f"v{__version__}<", (ASSETS / "index.html").read_text(encoding="utf-8"))

    def test_origin_and_host(self):
        self.assertEqual(self.request("POST", "/api/analyze", '{}', Origin="https://example.org")[0], 403)
        self.assertEqual(self.request("GET", "/", Host="example.org")[0], 403)

    def test_wrong_type_and_path(self):
        self.assertEqual(self.request("POST", "/api/analyze", '{}', **{"Content-Type":"text/plain"})[0], 415)
        self.assertEqual(self.request("POST", "/unknown", '{}')[0], 404)
