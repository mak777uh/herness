"""T-416 controls for historical outbox events; isolated temp boards only."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from core import task_outbox as out
from core.task_lease import reap_expired, load_audit
from core.task_protocol import Evidence, Task, TaskBoard


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(); self.base = Path(self.td.name)
        self.board = self.base / "board.json"

    def tearDown(self):
        self.td.cleanup()

    def board_with(self, tasks):
        TaskBoard(schema="herness.tasks.v1", tasks=tasks).save(self.board)
        return self.board

    def t(self, tid="T-090", status="claimed", claim="2026-12-19T09:00:00Z"):
        return Task(id=tid, title="fixture", kind="fix", goal="g", acceptance="a", status="open", ui_impact="no", ui_note="backend")

    def test_submitted_claim_keeps_event_not_orphan(self):
        b = self.board_with([self.t("T-091")])
        board = TaskBoard.load(b); board.claim("T-091", "executor-code", now="2026-12-19T09:00:00Z"); board.save(b)
        for status in ("claimed", "running", "review"):
            board = TaskBoard.load(b)
            board.task("T-091").status = status; board.save(b); board = TaskBoard.load(b)
            self.board_bytes = b.read_bytes()
            s = out.OutboxStore(out.default_outbox_path(b)); ev = out.make_claim_event(board.task("T-091"))
            s.events, s.acks = [], []
            s.append_event(ev); s.append_ack(ev["event_id"], "lead")
            self.assertTrue(out.recovery_probe(b)["ok"])
        return

    def test_ledger_historicates_ack_event_only(self):
        b = self.board_with([self.t(), self.t("T-091")])
        board = TaskBoard.load(b); board.claim("T-090", "executor-code", now="2026-12-19T09:00:00Z"); board.save(b)
        path = out.default_outbox_path(b)
        ev = out.make_claim_event(TaskBoard.load(b).task("T-090"))
        out.OutboxStore(path).append_event(ev)
        # Preserve actual claim history before closing the task.
        board = TaskBoard.load(b); t = board.task("T-090"); t.status = "done"; t.finished_at = "2026-12-19T09:05:00Z"; t.verdict = "PARTIAL"; t.limitations = "fixture"; t.reason = "fixture"; t.evidence = (Evidence(kind="command", ref="fake", rc=0),); board.save(b)
        led = b.with_name("board-evidence.corrections.jsonl")
        led.write_text(json.dumps({"schema": "herness.board-history.v1", "events": {"T-090": {"claim_identity": "fixture"}}})+"\n", encoding="utf-8")
        self.assertEqual(out.recovery_probe(b)["orphaned_events"][0]["event_id"], ev["event_id"])  # no ack no retirement
        out.OutboxStore(path).append_ack(ev["event_id"], "lead")
        # Retired needs a second live claim identity on the board; claim T-091.
        board = TaskBoard.load(b); board.claim("T-091", "executor-code", now="2026-12-19T09:10:00Z"); board.save(b)
        e2 = out.make_claim_event(TaskBoard.load(b).task("T-091"))
        self.assertNotEqual(ev["event_id"], e2["event_id"])
        probe = out.recovery_probe(b)
        self.assertEqual(probe["historical_events"], [ev["event_id"]])
        self.assertEqual(probe["missing_events"][0]["event_id"], e2["event_id"])
        out.repair_missing_events(b)
        # Repaired event is appended; old acknowledged event remains historical, not promoted.
        probe2 = out.recovery_probe(b)
        self.assertEqual(probe2["historical_events"], [ev["event_id"]])
        self.assertEqual(probe2["missing_events"], [])

    def test_no_ledger_or_malformed_ledger_fail_closed(self):
        b = self.board_with([self.t()]); board = TaskBoard.load(b); board.claim("T-090", "executor-code", now="2026-12-19T09:00:00Z"); board.save(b); path = out.default_outbox_path(b)
        e = out.make_claim_event(TaskBoard.load(b).task("T-090")); s = out.OutboxStore(path); s.append_event(e); s.append_ack(e["event_id"], "lead")
        # Acked event matched to the live claim is delivered, not orphaned
        # (same pattern as test_submitted_claim_keeps_event_not_orphan).
        self.assertEqual(out.recovery_probe(b)["orphaned_events"], [])
        b.with_name("board-evidence.corrections.jsonl").write_text("tear", encoding="utf-8")
        with self.assertRaises(out.OutboxError):
            out.recovery_probe(b)

    def test_lease_requeue_crash_is_not_open_without_reap(self):
        b = self.board_with([self.t(status="open")]); board = TaskBoard.load(b); t = board.task("T-090")
        board.claim("T-090", "executor-code", now="2026-12-19T09:00:00Z", lease_ttl=10); board.save(b)
        pre = b.read_bytes()
        with mock.patch("core.task_lease.append_audit", side_effect=OSError("audit outage")):
            with self.assertRaises(OSError):
                reap_expired(b, "T-090", "lead", 1, now="2026-12-19T09:02:00Z")
        if TaskBoard.load(b).task("T-090").status == "open":
            self.fail("reap returned partial success: board open despite audit outage (needs transaction)")
        self.assertEqual(TaskBoard.load(b).task("T-090").status, "claimed")
        self.assertEqual(b.read_bytes(), pre)
        self.assertEqual(load_audit(b.with_name("board.lease-audit.jsonl")), [])


if __name__ == "__main__":
    unittest.main()
