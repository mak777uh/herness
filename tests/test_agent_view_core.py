from __future__ import annotations
import json, pathlib, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core import agent_view as av
from core import agent_view_codec as codec
from core import agent_view_identity as ident
from tools import av_fixture_app as fx
from tools import av_recall_exam as exam
from tools import av_gate_fast as gate

RAW = fx.build()


def snap(raw=None, **kw):
    kw.setdefault("seq", 1); kw.setdefault("at_ms", 1000)
    return av.make_snapshot(raw or RAW, **kw)


def by_aid(doc, aid):
    return next(e for e in doc["entities"] if e["sig"]["aid"] == aid)


class T01_Canonical(unittest.TestCase):
    def test_01_determinism_100(self):
        self.assertEqual(len({av.canonical_json(snap()) for _ in range(100)}), 1)

    def test_02_view_id_stable_100(self):
        self.assertEqual(len({snap(at_ms=1000 + i)["view_id"] for i in range(100)}), 1)

    def test_03_sorted_keys(self):
        s = av.canonical_json({"b": 1, "a": 2})
        self.assertEqual(s, '{"a":2,"b":1}')

    def test_04_hash_excludes_seq(self):
        self.assertEqual(snap(seq=1)["view_id"], snap(seq=77)["view_id"])

    def test_05_hash_excludes_wall(self):
        r2 = dict(RAW, wall_iso="2030-01-01T00:00:00Z")
        self.assertEqual(snap()["view_id"], snap(r2)["view_id"])

    def test_06_repeat_empty_deltas(self):
        a = snap(); b = snap(prev=a, seq=2, at_ms=1400)
        self.assertEqual(b["deltas"], [])

    def test_07_view_id_format(self):
        self.assertRegex(snap()["view_id"], r"^av2-[0-9a-f]{12}$")


class T02_Validate(unittest.TestCase):
    def test_08_valid(self):
        av.validate(snap())

    def test_09_missing_top(self):
        d = snap(); d.pop("coverage")
        with self.assertRaises(av.AVError) as c: av.validate(d)
        self.assertEqual(c.exception.code, "SCHEMA_INVALID")

    def test_10_bad_schema(self):
        d = snap(); d["schema"] = "x"
        with self.assertRaises(av.AVError): av.validate(d)

    def test_11_bad_ev(self):
        d = snap(); d["entities"][0]["ev"] = "guessed"
        with self.assertRaises(av.AVError): av.validate(d)

    def test_12_conf_range(self):
        d = snap(); d["entities"][0]["conf"] = 1.5
        with self.assertRaises(av.AVError): av.validate(d)

    def test_13_observed_needs_witness(self):
        d = snap(); d["entities"][0]["src"] = ["ghost"]
        with self.assertRaises(av.AVError): av.validate(d)

    def test_14_dup_eid(self):
        d = snap(); d["entities"][1]["eid"] = d["entities"][0]["eid"]
        with self.assertRaises(av.AVError): av.validate(d)

    def test_15_orphan_cap(self):
        d = snap(); d["capabilities"][0]["eid"] = "e_none"
        with self.assertRaises(av.AVError): av.validate(d)

    def test_16_false_gone_guard(self):
        d = snap(); d["coverage"]["complete"] = False
        d["deltas"] = [{"seq": 1, "at": 1, "type": "gone", "eid": "e_x", "ev": "observed"}]
        with self.assertRaises(av.AVError): av.validate(d)

    def test_17_schema_drift(self):
        s = json.loads((ROOT / "docs/nexus/av.schema.v2.json").read_text(encoding="utf-8"))
        self.assertEqual(sorted(s["required"]), sorted(av.REQUIRED_TOP))
        self.assertEqual(sorted(s["definitions"]["entity_full"]["required"]), sorted(av.REQUIRED_ENTITY))
        self.assertEqual(sorted(s["definitions"]["capability_full"]["required"]), sorted(av.REQUIRED_CAP))


class T03_Privacy(unittest.TestCase):
    def test_18_password_value_none(self):
        self.assertIsNone(by_aid(snap(), "txtSecret")["value"])

    def test_19_password_policy(self):
        self.assertEqual(by_aid(snap(), "txtSecret")["value_policy"], "redacted:password")

    def test_20_canary_absent_all_levels(self):
        for lv in codec.LEVELS:
            self.assertNotIn(fx.CANARY, av.canonical_json(codec.project(snap(), lv)))

    def test_21_canary_absent_after_rotation(self):
        d = snap(fx.perturb(RAW, "password_canary"))
        self.assertNotIn("rot1337", av.canonical_json(d))

    def test_22_offscreen_value_omitted(self):
        raw = fx.perturb(RAW, "virtualize")
        e = by_aid(snap(raw), "item3")
        self.assertEqual(e["value_policy"], "omitted:offscreen")

    def test_23_empty_value_omitted(self):
        self.assertEqual(by_aid(snap(), "btnSave")["value_policy"], "omitted:empty")

    def test_24_hash_policy_masks_names(self):
        d = snap(name_policy="hash")
        self.assertTrue(all(e["name"].startswith("h:") for e in d["entities"]))
        self.assertTrue(d["window"]["title"]["redacted"])


