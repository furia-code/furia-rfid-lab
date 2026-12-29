"""Reader tests with synthetic client output. No device is used."""
import http.client
import json
import re
import threading
import unittest
from unittest import mock

from furia_acl import reader
from furia_acl.gui import make_server
from furia_acl.reader import ReaderError, parse_access, read_card

SECRET = "5A"  # Marks bytes that must never leave the reader module.
PING = "[+] Ping response received in 0.5 ms and content ( ok )\n"


def row(block, acl):
    data = [SECRET] * 6 + [acl[i:i + 2] for i in (0, 2, 4)] + [SECRET] * 7
    return f"[=] {block:3d} | {' '.join(data)} | ZZZZ\n"


def fake_output(commands, sak="08", locked=(5,)):
    out = PING
    for command in commands:
        out += f"[usb|script] pm3 --> {command}\n"
        if command.startswith("hf 14a") and sak:
            out += f"[+]  UID: {' '.join([SECRET] * 4)}\n[+] ATQA: 00 04\n[+]  SAK: {sak} [2]\n"
        match = re.search(r"--blk (\d+)", command)
        if match:
            block = int(match.group(1))
            out += "[#] Auth error\n" if block // 4 in locked else row(
                block, "0F078F" if block == 7 else "FF0780")
    return out


def fake_run(_client, _port, commands):
    return fake_output(commands)


class ReaderTests(unittest.TestCase):
    def setUp(self):
        for name in ("find_client", "find_port"):
            patcher = mock.patch.object(reader, name, lambda value=None: "fake")
            patcher.start()
            self.addCleanup(patcher.stop)

    def code(self, run):
        with self.assertRaises(ReaderError) as caught:
            read_card(run=run)
        return caught.exception.code

    def test_read(self):
        report = read_card(run=fake_run)
        self.assertEqual(len(report["sectors"]), 16)
        self.assertEqual(report["sectors"][0]["analysis"]["acl"], "FF0780")
        self.assertEqual(report["sectors"][1]["analysis"]["acl"], "0F078F")
        self.assertEqual(report["sectors"][5], {"sector": 5, "read": False, "analysis": None})

    def test_private_data_is_not_returned(self):
        text = json.dumps(read_card(run=fake_run))
        for private in (SECRET, "UID", reader.FACTORY_KEY, "ZZZZ"):
            self.assertNotIn(private, text)

    def test_only_read_commands_and_one_key(self):
        for command in reader.IDENTIFY + reader.READ:
            self.assertRegex(command, r"^(hw ping|hf 14a reader --skip|hf mf rdbl --blk \d+ -a -k F{12})$")
        self.assertEqual(len(reader.READ), 17)

    def test_other_cards_get_no_key(self):
        calls = []

        def run(_client, _port, commands):
            calls.append(commands)
            return fake_output(commands, sak="20")
        self.assertEqual(self.code(run), "unsupported")
        self.assertEqual(calls, [reader.IDENTIFY])

    def test_no_card(self):
        self.assertEqual(self.code(lambda *a: fake_output(a[2], sak=None)), "no_card")

    def test_lost_first_command_is_retried_once(self):
        calls = []

        def run(client, port, commands):
            calls.append(commands)
            return "timeout" if len(calls) == 1 else fake_run(client, port, commands)
        self.assertEqual(len(read_card(run=run)["sectors"]), 16)
        self.assertEqual(len(calls), 3)
        self.assertEqual(self.code(lambda *a: ""), "no_response")

    def test_concurrent_read_is_refused_and_lock_released(self):
        def run(client, port, commands):
            self.assertEqual(self.code(fake_run), "busy")
            return fake_run(client, port, commands)
        read_card(run=run)
        read_card(run=fake_run)

    def test_parser_ignores_unexpected_rows(self):
        self.assertEqual(parse_access(row(3, "FF0780")), {})
        self.assertEqual(parse_access("pm3 --> hf mf rdbl --blk 7 -a\n" + row(3, "FF0780")), {})


class ConfigurationTests(unittest.TestCase):
    def test_missing_client(self):
        with self.assertRaises(ReaderError) as caught:
            reader.find_client("no-such-proxmark3-client")
        self.assertEqual(caught.exception.code, "client_missing")

    def test_port_format(self):
        self.assertEqual(reader.find_port("COM5"), "COM5")
        for bad in ("COM5 -f", "--flash", "/dev/x;y"):
            with self.assertRaises(ReaderError):
                reader.find_port(bad)


class ReadApiTests(unittest.TestCase):
    def setUp(self):
        self.server = make_server()
        thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def post(self, body="{}", origin=None):
        port = self.server.server_port
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
        try:
            conn.request("POST", "/api/read", body, {
                "Origin": origin or f"http://127.0.0.1:{port}", "Content-Type": "application/json"})
            response = conn.getresponse()
            return response.status, json.loads(response.read())
        finally:
            conn.close()

    def test_read_endpoint(self):
        self.server.read_card = lambda: {"card": "x", "sectors": []}
        self.assertEqual(self.post()[0], 200)

    def test_errors_and_rejections(self):
        self.server.read_card = mock.Mock(side_effect=ReaderError("no_card"))
        self.assertEqual(self.post(), (503, {"error": "no_card"}))
        self.server.read_card.reset_mock()
        self.assertEqual(self.post('{"port":"COM1"}')[0], 400)
        self.assertEqual(self.post(origin="https://example.org")[0], 403)
        self.server.read_card.assert_not_called()


if __name__ == "__main__":
    unittest.main()
