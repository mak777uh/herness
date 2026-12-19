import sys, unittest, json, tempfile, time
from pathlib import Path
sys.path.insert(0, r'C:\111\herness')
from core.dispatch_projection import build_dispatch_projection, check_projection, write_projection, SCHEMA

def board(tmp, tasks, updated="2026-12-19T13:00:00Z"):
    p = tmp / "board.json"
    p.write_text(json.dumps({"updated_at": updated, "tasks": tasks}), encoding="utf-8")
    return p

class T438(unittest.TestCase):
    def test_rebuild_from_live_board_stamps_source(self):
        tmp = Path(tempfile.mkdtemp())
        tasks = [{"id": "T-1", "status": "open", "ui_impact": "yes"}, {"id": "T-2", "status": "open", "ui_impact": "unknown"}, {"id": "T-3", "status": "done"}, {"id": "T-4", "status": "claimed"}]
        b = board(tmp, tasks)
        disp = tmp / "dispatch.json"
        proj = write_projection(b, disp, generated_at="2026-12-19T13:01:00Z")
        self.assertEqual(proj["schema"], SCHEMA)
        self.assertEqual(proj["open"], 2); self.assertEqual(proj["remaining_open"], 2)
        self.assertEqual(proj["unclassified_open"], ["T-2"])
        self.assertEqual(proj["source"]["source_revision"], "2026-12-19T13:00:00Z")
        self.assertEqual(len(proj["source"]["source_sha256"]), 64)
        self.assertTrue(check_projection(b, disp)["fresh"])

    def test_stale_old_schema_legacy_flags_stale(self):
        tmp = Path(tempfile.mkdtemp()); b = board(tmp, [{"id": "T-1", "status": "open"}], updated="2026-12-19T13:00:00Z")
        disp = tmp / "dispatch.json"
        disp.write_text(json.dumps({"generated_at": "2026-12-19T11:37:00Z", "remaining_open": 44, "assignments": []}), encoding="utf-8")
        chk = check_projection(b, disp)
        self.assertFalse(chk["fresh"])
        txt = "; ".join(chk["issues"])
        self.assertIn("schema missing/old", txt); self.assertIn("source_revision mismatch", txt); self.assertIn("remaining_open stale: projection=44 live open=1", txt)

    def test_open_remaining_mismatch_and_timestamp_mismatch(self):
        tmp = Path(tempfile.mkdtemp()); b = board(tmp, [{"id": "T-1", "status": "open"}, {"id": "T-2", "status": "open"}], updated="2026-12-19T13:00:00Z")
        disp = tmp / "dispatch.json"
        write_projection(b, disp, generated_at="2026-12-19T13:01:00Z")
        d = json.loads(disp.read_text(encoding="utf-8")); d["open"] = 0
        disp.write_text(json.dumps(d), encoding="utf-8")
        chk = check_projection(b, disp); self.assertFalse(chk["fresh"]); self.assertIn("open != remaining_open", "; ".join(chk["issues"]))
        # older generated_at than board updated_at
        d2 = build_dispatch_projection(b, generated_at="2026-12-19T12:00:00Z"); disp.write_text(json.dumps(d2), encoding="utf-8")
        chk2 = check_projection(b, disp); self.assertFalse(chk2["fresh"]); self.assertIn("timestamp mismatch", "; ".join(chk2["issues"]))

    def test_board_change_after_projection_invalidates(self):
        tmp = Path(tempfile.mkdtemp()); b = board(tmp, [{"id": "T-1", "status": "open"}], updated="2026-12-19T13:00:00Z")
        disp = tmp / "dispatch.json"; write_projection(b, disp, generated_at="2026-12-19T13:01:00Z")
        board(tmp, [{"id": "T-1", "status": "done"}], updated="2026-12-19T13:02:00Z")
        chk = check_projection(b, disp); self.assertFalse(chk["fresh"])
        self.assertIn("source_sha256 mismatch", "; ".join(chk["issues"]))

if __name__ == '__main__':
    unittest.main(verbosity=2)
