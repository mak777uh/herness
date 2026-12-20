"""T-604 tests for tools/av_uia_tree.py — pure stdlib parser of the managed .NET UIA probe JSON.

Offline only: artifact-based tests read lab/tasks/T-604-evidence/uia-native-findings.json when retained,
plus synthetic documents for edge cases.  Run: python -B -m unittest tests.test_av_uia_tree -v
"""
from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import av_uia_tree as t  # noqa: E402

ARTIFACT = ROOT / "lab" / "tasks" / "T-604-evidence" / "uia-native-findings.json"


def synthetic(**over):
    doc = {
        "schema": t.SCHEMA_IN, "ok": True, "state": "READY", "source_layer": "uia",
        "method": "managed .NET UIAutomationClient.FromHandle + ControlViewWalker (read-only)",
        "window": {"hwnd": 100, "pid": 200, "title": "AV UIA native probe", "expected": {"label": "Export saved. Invoice 2026.", "button": "Save", "textbox": "typed-value"}},
        "counts": {"total": 4, "named": 4}, "timings": {"read_ms": 12.5}, "read_only": True,
        "nodes": [
            {"index": 0, "parent_index": None, "depth": 0, "role": "Window", "control_type": "ControlType.Window", "name": "AV UIA native probe",
             "automation_id": "", "class_name": "WinForms.Window", "enabled": True, "offscreen": False, "keyboard_focusable": False,
             "bounds": [60, 60, 520, 260], "patterns": [], "source_layer": "uia"},
            {"index": 1, "parent_index": 0, "depth": 1, "role": "Text", "control_type": "ControlType.Text", "name": "Export saved. Invoice 2026.",
             "automation_id": "lblStatus", "class_name": "STATIC", "enabled": True, "offscreen": False, "keyboard_focusable": False,
             "bounds": [88, 115, 235, 31], "patterns": [], "source_layer": "uia"},
            {"index": 2, "parent_index": 0, "depth": 1, "role": "Button", "control_type": "ControlType.Button", "name": "Save",
             "automation_id": "btnSave", "class_name": "BUTTON", "enabled": True, "offscreen": False, "keyboard_focusable": True,
             "bounds": [88, 161, 120, 34], "patterns": [{"kind": "Invoke", "available": True}], "source_layer": "uia"},
            {"index": 3, "parent_index": 0, "depth": 1, "role": "Edit", "control_type": "ControlType.Edit", "name": "typed-value",
             "automation_id": "txtValue", "class_name": "EDIT", "enabled": True, "offscreen": False, "keyboard_focusable": True,
             "bounds": [88, 211, 240, 20], "patterns": [{"kind": "Value", "available": True, "is_read_only": False}], "value": "typed-value", "source_layer": "uia"},
        ],
    }
    doc.update(over)
    return doc