class T04_Frame(unittest.TestCase):
    def test_25_client_relative(self):
        self.assertEqual(by_aid(snap(), "btnSave")["rect"], [4, 4, 80, 24])

    def test_26_units_and_dpi(self):
        f = snap()["frame"]
        self.assertEqual((f["origin"], f["units"], f["dpi"]), ("client", "phys_px", 96))

    def test_27_drag_single_frame_delta(self):
        a = snap(); b = snap(fx.perturb(RAW, "drag_window"), prev=a, seq=2, at_ms=1500)
        self.assertEqual({d["type"] for d in b["deltas"]}, {"frame_changed"})

    def test_28_drag_preserves_eids(self):
        a = snap(); b = snap(fx.perturb(RAW, "drag_window"), prev=a, seq=2, at_ms=1500)
        self.assertEqual({e["eid"] for e in a["entities"]}, {e["eid"] for e in b["entities"]})


class T05_Deltas(unittest.TestCase):
    def _pair(self, kind):
        a = snap(); return a, snap(fx.perturb(RAW, kind), prev=a, seq=2, at_ms=1500)

    def test_29_moved(self):
        self.assertIn("moved", {d["type"] for d in self._pair("move")[1]["deltas"]})

    def test_30_renamed(self):
        self.assertIn("renamed", {d["type"] for d in self._pair("rename")[1]["deltas"]})

    def test_31_enabled(self):
        self.assertIn("enabled_changed", {d["type"] for d in self._pair("disable")[1]["deltas"]})

    def test_32_offscreen(self):
        self.assertIn("offscreen_changed", {d["type"] for d in self._pair("virtualize")[1]["deltas"]})

    def test_33_gone_observed(self):
        a, b = self._pair("remove")
        g = [d for d in b["deltas"] if d["type"] == "gone"]
        self.assertEqual(len(g), 1); self.assertEqual(g[0]["ev"], "observed")

    def test_34_appeared(self):
        self.assertIn("appeared", {d["type"] for d in self._pair("add")[1]["deltas"]})

    def test_35_maybe_gone_when_incomplete(self):
        a = snap(); r = fx.perturb(RAW, "remove"); r["complete"] = False
        b = snap(r, prev=a, seq=2, at_ms=1500)
        types = {d["type"] for d in b["deltas"]}
        self.assertIn("maybe_gone", types); self.assertNotIn("gone", types)

    def test_36_appeared_inferred_when_prev_incomplete(self):
        r1 = dict(RAW, complete=False); a = snap(r1)
        b = snap(fx.perturb(RAW, "add"), prev=a, seq=2, at_ms=1500)
        ap = [d for d in b["deltas"] if d["type"] == "appeared"]
        self.assertTrue(ap and all(d["ev"] == "inferred" for d in ap))

    def test_37_completeness_all_perturbations(self):
        a = snap()
        for p in fx.PERTURBATIONS:
            b = snap(fx.perturb(RAW, p), prev=a, seq=2, at_ms=1500)
            self.assertTrue(av.diff(a, b)["certificate"]["complete"], p)

    def test_38_projection_diff_forbidden(self):
        a = snap()
        with self.assertRaises(av.AVError) as c:
            av.diff(codec.project(a, "L1_interactive"), a)
        self.assertEqual(c.exception.code, "PROJECTION_DIFF_FORBIDDEN")


