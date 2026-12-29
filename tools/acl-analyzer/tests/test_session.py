"""History, comparison and export tests with synthetic cards. No device is used."""
import http.client
import json
import re
import threading
import unittest

from furia_acl import analyze
from furia_acl.gui import build_report, make_server
from furia_acl.reader import ReaderError
from furia_acl.session import History, UnknownReading
from test_reader import OTHER_UID, UID, synthetic_uid

UID_A, UID_B, RANDOM = UID, OTHER_UID, synthetic_uid(8, 1)


def card(uid=UID_A, acl="FF0780", locked=(), sak="08"):
    return {"uid": uid, "atqa": "00 04", "sak": sak, "sectors": [
        {"sector": n, "read": n not in locked, "analysis": None if n in locked else analyze(acl)}
        for n in range(16)] if sak == "08" else []}


def fail(code="no_card"):
    def run():
        raise ReaderError(code)
    return run


def spaced(uid):
    return " ".join(uid[i:i + 2] for i in range(0, len(uid), 2))


def contains_uid(value, uid):
    return uid in re.sub(r"[^0-9A-F]", "", json.dumps(value).upper())


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.history = History(limit=4, now=lambda: "2000-01-01T00:00:00+00:00")

    def add(self, *args, **kwargs):
        return self.history.read(lambda: card(*args, **kwargs))

    def test_reading_has_id_time_and_source(self):
        first, second = self.add(), self.add()
        self.assertRegex(first["id"], r"^[0-9A-F]{6}-001$")
        self.assertNotEqual(first["id"], second["id"])
        self.assertEqual((first["time"], first["source"]), ("2000-01-01T00:00:00+00:00", "physical"))
        self.assertRegex(History().read(card)["time"], r"T\d\d:\d\d:\d\d[+-]\d\d:\d\d$")

    def test_uid_is_masked_everywhere_except_reveal(self):
        a, b = self.add(), self.add(UID_B)
        for view in (a, b, self.history.listing(), self.history.compare(a["id"], b["id"])):
            self.assertFalse(contains_uid(view, UID_A) or contains_uid(view, UID_B))
        self.assertEqual(self.history.reveal(b["id"]), {"uid": spaced(UID_B)})
        with self.assertRaises(UnknownReading):
            self.history.reveal(a["id"])  # Only the current reading.

    def test_uid_changes(self):
        self.assertEqual(self.add()["uid_change"], {"status": "first", "previous": None})
        same, other, back = self.add(), self.add(UID_B), self.add()
        self.assertEqual(same["uid_change"]["status"], "same")
        self.assertEqual(other["uid_change"], {"status": "different", "previous": same["id"]})
        self.assertEqual([r["uid_group"] for r in (same, other, back)], [1, 2, 1])

    def test_random_uid_is_inconclusive(self):
        self.add(RANDOM)
        again = self.add(RANDOM)
        self.assertTrue(again["uid"]["possibly_random"])
        self.assertEqual(again["uid_change"]["status"], "inconclusive")

    def test_failure_invalidates_the_current_result(self):
        good = self.add()
        with self.assertRaises(ReaderError):
            self.history.read(fail())
        listing = self.history.listing()
        self.assertIsNone(listing["current"])
        self.assertEqual((listing["entries"][0]["ok"], listing["entries"][0]["error"]), (False, "no_card"))
        with self.assertRaises(UnknownReading):
            self.history.reveal(good["id"])
        with self.assertRaises(UnknownReading):
            self.history.export(listing["entries"][0]["id"])

    def test_unexpected_failure_is_reported_without_details(self):
        self.add()
        with self.assertRaises(ReaderError) as caught:
            self.history.read(lambda: {}[UID_A])
        self.assertEqual(caught.exception.code, "internal")
        self.assertIsNone(self.history.listing()["current"])

    def test_busy_is_not_recorded(self):
        with self.assertRaises(ReaderError):
            self.history.read(fail("busy"))
        self.assertEqual(self.history.listing()["entries"], [])

    def test_limit_and_clear(self):
        first = self.add()
        for _ in range(4):
            self.add()
        self.assertEqual(len(self.history.listing()["entries"]), 4)
        with self.assertRaises(UnknownReading):
            self.history.export(first["id"])
        self.history.clear()
        self.assertEqual(self.history.listing()["entries"], [])
        self.assertIsNone(self.history.listing()["current"])

    def test_compare(self):
        a, b = self.add(locked=(5,)), self.add(UID_B, "0F078F")
        result = self.history.compare(a["id"], b["id"])
        self.assertEqual(result["uid_relation"], "different")
        self.assertEqual(result["sectors"][0]["status"], "different")
        self.assertEqual(len(result["sectors"][0]["comparison"]["changes"]), 4)
        self.assertEqual(result["sectors"][5]["status"], "not_comparable")
        same = self.history.compare(a["id"], self.add()["id"])
        self.assertEqual((same["uid_relation"], same["sectors"][0]["status"]), ("same", "same"))
        self.assertEqual(self.history.compare(a["id"], self.add(sak="20")["id"])["sectors"], [])
        with self.assertRaises(ValueError):
            self.history.compare(a["id"], a["id"])

    def test_export_is_anonymized(self):
        a, b = self.add(), self.add(UID_B, "0F078F")
        for report in (self.history.export(a["id"]), self.history.export(a["id"], b["id"])):
            text = json.dumps(report)
            for private in (a["id"], b["id"], a["id"][:6], "2000-01-01", "uid_group", "masked"):
                self.assertNotIn(private, text)
            self.assertFalse(contains_uid(report, UID_A) or contains_uid(report, UID_B))
            self.assertEqual((report["source"], report["anonymized"]), ("physical", True))
        self.assertTrue(report["comparison"]["uid_is_not_proof_of_authenticity"])
        self.assertEqual([r["label"] for r in report["readings"]], ["Reading 1", "Reading 2"])

    def test_synthetic_and_physical_are_separate(self):
        self.assertEqual(build_report(["FF0780"])["source"], "synthetic")
        self.assertEqual(self.history.listing()["entries"], [])