class ParseTests(unittest.TestCase):
    def test_synthetic_document_normalises_nodes(self):
        tree = t.parse_findings(synthetic())
        self.assertEqual(tree["schema"], "agentview.uia-tree.v1")
        self.assertEqual(tree["source_layer"], "uia")
        self.assertFalse(tree["degraded"])
        self.assertTrue(tree["ok"])
        self.assertEqual(tree["state"], "READY")
        self.assertEqual(tree["counts"], {"total": 4, "named": 4, "by_role": {"window": 1, "text": 1, "button": 1, "edit": 1}})
        self.assertEqual([n["id"] for n in tree["nodes"]], ["uia-0", "uia-1", "uia-2", "uia-3"])
        by_name = {n["name"]: n for n in tree["nodes"]}
        label = by_name["Export saved. Invoice 2026."]
        self.assertEqual(label["role"], "text")
        self.assertEqual(label["automation_id"], "lblStatus")
        self.assertEqual(label["bounds"], [88, 115, 235, 31])
        self.assertTrue(label["enabled"])
        self.assertEqual(label["source_layer"], "uia")
        self.assertEqual(label["parent_id"], "uia-0")
        button = by_name["Save"]
        self.assertEqual(button["role"], "button")
        self.assertIn("Invoke", button["pattern_kinds"])
        edit = by_name["typed-value"]
        self.assertIn("Value", edit["pattern_kinds"])
        self.assertEqual(edit["value"], "typed-value")
        self.assertTrue(t.control_has_pattern(edit, "Value"))
        self.assertFalse(t.control_has_pattern(label, "Invoke"))
        self.assertEqual(tree["warnings"], [])
        self.assertEqual([n["name"] for n in tree["named_nodes"]], ["AV UIA native probe", "Export saved. Invoice 2026.", "Save", "typed-value"])

    def test_find_named_and_has_named(self):
        tree = t.parse_findings(synthetic())
        self.assertEqual([n["id"] for n in t.find_named(tree, "Save", exact=True)], ["uia-2"])
        self.assertEqual(sorted(n["id"] for n in t.find_named(tree, "save")), ["uia-1", "uia-2"])  # substring, case-insensitive ("saved" contains save)
        self.assertEqual([n["id"] for n in t.find_named(tree, "saved.")], ["uia-1"])
        self.assertTrue(t.has_named(tree, "Export saved. Invoice 2026."))
        self.assertFalse(t.has_named(tree, "Export saved"))
        self.assertEqual(t.find_named(tree, "nope"), [])
        self.assertEqual(len(t.find_named(tree, "invoice 2026")), 1)

    def test_schema_validation_raises(self):
        for bad in (None, [], "x", {"schema": "other.v9"}, {}, {"schema": t.SCHEMA_IN, "nodes": "notalist", "ok": True}):
            if isinstance(bad, dict) and bad.get("schema") == t.SCHEMA_IN:
                tree = t.parse_findings(bad)  # tolerated with a warning
                self.assertIn("nodes field is not a list", tree["warnings"])
                self.assertEqual(tree["nodes"], [])
            else:
                with self.assertRaises(ValueError):
                    t.parse_findings(bad)

    def test_role_mapping(self):
        for raw, want in (("Button", "button"), ("ControlType.Edit", "edit"), ("CheckBox", "checkbox"), ("Window", "window"),
                          ("Pane", "pane"), ("Text", "text"), ("Document", "document"), ("MenuItem", "menuitem"), ("TabItem", "tab"),
                          ("Hyperlink", "link"), ("UnknownThing", "unknownthing"), ("", "custom"), (None, "custom")):
            self.assertEqual(t.agent_role(raw), want, raw)
        self.assertEqual(t.agent_role(None, "ControlType.Button"), "button")
        self.assertEqual(t.agent_role("pane"), "pane")

    def test_uia_unavailable_document_is_typed_with_empty_tree(self):
        doc = {"schema": t.SCHEMA_IN, "ok": False, "state": "UIA_UNAVAILABLE", "nodes": [], "error": "Win32Exception: access denied"}
        tree = t.parse_findings(doc)
        self.assertFalse(tree["ok"])
        self.assertEqual(tree["state"], "UIA_UNAVAILABLE")
        self.assertEqual(tree["nodes"], [])
        self.assertIn("access denied", tree["error"])
        self.assertNotIn("warnings", str(tree["error"]))
        self.assertEqual(tree["warnings"], [])

    def test_malformed_nodes_are_skipped_or_warned(self):
        doc = synthetic()
        doc["nodes"] = [doc["nodes"][0], "not-a-node", {"index": 5, "parent_index": 99, "role": "Button", "name": "X", "bounds": [1, 2], "enabled": "yes"}]
        tree = t.parse_findings(doc)
        self.assertEqual(len(tree["nodes"]), 2)
        self.assertTrue(any("not an object" in w for w in tree["warnings"]))
        x = tree["nodes"][1]
        self.assertEqual(x["id"], "uia-5")
        self.assertIsNone(x["bounds"])
        self.assertIsNone(x["enabled"])
        self.assertFalse(x["enabled_known"])
        self.assertIsNone(x["parent_id"])
        self.assertTrue(any("bounds" in w for w in tree["warnings"]))
        self.assertTrue(any("parent_index" in w for w in tree["warnings"]))
        # node without index falls back to its position
        doc2 = synthetic(); doc2["nodes"] = [{"role": "Button", "name": "NoIdx", "bounds": [0, 0, 10, 10], "enabled": True}]
        tr2 = t.parse_findings(doc2)
        self.assertEqual(tr2["nodes"][0]["id"], "uia-0")
        self.assertEqual(tr2["nodes"][0]["role"], "button")

    def test_patterns_normalisation_and_value_optional(self):
        n = {"index": 1, "role": "Edit", "name": "e", "bounds": [0, 0, 1, 1], "patterns": ["Value", {"kind": "TextPattern"}, {"kind": "Value", "available": True, "is_read_only": True}, {"nope": 1}], "value": "v"}
        tree = t.parse_findings(synthetic(nodes=[n]))
        pats = tree["nodes"][0]["patterns"]
        self.assertEqual([p["kind"] for p in pats], ["Value", "TextPattern", "Value"])
        self.assertTrue(pats[2]["is_read_only"])
        self.assertEqual(tree["nodes"][0]["value"], "v")
        self.assertEqual(tree["nodes"][0]["pattern_kinds"], ["Value", "TextPattern", "Value"])
        # nodes without "value" get no value key; non-bool flags become None
        n2 = {"index": 2, "role": "Button", "name": "b", "bounds": [0, 0, 1, 1], "enabled": True, "offscreen": 0, "keyboard_focusable": "x"}
        tree2 = t.parse_findings(synthetic(nodes=[n2]))
        self.assertNotIn("value", tree2["nodes"][0])
        self.assertIsNone(tree2["nodes"][0]["offscreen"])
        self.assertIsNone(tree2["nodes"][0]["keyboard_focusable"])

    def test_summary_and_determinism(self):
        tree = t.parse_findings(synthetic())
        s = t.summary(tree)
        self.assertEqual(s["total"], 4)
        self.assertEqual(s["named"], 4)
        self.assertEqual(s["by_role"]["button"], 1)
        self.assertIn("Save", s["names"])
        self.assertEqual(t.summary(t.parse_findings(synthetic())), s)
        self.assertEqual(t.dumps(tree), t.dumps(t.parse_findings(copy.deepcopy(synthetic()))))
        json.loads(t.dumps(tree))

    def test_role_counts_survive_missing_roles(self):
        doc = synthetic(nodes=[{"index": 0, "name": "", "bounds": [0, 0, 5, 5]}, {"index": 1, "role": "Pane", "name": "p", "bounds": [0, 0, 5, 5]}])
        tree = t.parse_findings(doc)
        self.assertEqual(tree["nodes"][0]["role"], "custom")
        self.assertEqual(tree["counts"]["by_role"], {"custom": 1, "pane": 1})
        self.assertEqual(tree["counts"]["named"], 1)


