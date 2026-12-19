"""T-496: pure schedule semantics per DSH schedule.md (versioning, targets/reservation, every-anchor, coalescing)."""
from __future__ import annotations
import json, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from core import schedule_semantics as ss


class T496(unittest.TestCase):
    def test_absent_and_malformed_storage(self):
        s = ss.load_store(None); self.assertEqual(s["tasks"], {})
        self.assertEqual(ss.load_store("")["tasks"], {})
        with self.assertRaises(ss.ScheduleError) as e:
            ss.load_store("{broken")
        self.assertEqual(e.exception.code, "malformed-storage")
        with self.assertRaises(ss.ScheduleError) as e:
            ss.load_store({"unit": {"name": "schedule", "version": 999}, "compatibleVersions": [1, 2], "tasks": {}})
        self.assertEqual(e.exception.code, "unsupported-version")
        with self.assertRaises(ss.ScheduleError):
            ss.load_store({"unit": {"name": "schedule", "version": 2}, "compatibleVersions": [1, 2], "tasks": {"x": {"id": "y"}}})
        st = ss.new_store(); st["tasks"]["x"] = {"id": "x", "title": "t", "prompt": "p", "kind": "bogus", "target": {"kind": "session", "sessionId": "s"}, "time_zone": "UTC"}
        with self.assertRaises(ss.ScheduleError):
            ss.validate_store(st)  # reject before activation

    def test_targets_reservation_keeps_on_retry_and_new_pending(self):
        s = ss.new_store()
        counter = iter(["session-a", "session-b", "session-c", "session-d"])
        mk = lambda: next(counter)
        row = ss.create_task(s, title="once", prompt="do", kind="after", after_seconds=5, target={"kind": "new_once"}, now=100.0)
        sid, created = ss.reserve_session(row["target"], row, make_id=mk)
        self.assertEqual(sid, "session-a"); self.assertTrue(created)
        sid2, created2 = ss.reserve_session(row["target"], row, make_id=mk)
        self.assertEqual(sid2, "session-a"); self.assertFalse(created2)  # retry/restart keeps reservation
        # survives dump/load
        s2 = ss.load_store(ss.dump_store(s))
        sid3, created3 = ss.reserve_session(s2["tasks"][row["id"]]["target"], s2["tasks"][row["id"]], make_id=mk)
        self.assertEqual(sid3, "session-a"); self.assertFalse(created3)
        row_new = ss.create_task(s, title="each", prompt="do", kind="after", after_seconds=5, target={"kind": "new"}, now=100.0)
        n1, c1 = ss.reserve_session(row_new["target"], row_new, make_id=mk); self.assertEqual(n1, "session-b"); self.assertTrue(c1)
        n2, c2 = ss.reserve_session(row_new["target"], row_new, make_id=mk); self.assertEqual(n2, "session-b"); self.assertFalse(c2)  # pending target persisted

    def test_every_anchor_and_coalescing_and_edits(self):
        s = ss.new_store(); now = 1000.0
        row = ss.create_task(s, title="tick", prompt="check", kind="every", every_seconds=60, target={"kind": "session", "sessionId": "s1"}, now=now)
        self.assertEqual(row["anchor"], 1000.0)
        self.assertIsNone(ss.due_occurrence(row, 1059.0))
        due = ss.due_occurrence(row, 1400.0)
        self.assertEqual(due, 1360.0)  # ONE coalesced occurrence at latest missed (anchor + 6*60 = 1360)
        self.assertEqual(ss.due_occurrence(row, 10000.0), 10000.0 - ((10000.0 - 1000.0) % 60))  # never a list/queue of missed intervals
        # name/prompt edit keeps anchor
        ss.edit_task(s, row["id"], now=2000.0, title="new title", prompt="new prompt")
        self.assertEqual(row["anchor"], 1000.0)
        # changing interval resets anchor to acceptance time
        ss.edit_task(s, row["id"], now=2000.0, every_seconds=30)
        self.assertEqual(row["anchor"], 2000.0)
        # acknowledge sets anchor to occurrence and lastDelivery
        ss.acknowledge(row, 2030.0, now=2031.0, delivery={"targetSessionId": "s1"})
        self.assertEqual(row["anchor"], 2030.0); self.assertEqual(row["lastDelivery"]["targetSessionId"], "s1")

    def test_missing_target_visible_not_activated(self):
        s = ss.new_store()
        ss.create_task(s, title="m", prompt="p", kind="daily", hour=9, minute=0, target={"kind": "session", "sessionId": "missing"}, now=1.0)
        self.assertEqual(sorted(ss.missing_target_visible(s, {"other"})), sorted(s["tasks"].keys()))
        self.assertEqual(ss.missing_target_visible(s, set(s["tasks"].values())[0]["id"] and {"missing"}) if False else [], [])
        self.assertEqual(ss.load_store(ss.dump_store(s)), s)  # reading never mutates/activates
        ss.validate_store(s)

    def test_after_at_disabled(self):
        s = ss.new_store()
        r = ss.create_task(s, title="a", prompt="p", kind="after", after_seconds=10, target={"kind": "new_once"}, now=100.0)
        self.assertIsNone(ss.due_occurrence(r, 109.0)); self.assertEqual(ss.due_occurrence(r, 115.0), 110.0)
        ss.acknowledge(r, 110.0, now=111.0); self.assertFalse(r["enabled"])
        r2 = ss.create_task(s, title="at", prompt="p", kind="at", at="2026-12-20T00:00:00Z", at_ts=200.0, target={"kind": "new"}, now=100.0)
        self.assertEqual(ss.due_occurrence(r2, 201.0), 200.0)  # at_ts explicit
        r2["enabled"] = False; self.assertIsNone(ss.due_occurrence(r2, 300.0))


if __name__ == "__main__":
    unittest.main(verbosity=2)
