"""T-615 tests for tools/av_shell_uia_merge.py — pure stdlib optional UIA enrichment of pixel/OCR shell elements.

Offline only; artifact-based tests use the retained T-604 UIA findings when present.
Run: python -B -m unittest tests.test_av_shell_uia_merge -v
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

from tools import av_shell_uia_merge as m  # noqa: E402

ARTIFACT = ROOT / "lab" / "tasks" / "T-604-evidence" / "uia-native-findings.json"


def node(idx, role, name, bounds, aid="", patterns=None, role_raw=None, parent=0):
    return {"id": f"uia-{idx}", "index": idx, "parent_index": parent, "role": role, "role_raw": role_raw or role.capitalize(),
            "name": name, "automation_id": aid, "bounds": bounds, "patterns": patterns or [], "source_layer": "uia"}


def tree(nodes):
    return {"schema": "agentview.uia-tree.v1", "source_layer": "uia", "ok": True, "state": "READY", "nodes": nodes}


def px(eid, rect, text, source="ocr"):
    return {"eid": eid, "rect_px": rect, "text": text, "source": source}


class IouTests(unittest.TestCase):
    def test_iou_exact_disjoint_partial_and_degenerate(self):
        self.assertEqual(m.iou([0, 0, 10, 10], [0, 0, 10, 10]), 1.0)
        self.assertEqual(m.iou([0, 0, 10, 10], [20, 20, 10, 10]), 0.0)
        # half overlap: 50 / (100+100-50) = 1/3
        self.assertAlmostEqual(m.iou([0, 0, 10, 10], [5, 0, 10, 10]), round(50 / 150, 6))
        # containment: 50 / 100
        self.assertEqual(m.iou([0, 0, 10, 10], [0, 0, 5, 10]), 0.5)
        self.assertEqual(m.iou([0, 0, 0, 10], [0, 0, 10, 10]), 0.0)
        self.assertEqual(m.iou([0, 0, -5, 10], [0, 0, 10, 10]), 0.0)
        # threshold boundary: IoU exactly 0.5 is matched with default threshold 0.5
        res = m.merge([px("a", [0, 0, 10, 10], "x")], tree([node(1, "button", "X", [0, 0, 5, 10])]))
        self.assertEqual(res["stats"]["matched"], 1)


class MergeTests(unittest.TestCase):
    def test_exact_match_enriches_in_place_with_uia_fields(self):
        u = node(2, "button", "Save", [10, 20, 100, 30], aid="btnSave", patterns=[{"kind": "Invoke", "available": True}])
        res = m.merge([px("b1", [10, 20, 100, 30], "Save please")], tree([node(0, "window", "Win", [0, 0, 500, 400]), u]))
        self.assertTrue(res["uia_enabled"])
        self.assertEqual(res["source_layer"], "pixel+uia")
        self.assertEqual(len(res["elements"]), 1)
        e = res["elements"][0]
        self.assertEqual(e["eid"], "b1")
        self.assertEqual(e["source"], "ocr")
        self.assertEqual(e["uia"], {"name": "Save", "role": "button", "automation_id": "btnSave", "patterns": [{"kind": "Invoke", "available": True}],
                                    "role_raw": "Button", "control_type": "", "class_name": "", "bounds": [10.0, 20.0, 100.0, 30.0], "match_iou": 1.0, "uia_id": "uia-2"})
        self.assertEqual(e["uia_source_layer"], "uia")
        self.assertEqual(e["uia_match_iou"], 1.0)
        # UIA name preferred over noisy OCR text; original kept in ocr_text; conflict recorded
        self.assertEqual(e["text"], "Save")
        self.assertEqual(e["ocr_text"], "Save please")
        self.assertEqual(res["conflicts"], [{"eid": "b1", "ocr_text": "Save please", "uia_name": "Save", "uia_id": "uia-2", "iou": 1.0}])
        self.assertEqual((res["stats"]["matched"], res["stats"]["added"], res["stats"]["conflicts"]), (1, 0, 1))
        self.assertEqual(res["stats"]["skipped_windows"], 1)

    def test_same_text_no_conflict_still_enriched(self):
        u = node(2, "edit", "typed-value", [0, 0, 50, 20], aid="edit1", patterns=[{"kind": "Value", "available": True, "is_read_only": False}])
        res = m.merge([px("e1", [0, 0, 50, 20], "typed-value")], tree([u]))
        e = res["elements"][0]
        self.assertEqual(e["text"], "typed-value")
        self.assertEqual(e["uia"]["automation_id"], "edit1")
        self.assertEqual([p["kind"] for p in e["uia"]["patterns"]], ["Value"])
        self.assertEqual(res["stats"]["conflicts"], 0)
        self.assertNotIn("ocr_text", e)
        self.assertEqual(len(e["uia"]["patterns"]), 1)

    def test_threshold_controls_matching(self):
        u = node(1, "button", "Ok", [0, 0, 100, 30])
        p = px("p", [0, 0, 100, 30], "Ok")
        # shrunk pixel box gives IoU below 1; tune threshold
        partial = px("q", [0, 0, 40, 30], "Ok")  # IoU = 40/100 = 0.4
        self.assertAlmostEqual(m.iou(partial["rect_px"], u["bounds"]), 0.4)
        r_hi = m.merge([partial], tree([u]), threshold=0.5)
        self.assertEqual(r_hi["stats"]["matched"], 0)
        self.assertEqual(r_hi["stats"]["added"], 1)
        r_lo = m.merge([partial], tree([u]), threshold=0.3)
        self.assertEqual(r_lo["stats"]["matched"], 1)
        self.assertEqual(r_lo["stats"]["added"], 0)
        self.assertEqual(r_lo["elements"][0]["uia_match_iou"], 0.4)
        with self.assertRaises(ValueError):
            m.merge([p], tree([u]), threshold=1.5)
        with self.assertRaises(ValueError):
            m.merge([p], tree([u]), threshold=-0.1)

    def test_no_uia_passthrough(self):
        pixels = [px("a", [1, 2, 3, 4], "hello"), {"eid": "b", "rect": [5, 6, 7, 8], "name": "world", "source": "pixel"}]
        res = m.merge(pixels, None)
        self.assertFalse(res["uia_enabled"])
        self.assertEqual(res["source_layer"], "pixel")
        self.assertEqual(res["stats"], {"matched": 0, "added": 0, "conflicts": 0, "skipped_windows": 0, "skipped_unnamed": 0, "candidates": 0})
        self.assertEqual(res["conflicts"], [])
        self.assertEqual([e["eid"] for e in res["elements"]], ["a", "b"])
        self.assertEqual(res["elements"][0]["text"], "hello")
        self.assertEqual(res["elements"][1]["rect_px"], [5.0, 6.0, 7.0, 8.0])
        self.assertNotIn("uia", res["elements"][0])
        # input untouched
        self.assertEqual(pixels[0], {"eid": "a", "rect_px": [1, 2, 3, 4], "text": "hello", "source": "ocr"})
        # empty UIA tree behaves as passthrough as well
        res2 = m.merge(pixels, tree([]))
        self.assertFalse(res2["uia_enabled"])
        self.assertEqual(len(res2["elements"]), 2)

    def test_unmatched_node_added_as_uia_element_nothing_dropped(self):
        u_matched = node(1, "button", "Save", [0, 0, 100, 30], aid="b1", patterns=[{"kind": "Invoke", "available": True}])
        u_new = node(2, "edit", "typed-value", [0, 100, 100, 20], aid="e1", patterns=[{"kind": "Value", "available": True, "is_read_only": False}])
        u_far = node(3, "text", "Status label", [300, 300, 80, 20], aid="l1")
        pixels = [px("btn", [0, 0, 100, 30], "Save"), px("px-only", [500, 500, 10, 10], "watermark", "pixel")]
        res = m.merge(pixels, tree([u_matched, u_new, u_far]))
        self.assertEqual(len(res["elements"]), 4)  # 2 pixel + 2 added
        self.assertEqual(res["stats"]["matched"], 1)
        self.assertEqual(res["stats"]["added"], 2)
        added = [e for e in res["elements"] if e["source"] == "uia"]
        self.assertEqual([e["text"] for e in added], ["typed-value", "Status label"])
        self.assertEqual(added[0]["eid"], "uia-uia-2")
        self.assertEqual(added[0]["rect_px"], [0.0, 100.0, 100.0, 20.0])
        self.assertEqual(added[0]["uia"]["automation_id"], "e1")
        self.assertEqual(added[0]["uia"]["role"], "edit")
        self.assertEqual(added[0]["uia_source_layer"], "uia")
        self.assertEqual([p["kind"] for p in added[0]["uia"]["patterns"]], ["Value"])
        # pixel-only element untouched and kept
        keep = next(e for e in res["elements"] if e["eid"] == "px-only")
        self.assertEqual(keep["text"], "watermark")
        self.assertNotIn("uia", keep)

    def test_window_and_unnamed_nodes_skipped(self):
        nodes = [node(0, "window", "AV UIA native probe", [0, 0, 520, 260]), {"id": "uia-9", "index": 9, "role": "pane", "role_raw": "Pane", "name": "", "bounds": [0, 0, 10, 10]},
                 {"id": "uia-10", "index": 10, "role": "text", "role_raw": "Text", "name": "no bounds", "bounds": None}]
        pixels = [px("t", [60, 60, 520, 30], "AV UIA native probe")]
        res = m.merge(pixels, tree(nodes))
        self.assertEqual(res["stats"]["matched"], 0)
        self.assertEqual(res["stats"]["added"], 0)
        self.assertEqual(res["stats"]["skipped_windows"], 1)
        self.assertEqual(res["stats"]["skipped_unnamed"], 1)
        self.assertEqual(len(res["elements"]), 1)
        self.assertNotIn("uia", res["elements"][0])
        reasons = [s["reason"] for s in res["skipped"]]
        self.assertIn("window", reasons)
        self.assertIn("unnamed", reasons)
        self.assertIn("no_bounds", reasons)

    def test_one_to_one_highest_iou_wins_deterministic(self):
        n1 = node(1, "button", "Alpha", [0, 0, 100, 40])
        n2 = node(2, "button", "Beta", [0, 0, 100, 40])
        p1 = px("p1", [0, 0, 100, 40], "x")
        p2 = px("p2", [0, 0, 100, 40], "y")
        r1 = m.merge([p1, p2], tree([n1, n2]))
        r2 = m.merge(list(reversed([p1, p2])), tree(list(reversed([n1, n2]))))
        self.assertEqual(json.dumps(r1, sort_keys=True), json.dumps(r2, sort_keys=True))
        self.assertEqual(r1["stats"]["matched"], 2)
        self.assertEqual(r1["stats"]["added"], 0)
        names = {e["eid"]: e["text"] for e in r1["elements"]}
        self.assertEqual(names, {"p1": "Alpha", "p2": "Beta"})
        # one pixel element, two nodes: only the best (lowest uia id on tie) matches, the other is added
        r3 = m.merge([p1], tree([n1, n2]))
        self.assertEqual(r3["stats"]["matched"], 1)
        self.assertEqual(r3["stats"]["added"], 1)
        # the matched element got the lower uia id on the tie
        matched = next(e for e in r3["elements"] if e.get("uia_match_iou") is not None)
        self.assertEqual(matched["uia"]["uia_id"], "uia-1")

    def test_multiple_conflicts_listed(self):
        nodes = [node(1, "button", "Save", [0, 0, 100, 30]), node(2, "text", "Export saved. Invoice 2026.", [0, 50, 200, 20]),
                 node(3, "pane", "typed-value", [0, 100, 150, 20])]
        pixels = [px("b", [0, 0, 100, 30], "Sove"), px("l", [0, 50, 200, 20], "Export saved. Inv0ice 2O26."), px("v", [0, 100, 150, 20], "typed-vаlue")]
        res = m.merge(pixels, tree(nodes))
        self.assertEqual(res["stats"]["conflicts"], 3)
        self.assertEqual([c["eid"] for c in res["conflicts"]], ["b", "l", "v"])
        self.assertEqual([e["text"] for e in res["elements"]], ["Save", "Export saved. Invoice 2026.", "typed-value"])
        self.assertEqual(res["elements"][1]["ocr_text"], "Export saved. Inv0ice 2O26.")

    def test_determinism_repeat_and_deepcopy(self):
        pixels = [px("a", [0, 0, 10, 10], "t1"), px("b", [20, 0, 10, 10], "t2")]
        nodes = [node(1, "button", "T1", [0, 0, 10, 10]), node(2, "button", "New", [50, 50, 10, 10])]
        orig_p, orig_n = copy.deepcopy(pixels), copy.deepcopy(nodes)
        r1 = m.merge(pixels, tree(nodes))
        r2 = m.merge(pixels, tree(nodes))
        self.assertEqual(json.dumps(r1, sort_keys=True), json.dumps(r2, sort_keys=True))
        self.assertEqual(pixels, orig_p)
        self.assertEqual(nodes, orig_n)

    def test_load_pixels_from_events_jsonl_and_pixels_file(self):
        with tempfile.TemporaryDirectory(prefix="t615-") as td:
            ev = Path(td) / "events.jsonl"
            ev.write_text("\n".join(json.dumps(x) for x in [
                {"type": "capture", "ts": 1},
                px("a", [0, 0, 10, 10], "one"),
                {"type": "pixel", "element": px("b", [20, 0, 10, 10], "two", "pixel")},
                {"kind": "note", "text": "no rect"},
            ]) + "\n", encoding="utf-8")
            pixels = m.load_pixels(str(ev))
            self.assertEqual([p["eid"] for p in pixels], ["a", "b"])
            self.assertEqual(pixels[1]["text"], "two")
            pf = Path(td) / "pixels.json"
            pf.write_text(json.dumps({"elements": [px("c", [1, 1, 5, 5], "three")]}), encoding="utf-8")
            self.assertEqual([p["eid"] for p in m.load_pixels(pixels_path=str(pf))], ["c"])
            # duplicate ids get suffixed, nothing lost
            dup = m.load_pixels(pixels=[px("x", [0, 0, 1, 1], "1"), px("x", [0, 0, 1, 1], "2")])
            self.assertEqual([p["eid"] for p in dup], ["x", "x#2"])

    def test_markdown_and_cli_synthetic_with_artifact(self):
        with tempfile.TemporaryDirectory(prefix="t615-") as td:
            args = [sys.executable, "-B", str(ROOT / "tools" / "av_shell_uia_merge.py"), "--synthetic", "--out", td]
            if ARTIFACT.exists():
                args += ["--uia", str(ARTIFACT)]
            proc = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
            self.assertEqual(proc.returncode, 0, proc.stderr[-300:])
            merged = json.loads((Path(td) / "merged.json").read_text(encoding="utf-8"))
            self.assertEqual(json.loads(proc.stdout), merged)
            md = (Path(td) / "merged.md").read_text(encoding="utf-8")
            self.assertIn("| eid | source | text |", md)
            self.assertIn("px-label", md)
            self.assertEqual(len(md.splitlines()) > 6, True)
            # passthrough CLI without --uia
            proc2 = subprocess.run([sys.executable, "-B", str(ROOT / "tools" / "av_shell_uia_merge.py"), "--synthetic"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
            self.assertEqual(proc2.returncode, 0)
            p2 = json.loads(proc2.stdout)
            self.assertFalse(p2["uia_enabled"])
            self.assertEqual(p2["stats"]["matched"], 0)


@unittest.skipUnless(ARTIFACT.exists(), "T-604 retained UIA artifact not present")
class ArtifactTests(unittest.TestCase):
    def test_sample_t604_artifact_merges_synthetic_pixels(self):
        pixels = m.synthetic_demo()["pixels"]
        uia = json.loads(ARTIFACT.read_text(encoding="utf-8-sig"))
        res = m.merge(pixels, uia)
        self.assertTrue(res["uia_enabled"])
        self.assertEqual(res["source_layer"], "pixel+uia")
        self.assertEqual(res["stats"]["matched"], 3)
        self.assertEqual(res["stats"]["added"], 0)
        self.assertEqual(res["stats"]["conflicts"], 3)
        self.assertEqual(res["stats"]["skipped_windows"], 1)
        by = {e["eid"]: e for e in res["elements"]}
        self.assertEqual(by["px-label"]["text"], "Export saved. Invoice 2026.")
        self.assertEqual(by["px-label"]["ocr_text"], "Export saved. Inv0ice 2O26.")
        self.assertEqual(by["px-label"]["uia"]["automation_id"], "542379366")
        self.assertEqual(by["px-button"]["uia"]["automation_id"], "413139116")
        self.assertEqual(by["px-value"]["uia"]["automation_id"], "72362858")
        self.assertEqual(by["px-title"].get("uia"), None)  # Window node skipped
        self.assertEqual(by["px-unmatched"]["source"], "pixel")
        self.assertEqual(len(res["elements"]), 5)


if __name__ == "__main__":
    unittest.main()