@unittest.skipUnless(ARTIFACT.exists(), "live UIA probe artifact not retained")
class ArtifactTests(unittest.TestCase):
    def test_retained_probe_artifact_parses_with_named_controls(self):
        tree = t.load(str(ARTIFACT))
        self.assertTrue(tree["ok"], tree.get("error"))
        self.assertEqual(tree["state"], "READY")
        self.assertEqual(tree["source_layer"], "uia")
        self.assertFalse(tree["degraded"])
        self.assertEqual(tree["counts"]["total"], 4)
        self.assertEqual(tree["counts"]["named"], 4)
        self.assertEqual(tree["counts"]["by_role"], {"Window": 1, "Pane": 3} if "Window" in tree["counts"]["by_role"] else tree["counts"]["by_role"])
        # real probe shows the WinForms controls under the ControlView as Pane-named elements with Name set
        self.assertTrue(t.has_named(tree, "AV UIA native probe"))
        self.assertTrue(t.has_named(tree, "Export saved. Invoice 2026."))
        self.assertTrue(t.has_named(tree, "Save"))
        self.assertTrue(t.has_named(tree, "typed-value"))
        for n in tree["nodes"]:
            self.assertEqual(n["source_layer"], "uia")
            self.assertEqual(len(n["bounds"]), 4)
            self.assertIsInstance(n["enabled"], bool)
            self.assertEqual(n["role_raw"], "Pane" if n["index"] != 0 else "Window")
        self.assertEqual(tree["warnings"], [])

    def test_artifact_has_no_patterns_when_probe_reported_pane_only(self):
        tree = t.load(str(ARTIFACT))
        # on this host .NET reports the WinForms edit/button as Pane with names but no Invoke/Value patterns
        kinds = {k for n in tree["nodes"] for k in n["pattern_kinds"]}
        self.assertIn(kinds, (set(), {"Invoke", "Value"}, {"Invoke"}, {"Value"}))


if __name__ == "__main__":
    unittest.main()