class HistoryApiTests(unittest.TestCase):
    def setUp(self):
        self.server = make_server()
        thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def post(self, path, payload, origin=None):
        port = self.server.server_port
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
        try:
            conn.request("POST", "/api/" + path, json.dumps(payload), {
                "Origin": origin or f"http://127.0.0.1:{port}", "Content-Type": "application/json"})
            response = conn.getresponse()
            return response.status, json.loads(response.read())
        finally:
            conn.close()

    def test_flow(self):
        self.server.read_card = card
        a = self.post("read", {})[1]["id"]
        self.server.read_card = lambda: card(UID_B)
        b = self.post("read", {})[1]["id"]
        self.assertEqual(self.post("compare", {"a": a, "b": b})[1]["uid_relation"], "different")
        self.assertEqual(self.post("reveal", {"reading": b}), (200, {"uid": spaced(UID_B)}))
        self.assertTrue(self.post("export", {"a": a, "b": b})[1]["anonymized"])
        self.server.read_card = fail()
        self.assertEqual(self.post("read", {}), (503, {"error": "no_card"}))
        self.assertEqual(self.post("reveal", {"reading": b})[0], 404)
        self.assertEqual(self.post("clear", {})[1]["entries"], [])
        self.assertEqual(self.post("export", {"reading": a})[0], 404)

    def test_rejections(self):
        for path, payload in (("read", {"port": "COM1"}), ("reveal", {}), ("compare", {"a": "x"}),
                              ("export", {"reading": "x", "uid": True}), ("clear", [])):
            self.assertEqual(self.post(path, payload)[0], 400, path)
        for value in (["x"], {"x": 1}, None, 5):
            self.assertEqual(self.post("reveal", {"reading": value})[0], 404)
        for path in ("history", "reveal", "clear", "compare", "export"):
            self.assertEqual(self.post(path, {}, "https://example.org")[0], 403)


if __name__ == "__main__":
    unittest.main()
