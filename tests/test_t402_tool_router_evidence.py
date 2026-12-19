"""Round 45 T-402 wiring: ToolRouter read-only calls can emit HSJ3 pre/post evidence pairs."""
from __future__ import annotations
import pathlib, shutil, sys, tempfile, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from core.tools import ToolRouter
from bin import host_anchor_verify as hv


class ToolRouterEvidenceWiring(unittest.TestCase):
    def test_read_list_grep_emit_valid_pairs_and_failure_status(self):
        root = pathlib.Path(tempfile.mkdtemp(prefix="t402-router-"))
        try:
            work = root / "work"; work.mkdir()
            (work / "a.txt").write_text("needle\\n", encoding="utf-8")
            journal = root / "journal.bin"
            router = ToolRouter(work)
            router.evidence_journal = str(journal)
            self.assertEqual(router.dispatch("read_file", {"path": "a.txt"}).exit_code, 0)
            self.assertEqual(router.dispatch("list_dir", {"path": "."}).exit_code, 0)
            self.assertEqual(router.dispatch("grep", {"pattern": "needle", "glob": "*.txt"}).exit_code, 0)
            self.assertEqual(router.dispatch("read_file", {"path": "missing.txt"}).exit_code, 2)
            parsed = hv.parse_hsj3(journal.read_bytes())
            self.assertEqual(len(parsed.records), 8)
            self.assertEqual(parsed.tail, b"")
            self.assertEqual(hv.verify_evidence_pairs(parsed.records), [])
            statuses = [hv._parse_evidence_payload(r).get("tool_status") for r in parsed.records if hv._parse_evidence_payload(r).get("event") == "op/post"]
            self.assertEqual(statuses, ["ok", "ok", "ok", "fail"])
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_default_router_without_journal_unchanged(self):
        root = pathlib.Path(tempfile.mkdtemp(prefix="t402-router-default-"))
        try:
            router = ToolRouter(root)
            self.assertIsNone(router.evidence_journal)
            self.assertEqual(router.dispatch("list_dir", {"path": "."}).exit_code, 0)
            self.assertFalse((root / "journal.bin").exists())
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_fresh_journal_has_hsj3_header_and_reloads(self):
        root = pathlib.Path(tempfile.mkdtemp(prefix="t402-header-"))
        try:
            j = root / "j.bin"
            hv.append_pre_evidence(j, op_id="op-1", run_id="r", args_digest="4"*64, base_hash="5"*64, pre_workspace_digest="5"*64)
            self.assertEqual(j.read_bytes()[:8], hv.HSJ3_MAGIC + (3).to_bytes(4, "little"))
            self.assertEqual(len(hv.parse_hsj3(j.read_bytes()).records), 1)
        finally:
            shutil.rmtree(root, ignore_errors=True)

if __name__ == "__main__":
    unittest.main(verbosity=2)
