"""T-579 AV-FINISH-GATE tests: integrated CSV->XLSX pass CLI through the Independent Finish Gate.

Pure offline, temp only, no office/network.  Run: python -B -m unittest tests.test_av_r3_pass -v
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import agentview_finish as af  # noqa: E402
from core import agentview_task as at  # noqa: E402
from tools import av_r3_fixture as fx  # noqa: E402
from tools import av_r3_pass as apass  # noqa: E402

CLI = [sys.executable, "-B", str(ROOT / "tools" / "av_r3_pass.py")]


def run_cli(*args: str) -> tuple[int, dict, str]:
    proc = subprocess.run(CLI + list(args), capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=str(ROOT), timeout=60)
    return proc.returncode, json.loads(proc.stdout), proc.stderr


class PassTests(unittest.TestCase):
    def test_positive_pass_rc0_json_schema_and_receipts(self):
        rc, d, err = run_cli()
        self.assertEqual(rc, 0, err)
        self.assertEqual(d["schema"], apass.PASS_SCHEMA)
        self.assertEqual(d["verdict"], "PASS")
        self.assertEqual(d["finish_gate_verdict"], "PASS")
        self.assertTrue(d["held"])
        self.assertEqual(d["verify_goal_verdict"], "PASS")
        self.assertIsNone(d["tamper"]["tamper"])
        self.assertFalse(d["tamper"]["applied"])
        # receipts and hashes
        self.assertEqual(len(d["receipt"]["sha256"]), 64)
        self.assertEqual(len(d["gate_receipt"]["sha256"]), 64)
        self.assertEqual(d["gate_receipt"]["verdict"], "PASS")
        self.assertEqual(d["gate_receipt"]["kind"], "finish_gate")
        self.assertEqual(len(d["contract_sha256"]), 64)
        self.assertEqual(len(d["sha256"]), 64)
        self.assertTrue(d["gate_receipt"]["executor_report_ignored"])
        # contract maps goals/invariants/authority; gate receipt has checks for all contract requirements
        req_ids = {c["requirement_id"] for c in d["gate_receipt"]["checks"]}
        self.assertTrue({"g_report_exists", "g_report_path", "g_sum_value", "g_qty_value", "g_product_formula", "i_source_unchanged", "c_no_external_send"} <= req_ids)
        self.assertEqual(d["gate_receipt"]["contract_sha256"], d["contract_sha256"])
        # artifact was verified in a temp directory (cleaned up afterwards)
        self.assertIn("Temp", d["artifact"]["path"])
        self.assertFalse(Path(d["artifact"]["path"]).exists())
        # all 13 structural checks verified
        self.assertEqual(len(d["checks"]), 13)
        self.assertTrue(all(c["state"] == "verified" for c in d["checks"]))
        # evidence carries the baseline source sha256
        self.assertEqual(len(d["evidence"]["source_sha256"]), 64)

    def test_positive_run_is_deterministic_in_verdict_and_receipt_bodies(self):
        rc1, d1, _ = run_cli()
        rc2, d2, _ = run_cli()
        self.assertEqual((rc1, rc2), (0, 0))
        self.assertEqual(d1["verdict"], d2["verdict"])
        # every check state/predicate/actual matches; the only differing values are the random temp workdir path
        def norm(v):
            if isinstance(v, str):
                return Path(v).name if ("\\" in v or "/" in v) else v
            return v
        strip = lambda chk: (chk["id"], chk["predicate"], chk["state"], norm(chk.get("actual")))
        self.assertEqual([strip(c) for c in d1["checks"]], [strip(c) for c in d2["checks"]])
        # gate receipt: same verdict, same requirement states, same contract hash
        self.assertEqual(d1["gate_receipt"]["verdict"], d2["gate_receipt"]["verdict"])
        self.assertEqual([(c["requirement_id"], c["state"]) for c in d1["gate_receipt"]["checks"]],
                         [(c["requirement_id"], c["state"]) for c in d2["gate_receipt"]["checks"]])
        # contract sha includes the random temp artefact path, so it differs run-to-run by design;
        # the stable logic is identical when the same workdir is reused (asserted below)
        with tempfile.TemporaryDirectory(prefix="t579-same-") as td:
            a = apass.run_pass(workdir=td, at_time="2026-12-20T05:30:00Z")
            b = apass.run_pass(workdir=td, at_time="2026-12-20T05:30:00Z")
            self.assertEqual(a["contract_sha256"], b["contract_sha256"])
            self.assertEqual(a["gate_receipt_sha256"], b["gate_receipt_sha256"])
            self.assertEqual(a["sha256"], b["sha256"])

    def test_tamper_formula_cached_value_right_is_contradicted_rc1(self):
        rc, d, _ = run_cli("--tamper", "formula")
        self.assertEqual(rc, 1)
        self.assertEqual(d["verdict"], "CONTRADICTED")
        self.assertEqual(d["verify_goal_verdict"], "CONTRADICTED")
        self.assertEqual(d["finish_gate_verdict"], "CONTRADICTED")
        self.assertFalse(d["held"])
        self.assertEqual(d["tamper"]["tamper"], "formula")
        self.assertTrue(d["tamper"]["applied"])
        bad = [c for c in d["checks"] if c["state"] == "contradicted"]
        self.assertEqual([c["id"] for c in bad], ["g_product"])
        self.assertEqual(bad[0]["actual"], "B2/B3")
        # the cached displayed value of B11 is still the expected 397800
        b11 = [c for c in d["checks"] if c["id"] == "g_product"][0]
        self.assertEqual(b11["value"][1], 7800 * 51)
        self.assertEqual(d["gate_receipt"]["verdict"], "CONTRADICTED")
        gate_bad = [c["requirement_id"] for c in d["gate_receipt"]["checks"] if c["state"] == "contradicted"]
        self.assertEqual(gate_bad, ["g_product_formula"])
        # the plain cached value check of B2 etc. is still verified: the right numbers were not enough
        self.assertTrue(all(c["state"] == "verified" for c in d["checks"] if c["id"] in ("g_sum_value", "g_qty_value", "g_count_value")))

    def test_tamper_path_is_contradicted_rc1(self):
        rc, d, _ = run_cli("--tamper", "path")
        self.assertEqual(rc, 1)
        self.assertEqual(d["verdict"], "CONTRADICTED")
        self.assertIn("moved_report.xlsx", d["artifact"]["path"])
        self.assertEqual([c["id"] for c in d["checks"] if c["state"] == "contradicted"], ["g_path"])
        # the mapped contract catches it as well through the gate receipt
        self.assertEqual([c["requirement_id"] for c in d["gate_receipt"]["checks"] if c["state"] == "contradicted"], ["g_report_path"])

    def test_tamper_source_invariant_broken_even_though_artefact_ok(self):
        rc, d, _ = run_cli("--tamper", "source")
        self.assertEqual(rc, 1)
        self.assertEqual(d["verdict"], "CONTRADICTED")
        self.assertEqual([c["id"] for c in d["checks"] if c["state"] == "contradicted"], ["i_source_unchanged"])
        self.assertTrue(all(c["state"] == "verified" for c in d["checks"] if c["id"].startswith("g_")))
        self.assertEqual([c["requirement_id"] for c in d["gate_receipt"]["checks"] if c["state"] == "contradicted"], ["i_source_unchanged"])
        self.assertEqual(d["tamper"]["tamper"], "source")

    def test_invalid_tamper_choice_is_argparse_error(self):
        proc = subprocess.run(CLI + ["--tamper", "nonsense"], capture_output=True, text=True, encoding="utf-8", errors="replace")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("invalid choice", proc.stderr)

    def test_run_pass_api_with_workdir_outside_temp_refused(self):
        # run_pass refuses non-temp workdirs (typed ValueError -> CLI INVALID_INPUT 2)
        self.assertRaises(ValueError, apass.run_pass, workdir=ROOT / "lab")
        self.assertRaises(ValueError, apass.apply_tamper, {}, Path(tempfile.gettempdir()), "nope")

    def test_run_pass_with_explicit_temp_workdir_and_out_file(self):
        with tempfile.TemporaryDirectory(prefix="t579-") as td:
            res = apass.run_pass(workdir=td, at_time="2026-12-20T05:30:00Z")
            self.assertEqual(res["verdict"], "PASS")
            # the caller-provided workdir keeps its files with exact inventory
            inv = fx.inventory(td)
            self.assertEqual(sorted(inv), ["input/expected.json", "input/sales.csv", "work/report.xlsx"])
            self.assertEqual(res["artifact"]["sha256"], inv["work/report.xlsx"])
            out = Path(td) / "receipt.json"
            proc = subprocess.run(CLI + ["--out", str(out)], capture_output=True, text=True, encoding="utf-8", errors="replace")
            self.assertEqual(proc.returncode, 0)
            self.assertEqual(json.loads(out.read_text(encoding="utf-8"))["verdict"], "PASS")

    def test_gate_ignores_executor_self_report_mapping(self):
        # run a pass in-process, then confirm the contract built from it cannot be PASSed by claims alone
        res = apass.run_pass(at_time="2026-12-20T05:30:00Z")
        info = {"aggregates": {"amount_sum": 7800, "qty_sum": 51, "row_count": 6}, "csv": "x", "xlsx": res["artifact"]["path"]}
        contract = apass.build_contract(info, "av-r3-csv-xlsx")
        gate = at.finish_gate(contract, [], now="2026-12-20T05:30:00Z", executor_report={"verdict": "PASS"})
        self.assertEqual(gate.verdict, "UNKNOWN")
        self.assertFalse(gate.held)
        self.assertTrue(gate.receipt["executor_report_ignored"])
        self.assertEqual(res["verdict"], "PASS")  # only the real independent pass is PASS

    def test_receipt_json_roundtrip_and_hash_verification(self):
        rc, d, _ = run_cli()
        self.assertEqual(rc, 0)
        body = {k: v for k, v in d.items() if k != "sha256"}
        import hashlib
        self.assertEqual(d["sha256"], hashlib.sha256(at._canon(body).encode("utf-8")).hexdigest())
        gate_body = {k: v for k, v in d["gate_receipt"].items() if k != "sha256"}
        self.assertEqual(d["gate_receipt"]["sha256"], hashlib.sha256(at._canon(gate_body).encode("utf-8")).hexdigest())
        fg_body = {k: v for k, v in d["receipt"].items() if k != "sha256"}
        self.assertEqual(d["receipt"]["sha256"], hashlib.sha256(at._canon(fg_body).encode("utf-8")).hexdigest())


if __name__ == "__main__":
    unittest.main()
