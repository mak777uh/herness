"""T-586 tests for tools/av_gate_fast.py against the v2 core (av.schema.v2 / REQUIRED_TOP/ENTITY/CAP).

Pure offline, temp dirs only.  Run: python -B -m unittest tests.test_av_gate_fast_v2 -v
"""
from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import agent_view as av  # noqa: E402
from tools import av_gate_fast as gate  # noqa: E402
from tools.av_preflight import SCHEMA, PIN  # noqa: E402

CLI = [sys.executable, "-B", str(ROOT / "tools" / "av_gate_fast.py")]


def schema_doc() -> dict:
    return json.loads(SCHEMA.read_text(encoding="utf-8"))


def check(rep: dict, cid: str) -> dict:
    return next(c for c in rep["checks"] if c["id"] == cid)


class SchemaDriftTests(unittest.TestCase):
    def test_shipped_schema_matches_v2_core(self):
        drift = gate.schema_drift(schema_doc(), av)
        self.assertEqual(drift, [])
        self.assertEqual(sorted(av.REQUIRED_TOP), ["capabilities", "clock", "codec", "coverage", "deltas", "entities",
                                                  "frame", "generation", "limits", "provenance", "schema", "seq",
                                                  "unknowns", "view_id", "window"])
        self.assertEqual(len(av.REQUIRED_ENTITY), 19)
        self.assertEqual(len(av.REQUIRED_CAP), 14)

    def test_drift_top_entity_cap_each_detected(self):
        for section, field, want in (("top", "window", "top"), ("entity", "parent", "entity"), ("cap", "status", "cap")):
            doc = schema_doc()
            if section == "top":
                doc["required"].remove(field)
            elif section == "entity":
                doc["definitions"]["entity_full"]["required"].remove(field)
            else:
                doc["definitions"]["capability_full"]["required"].remove(field)
            self.assertEqual(gate.schema_drift(doc, av), [want], section)
        # added (unknown) field is drift as well
        doc = schema_doc(); doc["required"].append("ghost_field"); doc["definitions"]["entity_full"]["required"].append("ghost_entity")
        self.assertEqual(gate.schema_drift(doc, av), ["entity", "top"])

    def test_malformed_schema_is_structure_drift_not_crash(self):
        self.assertEqual(gate.schema_drift({}, av), ["structure"])
        self.assertEqual(gate.schema_drift({"required": []}, av), ["structure"])
        self.assertEqual(gate.schema_drift("not dict", av), ["structure"])
        bad = schema_doc(); bad["definitions"] = []
        self.assertIn("structure", gate.schema_drift(bad, av))

    def test_schema_id_mismatch_detected(self):
        doc = schema_doc(); doc["$id"] = "something.else.v9"
        self.assertEqual(gate.schema_drift(doc, av), ["schema_id"])

    def test_pin_file_matches_schema_sha(self):
        p = gate.schema_pin(SCHEMA)
        self.assertTrue(p["ok"], p)
        self.assertEqual(p["expected"], PIN.read_text(encoding="utf-8").strip().lower())
        self.assertEqual(len(p["actual"]), 64)

    def test_pin_mismatch_detected_on_temp_copy(self):
        with tempfile.TemporaryDirectory(prefix="t586-") as td:
            tmp = Path(td) / "av.schema.v2.json"
            tmp.write_text(SCHEMA.read_text(encoding="utf-8").replace('"title": "', '"title": "tampered '), encoding="utf-8")
            pin = Path(td) / "av.schema.v2.sha256"
            pin.write_text(PIN.read_text(encoding="utf-8"), encoding="utf-8")
            res = gate.schema_pin(tmp, pin)
            self.assertFalse(res["ok"])
            self.assertEqual(res["expected"], PIN.read_text(encoding="utf-8").strip().lower())
        # missing pin file -> not ok
        with tempfile.TemporaryDirectory(prefix="t586-") as td:
            tmp = Path(td) / "av.schema.v2.json"; tmp.write_text(SCHEMA.read_text(encoding="utf-8"), encoding="utf-8")
            self.assertFalse(gate.schema_pin(tmp)["ok"])