class T06_Degradation(unittest.TestCase):
    def test_39_provider_failed_keeps_entities(self):
        a = snap()
        r = dict(RAW, provider_failed=True, nodes=[], read={"call": "x", "at_ms": 1400, "dur_ms": 0, "rc": -1, "count": 0})
        b = av.make_snapshot(r, prev=a, seq=2, at_ms=1500)
        self.assertEqual(len(b["entities"]), len(a["entities"]))
        self.assertTrue(b["coverage"]["stale"])
        self.assertNotIn("gone", {d["type"] for d in b["deltas"]})

    def test_40_provider_failed_without_prev(self):
        r = dict(RAW, provider_failed=True, nodes=[])
        with self.assertRaises(av.AVError) as c: av.make_snapshot(r, seq=1, at_ms=1000)
        self.assertEqual(c.exception.code, "TIMEOUT_PROVIDER")

    def test_41_minimized_no_gone(self):
        a = snap(); r = json.loads(json.dumps(RAW)); r["window"]["minimized"] = True
        b = av.make_snapshot(r, prev=a, seq=2, at_ms=1500)
        self.assertEqual(b["entities"], [])
        self.assertNotIn("gone", {d["type"] for d in b["deltas"]})
        self.assertFalse(b["coverage"]["complete"])

    def test_42_limits_truncation(self):
        d = snap(fx.build_large(600))
        self.assertEqual(len(d["entities"]), 500)
        self.assertIn("max_nodes", d["limits"]["hit"])
        self.assertFalse(d["coverage"]["complete"])


class T07_Identity(unittest.TestCase):
    def test_43_rerender_preserves_eids(self):
        a = snap(); b = snap(fx.perturb(RAW, "rerender"), prev=a, seq=2, at_ms=1500)
        self.assertEqual({e["eid"] for e in a["entities"]}, {e["eid"] for e in b["entities"]})
        self.assertEqual(b["deltas"], [])

    def test_44_twins_not_merged(self):
        twins = [e for e in snap()["entities"] if e["name"] == "OK"]
        self.assertEqual(len(twins), 2)
        self.assertNotEqual(twins[0]["eid"], twins[1]["eid"])

    def test_45_new_aid_new_eid(self):
        a = snap(); r = fx.perturb(RAW, "add"); b = snap(r, prev=a, seq=2, at_ms=1500)
        self.assertEqual(len(b["entities"]) - len(a["entities"]), 1)

    def test_46_cost_monotone(self):
        s = by_aid(snap(), "btnSave")["sig"]
        self.assertLess(ident.assoc_cost(s, dict(s)), ident.assoc_cost(s, dict(s, aid="other")))


class T08_CodecQueryCaps(unittest.TestCase):
    def test_47_monotonic_sizes(self):
        d = snap()
        s = {lv: len(av.canonical_json(codec.project(d, lv, query={"name_contains": "сохр"}, k=8)).encode("utf-8"))
             for lv in codec.LEVELS}
        self.assertGreater(s["L0_full"], s["L1_interactive"])
        self.assertGreater(s["L1_interactive"], s["L2_task"])
        self.assertGreater(s["L2_task"], s["L4_handle"])

    def test_48_certificate_and_explain(self):
        d = snap(); v = codec.project(d, "L2_task", query={"name_contains": "сохр"}, k=3)
        self.assertTrue(v["codec"]["lossy"])
        self.assertTrue(v["codec"]["recoverable_by"])
        dropped = set(e["eid"] for e in d["entities"]) - set(e["eid"] for e in v["entities"])
        eid = sorted(dropped)[0]
        self.assertEqual(av.explain(d, eid)["entity"]["eid"], eid)
        av.validate(v)

    def test_49_query_and_caps(self):
        d = snap()
        self.assertEqual(len(av.query(d, name_contains="сохр")), 1)
        self.assertTrue(av.query(d, verb="toggle"))
        self.assertTrue(av.query(d, kind="text_field"))
        self.assertTrue(av.query(d, area=(0, 0, 200, 60)))
        e = by_aid(d, "txtName")
        cap = next(c for c in d["capabilities"] if c["eid"] == e["eid"] and c["verb"] == "set_text")
        self.assertEqual(cap["verify"]["predicate"], "value_equals")
        self.assertEqual(cap["effect_ev"], "predicted")
        self.assertEqual(cap["support"], 0)
        self.assertTrue(all(c["status"] == "not_executable_in_R0" for c in d["capabilities"]))


class T09_Gate(unittest.TestCase):
    def test_50_ast_audit_clean(self):
        self.assertEqual(gate.ast_audit(sorted((ROOT / "core").glob("agent_view*.py"))), [])

    def test_51_recall_exam_detects_planted_defect(self):
        self.assertEqual(exam.run(0.0)["recall"], 1.0)
        self.assertLess(exam.run(0.2)["recall"], 0.95)

    def test_52_unicode_norm(self):
        self.assertEqual(av.name_norm("  ИМЯ\u00a0 "), "имя\u00a0".strip())
        self.assertEqual(av.norm_text("e\u0301"), "\u00e9")


if __name__ == "__main__":
    unittest.main(verbosity=2)
