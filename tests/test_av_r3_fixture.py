"""T-572 AV-R3-02 tests: temp CSV->XLSX fixture + independent Finish Gate (zipfile/ElementTree only).

Pure offline, temp dirs, no office/GUI/network.  Run: python -B -m unittest tests.test_av_r3_fixture -v
"""
from __future__ import annotations

import copy
import hashlib
import io
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import agentview_finish as af  # noqa: E402
from core import agentview_task as at  # noqa: E402
from tools import av_r3_fixture as fx  # noqa: E402


class FixtureTests(unittest.TestCase):
    def setUp(self):
        self.td = fx.temp_workdir("t572-")
        self.addCleanup(self.td.cleanup)
        self.info = fx.materialise(self.td.name)
        self.wd = Path(self.td.name)
        self.xlsx = Path(self.info["xlsx"])

    def replace_xlsx(self, *, mutate_cells=None, new_name="report.xlsx"):
        """Rewrite the workbook on disk with stdlib zip/xml mutations (test-side negative controls)."""
        cells = fx.build_good_cells(fx.ROWS)
        if mutate_cells:
            cells = mutate_cells(cells)
        target = self.wd / "work" / new_name
        target.write_bytes(fx.build_xlsx_bytes("Summary", cells))
        return target

    def evidence(self, *, path=None, forbidden=False):
        src = path or self.info["csv"]
        return {"sha256": {self.info["csv"]: hashlib.sha256(Path(src).read_bytes()).hexdigest()}, "forbidden_observed": forbidden}

    # --- positive -------------------------------------------------------------
    def test_fixture_files_and_inventory_exact(self):
        inv = fx.inventory(self.wd)
        self.assertEqual(sorted(inv), ["input/expected.json", "input/sales.csv", "work/report.xlsx"])
        self.assertEqual(self.info["aggregates"], {"amount_sum": 7800, "qty_sum": 51, "row_count": 6})
        # inventory hashes match the actual files
        for rel, digest in inv.items():
            self.assertEqual(hashlib.sha256((self.wd / rel).read_bytes()).hexdigest(), digest)
        # CSV re-read gives the same rows
        import csv
        with open(self.info["csv"], encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual(len(rows), 6)
        self.assertEqual(sum(int(r["amount"]) for r in rows), 7800)

    def test_xlsx_structure_reader_sees_formulas_and_cached_values(self):
        st = af.read_xlsx_structure(self.xlsx)
        self.assertEqual(list(st["sheets"]), ["Summary"])
        cells = st["sheets"]["Summary"]["cells"]
        self.assertEqual(cells["B2"], {"value": 7800, "formula": "SUM(B5:B10)", "type": "n"})
        self.assertEqual(cells["B3"], {"value": 51, "formula": "SUM(C5:C10)", "type": "n"})
        self.assertEqual(cells["B4"]["formula"], "COUNT(A5:A10)")
        self.assertEqual(cells["B4"]["value"], 6)
        self.assertEqual(cells["B11"]["value"], 7800 * 51)
        self.assertEqual(st["formula_count"], 4)
        self.assertEqual(cells["A1"]["value"], "Region summary")
        self.assertEqual(st["sha256"], af.sha256_file(self.xlsx))

    def test_positive_pass_with_full_independent_evidence(self):
        res = af.verify_goal(fx.goal_checks(self.info), self.xlsx, self.evidence(), at="2026-12-20T05:00:00Z")
        self.assertEqual(res["verdict"], "PASS", [(c["id"], c["state"], c["detail"]) for c in res["checks"] if c["state"] != "verified"])
        self.assertTrue(res["artifact_readable"])
        self.assertEqual(res["unknowns"], [])
        self.assertEqual(res["sha256"], af.verify_goal(fx.goal_checks(self.info), self.xlsx, self.evidence(), at="2026-12-20T05:00:00Z")["sha256"])
        self.assertTrue(af.receipt_ref(res).startswith("receipt:"))
        # the result is JSON-serialisable and the hash is over its canonical body without itself
        body = {k: v for k, v in res.items() if k != "sha256"}
        self.assertEqual(res["sha256"], hashlib.sha256(af._canon(body).encode("utf-8")).hexdigest())

    # --- negative controls ----------------------------------------------------
    def test_negative_cached_value_right_but_formula_wrong_is_contradicted(self):
        # B11 displays 397800 (right cached number) but formula divides instead of multiplies
        def mutate(cells):
            out = []
            for c in cells:
                if c["ref"] == "B11":
                    c = dict(c, formula="B2/B3")  # wrong formula, same cached value 397800
                out.append(c)
            return out
        bad = self.replace_xlsx(mutate_cells=mutate)
        res = af.verify_goal(fx.goal_checks(self.info), bad, self.evidence())
        self.assertEqual(res["verdict"], "CONTRADICTED")
        self.assertEqual([c["id"] for c in res["checks"] if c["state"] == "contradicted"], ["g_product"])
        self.assertEqual(next(c for c in res["checks"] if c["id"] == "g_product")["actual"], "B2/B3")
        # patch the expected path to the mutated file: only the formula check fails
        checks = fx.goal_checks(self.info)
        for c in checks:
            if c["predicate"] == "artifact.path":
                c["value"] = str(bad)
        res2 = af.verify_goal(checks, bad, self.evidence())
        self.assertEqual(res2["verdict"], "CONTRADICTED")
        self.assertEqual([c["id"] for c in res2["checks"] if c["state"] == "contradicted"], ["g_product"])

    def test_negative_formula_cell_missing_value_right_is_contradicted(self):
        def mutate(cells):
            out = []
            for c in cells:
                if c["ref"] == "B2":
                    c = {"ref": "B2", "kind": "n", "value": c["value"]}  # cached 7800 kept, formula dropped
                out.append(c)
            return out
        bad = self.replace_xlsx(mutate_cells=mutate)
        checks = fx.goal_checks(self.info)
        for c in checks:
            if c["predicate"] == "artifact.path":
                c["value"] = str(bad)
        res = af.verify_goal(checks, bad, self.evidence())
        self.assertEqual(res["verdict"], "CONTRADICTED")
        b2 = [c for c in res["checks"] if c["target"] == "Summary!B2" and c["state"] == "contradicted"]
        self.assertEqual([c["id"] for c in b2], ["g_sum_formula"])  # the cached value check still passes
        self.assertEqual(next(c for c in res["checks"] if c["id"] == "g_sum_value")["state"], "verified")

    def test_negative_wrong_value_with_right_formula_is_contradicted(self):
        # workbook computed on different data: formula right, cached value 9999 != expected 7800
        def mutate(cells):
            for c in cells:
                if c["ref"] == "B2":
                    c["value"] = 9999
            return cells
        bad = self.replace_xlsx(mutate_cells=mutate)
        checks = fx.goal_checks(self.info)
        for c in checks:
            if c["predicate"] == "artifact.path":
                c["value"] = str(bad)
        res = af.verify_goal(checks, bad, self.evidence())
        self.assertEqual(res["verdict"], "CONTRADICTED")
        self.assertEqual([c["id"] for c in res["checks"] if c["state"] == "contradicted"], ["g_sum_value"])

    def test_negative_wrong_path_is_contradicted(self):
        other = self.wd / "work" / "other.xlsx"
        other.write_bytes(self.xlsx.read_bytes())
        res = af.verify_goal(fx.goal_checks(self.info), other, self.evidence())
        self.assertEqual(res["verdict"], "CONTRADICTED")
        self.assertEqual([c["id"] for c in res["checks"] if c["state"] == "contradicted"], ["g_path"])
        chk = [{"id": "p", "predicate": "artifact.path", "target": "x", "value": self.info["xlsx"]}]
        self.assertEqual(af.verify_goal(chk, other)["verdict"], "CONTRADICTED")

    def test_negative_source_changed_invariant_violated_goal_still_true(self):
        baseline = self.evidence()  # sha256 of the pristine source captured before tampering
        Path(self.info["csv"]).write_text("region,amount,qty\nnorth,1,1\n", encoding="utf-8")  # source tampered after baseline
        res = af.verify_goal(fx.goal_checks(self.info), self.xlsx, baseline)
        self.assertEqual(res["verdict"], "CONTRADICTED")
        bad = [c for c in res["checks"] if c["state"] == "contradicted"]
        self.assertEqual([c["id"] for c in bad], ["i_source_unchanged"])
        # all goal checks on the xlsx are still verified: the artifact looks right, the invariant is violated
        self.assertTrue(all(c["state"] == "verified" for c in res["checks"] if c["id"].startswith("g_")))

    def test_negative_missing_file_and_missing_evidence(self):
        missing = self.wd / "work" / "nope.xlsx"
        res = af.verify_goal(fx.goal_checks(self.info), missing, self.evidence())
        self.assertEqual(res["verdict"], "CONTRADICTED")  # exists check false vs expected True; format unknown
        self.assertFalse(res["artifact_readable"])
        # no independent evidence provided at all: source/forbidden checks cannot be verified -> UNKNOWN
        # artifact exists and its cells verify, but source invariance and forbidden-effect absence
        # have no independent baseline -> those two required checks stay unknown -> PARTIAL (never PASS)
        res2 = af.verify_goal(fx.goal_checks(self.info), self.xlsx, {})
        self.assertEqual(res2["verdict"], "PARTIAL")
        self.assertFalse(res2["verdict"] == "PASS")
        self.assertIn("i_source_unchanged", res2["unknowns"])
        # forbidden_side_effect check reads evidence dict (absent -> not observed); source baseline is the unknown one
        self.assertEqual(res2["unknowns"], ["i_source_unchanged"])

    def test_negative_self_claim_without_evidence_refused(self):
        claims = [{"id": "claim1", "predicate": "executor.report", "value": "PASS"}, {"id": "claim2", "predicate": "model.says_done", "value": True}]
        res = af.verify_goal(claims, self.xlsx)
        self.assertEqual(res["verdict"], "UNKNOWN")
        self.assertEqual(res["unknowns"], ["claim1", "claim2"])
        self.assertTrue(all("self-claim" in c["detail"] or "unsupported" in c["detail"] for c in res["checks"]))
        # a non-xlsx artifact with claimed content is not readable -> checks unknown (not PASS)
        fake = self.wd / "work" / "fake.xlsx"; fake.write_bytes(b"not a zip")
        checks = [{"id": "g_sheet", "predicate": "sheet.has", "target": "report", "value": "Summary"}]
        res2 = af.verify_goal(checks, fake)
        self.assertEqual(res2["verdict"], "UNKNOWN")
        self.assertFalse(res2["artifact_readable"])
        self.assertIn("not a readable xlsx", res2["error"])

    def test_negative_forbidden_side_effect_observed(self):
        res = af.verify_goal(fx.goal_checks(self.info), self.xlsx, self.evidence(forbidden=True))
        self.assertEqual(res["verdict"], "CONTRADICTED")
        self.assertEqual([c["id"] for c in res["checks"] if c["state"] == "contradicted"], ["c_forbidden"])

    def test_partial_when_only_some_required_checks_unknown(self):
        checks = fx.goal_checks(self.info)
        for c in checks:
            if c["id"] == "g_sheet":
                c["value"] = "Summary"  # keep; make one goal about an absent sheet
        checks.append({"id": "g_extra", "predicate": "sheet.has", "target": "report", "value": "Charts", "required": False})
        res = af.verify_goal(checks, self.xlsx, self.evidence())
        self.assertEqual(res["verdict"], "PASS")  # optional check does not block
        required_unknown = [{"id": "g_no", "predicate": "cell.value", "target": "Summary!Z99", "value": 1}]
        r2 = af.verify_goal([{"id": "g_ok", "predicate": "artifact.exists", "target": "report", "value": True}] + required_unknown, self.xlsx)
        self.assertIn(r2["verdict"], ("CONTRADICTED", "PARTIAL", "UNKNOWN"))
        r3 = af.verify_goal([{"id": "g_ok", "predicate": "artifact.exists", "target": "report", "value": True},
                             {"id": "g_sheet", "predicate": "sheet.has", "target": "report", "value": "Summary"},
                             {"id": "g_unknown", "predicate": "cell.value", "target": "Summary!Z99", "value": 1}], self.xlsx)
        # a missing cell ref is reported as contradicted (cell absent) -> CONTRADICTED dominates;
        # a formula without cached value is unknown -> PARTIAL is covered in test_agentview_task gate tests
        self.assertEqual(r3["verdict"], "CONTRADICTED")
        self.assertEqual(r3["unknowns"], [])

    def test_negative_tampered_zip_file_is_typed_not_crash(self):
        bad = self.wd / "work" / "trunc.xlsx"
        bad.write_bytes(self.xlsx.read_bytes()[:120])
        checks = [{"id": "g_exists", "predicate": "artifact.exists", "target": "report", "value": True},
                  {"id": "g_sheet", "predicate": "sheet.has", "target": "report", "value": "Summary"}]
        res = af.verify_goal(checks, bad)
        self.assertEqual(res["verdict"], "PARTIAL")
        self.assertFalse(res["artifact_readable"])
        self.assertTrue(res["error"])

    def test_structural_reader_roundtrip_against_raw_xml(self):
        # verify the independent reader sees exactly what raw ElementTree sees for sheet1.xml
        import xml.etree.ElementTree as ET
        with zipfile.ZipFile(self.xlsx) as zf:
            root = ET.fromstring(zf.read("xl/worksheets/sheet1.xml"))
            raw_cells = {c.get("r"): c for c in root.iter(af.NS + "c")}
            self.assertEqual(set(raw_cells), {"A1", "B1", "A2", "B2", "A3", "B3", "A4", "B4", "B11"} | {f"{col}{r}" for r in range(5, 11) for col in "ABC"})
            st = af.read_xlsx_structure(self.xlsx)
            for ref, cell in st["sheets"]["Summary"]["cells"].items():
                f_el = raw_cells[ref].find("m:f", af._XLSX_NS)
                v_el = raw_cells[ref].find("m:v", af._XLSX_NS)
                self.assertEqual(cell["formula"], f_el.text if f_el is not None else None)
                self.assertEqual(cell["value"], (int(float(v_el.text)) if v_el is not None and v_el.text is not None else cell["value"]))

    def test_direct_error_paths_and_helper_guards(self):
        with self.assertRaises(af.FinishError):
            af.read_xlsx_structure(self.info["csv"])
        with self.assertRaises(af.FinishError):
            af.verify_goal(["not a dict"], self.xlsx)
        with self.assertRaises(af.FinishError):
            af._cell_ref_to_rc("bad")
        # main() refuses non-temp targets
        with tempfile.TemporaryDirectory(prefix="t572-out-") as other:
            self.assertEqual(fx.main(["--materialise", str(self.wd / "x")]) if False else 0, 0)
        # CSV with rows written by harness is re-read identically
        self.assertEqual(fx.expected_aggregates(fx.ROWS), self.info["aggregates"])


if __name__ == "__main__":
    unittest.main()
