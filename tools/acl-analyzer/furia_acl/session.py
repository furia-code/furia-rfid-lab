"""Temporary, in-memory history of physical readings.

Raw identifiers stay inside this module. Public views are masked, and exported
reports are built field by field so that new data is never included by accident.
"""
from collections import OrderedDict
from datetime import datetime
import secrets
import threading

from . import __version__, compare
from .reader import ReaderError, is_random_uid, technology

LIMIT = 20
EXPORT_NOTE = ("Anonymized: no UID, reading ID, date or time. ATQA, SAK and access bytes are "
               "kept and may still help to recognize a deployment; review before sharing.")


class UnknownReading(LookupError):
    pass


def _now():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _uid_relation(a, b):
    if is_random_uid(a["uid"]) or is_random_uid(b["uid"]):
        return "inconclusive"
    return "same" if a["uid"] == b["uid"] else "different"


def _compare_sectors(a, b):
    rows = []
    for left, right in zip(a["sectors"], b["sectors"]):
        before, after = left["analysis"], right["analysis"]
        result = compare(before, after) if before and after else {"comparable": False, "changes": []}
        status = ("not_comparable" if not result["comparable"] else
                  "different" if before["acl"] != after["acl"] else "same")
        rows.append({"sector": left["sector"], "status": status, "analyses": [before, after],
                     "comparison": result})
    return rows


class History:
    def __init__(self, limit=LIMIT, now=_now):
        self._limit, self._now = limit, now
        self._session = secrets.token_hex(3).upper()
        self._lock = threading.RLock()
        self._count = self._groups = 0
        self._entries = OrderedDict()
        self._current = None

    # -- recording ---------------------------------------------------------
    def read(self, read_card):
        """Run one reading. The previous result stops being current before it starts."""
        with self._lock:
            self._current = None
        try:
            card = read_card()
        except ReaderError as exc:
            if exc.code != "busy":  # A refused request is not a reading.
                self._add({"error": exc.code})
            raise
        except Exception:
            self._add({"error": "internal"})
            raise ReaderError("internal") from None
        return self._add({"card": card})

    def _add(self, entry):
        with self._lock:
            self._count += 1
            entry.update(id=f"{self._session}-{self._count:03d}", time=self._now())
            card = entry.get("card")
            if card:
                good = [e for e in self._entries.values() if e.get("card")]
                last = good[-1] if good else None
                relation = _uid_relation(last["card"], card) if last else "first"
                entry["uid_change"] = {"status": relation, "previous": last["id"] if last else None}
                same = next((e for e in good if e["card"]["uid"] == card["uid"]), None)
                if not same:
                    self._groups += 1
                entry["uid_group"] = same["uid_group"] if same else self._groups
            self._entries[entry["id"]] = entry
            while len(self._entries) > self._limit:
                self._entries.popitem(last=False)
            self._current = entry["id"] if card else None
            return self._public(entry)

    def clear(self):
        with self._lock:
            self._entries.clear()
            self._current = None

    # -- views -------------------------------------------------------------
    def _get(self, reading):
        entry = self._entries.get(reading) if isinstance(reading, str) else None
        if not entry or not entry.get("card"):
            raise UnknownReading("unknown_reading")
        return entry

    @staticmethod
    def _summary(entry):
        view = {"id": entry["id"], "time": entry["time"], "source": "physical", "ok": "card" in entry}
        if not view["ok"]:
            return {**view, "error": entry["error"]}
        card = entry["card"]
        size = len(card["uid"]) // 2
        return {**view,
                "uid": {"masked": " ".join(["••"] * size), "length": size,
                        "possibly_random": is_random_uid(card["uid"])},
                "uid_group": entry["uid_group"], "uid_change": entry["uid_change"],
                "atqa": card["atqa"], "sak": card["sak"], "technology": technology(card["sak"]),
                "sectors_read": sum(s["read"] for s in card["sectors"])}

    def _public(self, entry):
        view = self._summary(entry)
        if view["ok"]:
            view["sectors"] = entry["card"]["sectors"]
        return view

    def listing(self):
        with self._lock:
            current = self._entries.get(self._current)
            return {"limit": self._limit, "current": self._public(current) if current else None,
                    "entries": [self._summary(e) for e in reversed(self._entries.values())]}

    def reveal(self, reading):
        """Return the raw UID, only for the current reading and only on request."""
        with self._lock:
            entry = self._get(reading)
            if reading != self._current:
                raise UnknownReading("unknown_reading")
            uid = entry["card"]["uid"]
            return {"uid": " ".join(uid[i:i + 2] for i in range(0, len(uid), 2))}

    def compare(self, a, b):
        with self._lock:
            left, right = self._get(a), self._get(b)
        if a == b:
            raise ValueError("Choose two different readings.")
        return {"source": "physical", "readings": [self._summary(left), self._summary(right)],
                "uid_relation": _uid_relation(left["card"], right["card"]),
                "sectors": _compare_sectors(left["card"], right["card"])}

    # -- export ------------------------------------------------------------
    def export(self, *readings):
        with self._lock:
            entries = [self._get(r) for r in readings]
        report = {"version": __version__, "source": "physical", "anonymized": True,
                  "note": EXPORT_NOTE, "readings": []}
        for number, entry in enumerate(entries, 1):
            card = entry["card"]
            report["readings"].append({
                "label": f"Reading {number}", "uid_length": len(card["uid"]) // 2,
                "atqa": card["atqa"], "sak": card["sak"], "technology": technology(card["sak"]),
                "sectors": [{"sector": s["sector"], "read": s["read"], "analysis": s["analysis"]}
                            for s in card["sectors"]]})
        if len(entries) == 2:
            compared = self.compare(*readings)
            report["comparison"] = {
                "uid_relation": compared["uid_relation"],
                "uid_is_not_proof_of_authenticity": True,
                "sectors": [{"sector": s["sector"], "status": s["status"],
                             "changes": s["comparison"]["changes"]} for s in compared["sectors"]]}
        return report