class GateCliTests(unittest.TestCase):
    def test_default_gate_runs_partial_rc0_with_v2_core_and_pin(self):
        proc = subprocess.run(CLI, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
        self.assertEqual(proc.returncode, 0, proc.stderr[-400:])
        rep = json.loads(proc.stdout)
        self.assertEqual(rep["tool"], "av_gate_fast")
        self.assertEqual(rep["status"], "PARTIAL")  # WINDOWS_COLLECTOR SKIP
        ids = [c["id"] for c in rep["checks"]]
        for need in ("AST_READONLY_NO_NETWORK", "SCHEMA_DRIFT", "SCHEMA_PIN_SHA256", "DETERMINISM_100", "DELTA_COMPLETENESS_EXAM",
                     "CODEC_MONOTONIC", "RECALL_EXAM_SENSITIVITY", "PASSWORD_CANARY", "WINDOWS_COLLECTOR"):
            self.assertIn(need, ids)
        self.assertTrue(all(c["status"] == "PASS" for c in rep["checks"] if c["id"] != "WINDOWS_COLLECTOR"))
        self.assertEqual(check(rep, "SCHEMA_DRIFT")["detail"], [])
        self.assertEqual(check(rep, "DETERMINISM_100")["detail"]["distinct_view_ids"], 1)
        recall = check(rep, "RECALL_EXAM_SENSITIVITY")["detail"]
        self.assertEqual(recall["clean"], 1.0)
        self.assertLess(recall["planted"], 0.95)
        self.assertEqual(recall["scope"], "PIPELINE_RECALL only")
        self.assertFalse(check(rep, "PASSWORD_CANARY")["detail"]["leak"])
        art_keys = list(rep["artifacts"])
        self.assertEqual(len(art_keys), 1)
        self.assertTrue(art_keys[0].replace("\\", "/").endswith("docs/nexus/av.schema.v2.json"), art_keys)
        self.assertEqual(len(rep["artifacts"][art_keys[0]]), 64)

    def test_tampered_schema_copy_detects_drift_fails_rc1(self):
        with tempfile.TemporaryDirectory(prefix="t586-drift-") as td:
            doc = schema_doc()
            doc["definitions"]["capability_full"]["required"].remove("status")
            tampered = Path(td) / "av.schema.v2.json"
            tampered.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
            proc = subprocess.run(CLI + ["--schema", str(tampered)], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
            self.assertEqual(proc.returncode, 1, proc.stderr[-300:])
            rep = json.loads(proc.stdout)
            self.assertEqual(rep["status"], "FAIL")
            drift = check(rep, "SCHEMA_DRIFT")
            self.assertEqual(drift["status"], "FAIL")
            self.assertIn("cap", drift["detail"]["drift"])
            self.assertEqual(drift["detail"]["drift"], sorted(drift["detail"]["drift"]))
            # a tampered copy with no matching pin also fails the pin check
            if "SCHEMA_PIN_SHA256" in [c["id"] for c in rep["checks"]]:
                self.assertEqual(check(rep, "SCHEMA_PIN_SHA256")["status"], "FAIL")
            # other checks still computed (not short-circuited by drift fail)
            self.assertEqual(check(rep, "DETERMINISM_100")["status"], "PASS")

    def test_tampered_top_level_required_fails(self):
        with tempfile.TemporaryDirectory(prefix="t586-top-") as td:
            doc = schema_doc(); doc["required"].append("extra_top")
            tampered = Path(td) / "av.schema.v2.json"; tampered.write_text(json.dumps(doc), encoding="utf-8")
            rep = gate.build_checks(tampered)[0]
            drift = next(c for c in rep if c["id"] == "SCHEMA_DRIFT")
            self.assertEqual(drift["status"], "FAIL")
            self.assertIn("top", drift["detail"]["drift"])

    def test_ast_only_mode(self):
        proc = subprocess.run(CLI + ["--ast-only"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
        self.assertEqual(proc.returncode, 0, proc.stderr[-300:])
        rep = json.loads(proc.stdout)
        self.assertEqual([c["id"] for c in rep["checks"]], ["AST_READONLY_NO_NETWORK"])
        self.assertEqual(rep["status"], "PASS")

    def test_ast_audit_flags_forbidden_calls_and_network_import(self):
        with tempfile.TemporaryDirectory(prefix="t586-ast-") as td:
            bad = Path(td) / "bad.py"
            bad.write_text("import socket\nimport urllib.request\nwin.Invoke()\nwin.SetValue(1)\nctypes.windll.user32.SendInput(1)\n", encoding="utf-8")
            viol = gate.ast_audit([bad])
            names = sorted(v["name"] for v in viol)
            self.assertTrue(any(n.startswith("urllib") for n in names), names)
            self.assertIn("socket", names)
            self.assertIn("Invoke", names)
            self.assertIn("SendInput", names)
            good = Path(td) / "good.py"
            good.write_text("import json\nx = {'Invoke': 1}\ny = obj.Invoke  # attribute only triggers\n", encoding="utf-8")
            self.assertEqual([v["name"] for v in gate.ast_audit([good])], ["Invoke"])
            clean = Path(td) / "clean.py"
            clean.write_text("import json\nprint('Invoke')\n", encoding="utf-8")
            self.assertEqual(gate.ast_audit([clean]), [])

    def test_codec_monotonic_helper(self):
        self.assertTrue(gate._mono({"L0_full": 100, "L1_interactive": 80, "L2_task": 50, "L3_delta": 10, "L4_handle": 20}))
        self.assertFalse(gate._mono({"L0_full": 100, "L1_interactive": 100, "L2_task": 50, "L4_handle": 20}))
        self.assertFalse(gate._mono({"L0_full": 10, "L1_interactive": 8, "L4_handle": 20}))
        self.assertFalse(gate._mono({"L0_full": 100, "L4_handle": 20}))

    def test_verify_results_optional_t557_integration(self):
        good = {"verdict": "PASS", "reason": "ok", "limitations": "none", "evidence": [{"kind": "test", "ref": "x.log", "rc": 0, "sha256": "a" * 64}],
                "agent_impact": "no", "agent_note": "Чистый helper; на поведение агента не влияет."}
        bad = {"verdict": "DONE", "reason": "", "limitations": "", "evidence": []}
        with tempfile.TemporaryDirectory(prefix="t586-res-") as td:
            g = Path(td) / "good.json"; g.write_text(json.dumps(good, ensure_ascii=False), encoding="utf-8")
            b = Path(td) / "bad.json"; b.write_text(json.dumps(bad), encoding="utf-8")
            checks = gate.verify_results(paths=[str(g)])
            self.assertEqual(len(checks), 1)
            self.assertEqual(checks[0]["status"], "PASS")
            checks = gate.verify_results(paths=[str(b)])
            self.assertEqual(checks[0]["status"], "FAIL")
            codes = [p["code"] for p in checks[0]["detail"]["problems"]]
            self.assertIn("VERDICT_INVALID", codes)
            self.assertIn("EVIDENCE_MISSING", codes)
            # CLI: --verify-results adds RESULT_JSON checks and FAIL when a bad result is passed
            proc = subprocess.run(CLI + ["--verify-results", str(g)], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
            self.assertEqual(proc.returncode, 0)
            rep = json.loads(proc.stdout)
            self.assertEqual(check(rep, "RESULT_JSON")["status"], "PASS")
            proc2 = subprocess.run(CLI + ["--verify-results", str(g), str(b)], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
            self.assertEqual(proc2.returncode, 1)
            rep2 = json.loads(proc2.stdout)
            self.assertEqual(rep2["status"], "FAIL")
            self.assertEqual([c["status"] for c in rep2["checks"] if c["id"] == "RESULT_JSON"], ["PASS", "FAIL"])
            # a nonexistent path is a typed FAIL check, not a crash
            proc3 = subprocess.run(CLI + ["--verify-results", str(Path(td) / "missing.json")], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
            self.assertEqual(proc3.returncode, 1)
            self.assertEqual(json.loads(proc3.stdout)["status"], "FAIL")

    def test_report_file_written_and_deterministic(self):
        with tempfile.TemporaryDirectory(prefix="t586-rep-") as td:
            out = Path(td) / "r.json"
            proc = subprocess.run(CLI + ["--report", str(out)], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
            self.assertEqual(proc.returncode, 0)
            self.assertTrue(out.exists())
            rep = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(rep["status"], "PARTIAL")
            # two in-process build_checks give identical check statuses/details (deterministic)
            c1, a1 = gate.build_checks()
            c2, a2 = gate.build_checks()
            self.assertEqual([(c["id"], c["status"]) for c in c1], [(c["id"], c["status"]) for c in c2])
            self.assertEqual(a1, a2)
            # determinism check: determinism of view ids measured over 100 ticks is truly 1 distinct id
            self.assertEqual(next(c for c in c1 if c["id"] == "DETERMINISM_100")["detail"]["distinct_view_ids"], 1)


if __name__ == "__main__":
    unittest.main()
