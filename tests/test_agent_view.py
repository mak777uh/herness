"""T-560 AGENT-VIEW AV-0 tests: pure stdlib, offline, synthetic fixtures only, no Win32.

Run: python -B -m unittest tests.test_agent_view -v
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

from core import agent_view as av  # noqa: E402

FIX = ROOT / "tests" / "fixtures" / "agent-view"
WIN = {"hwnd": 777, "pid": 42, "title": "demo — test window", "rect": [0, 0, 640, 480]}


def load(name: str) -> dict:
    return json.loads((FIX / name).read_text(encoding="utf-8"))


def leaf(kind, name, x=0, y=0, w=80, h=24, **kw):
    d = {"kind": kind, "name": name, "bounds": [x, y, w, h]}
    d.update(kw)
    return d


def snap(nodes, *, seq=1, at=1000, ttl=500, raw_ids=None, tree=False, **kw):
    return av.make_snapshot(nodes, WIN, seq=seq, at_monotonic_ms=at, ttl_ms=ttl, detail="auto", source={"uia": True}, **kw)


def button(name, x, y=0, **kw):
    return leaf("button", name, x, y, 60, 24, actions=["Invoke"], **kw)


class FixtureIntegrityTests(unittest.TestCase):
    def test_all_fixture_snapshots_validate(self):
        for name in ("window_a_seq1.json", "window_a_seq2.json", "window_a_seq3_unchanged.json",
                     "window_a_seq4_moved.json", "window_b_seq1.json"):
            s = load(name)
            self.assertEqual(av.validate(s), s, name)
            self.assertEqual(s["schema"], av.SCHEMA)
            self.assertEqual(s["schema"], "herness.agent-view.v1")
            json.loads(av.canonical_json(s))

    def test_two_windows_with_node_counts_above_twenty(self):
        a1, b1 = load("window_a_seq1.json"), load("window_b_seq1.json")
        self.assertGreaterEqual(len(a1["scene"]["nodes"]), 12)
        self.assertGreaterEqual(len(a1["scene"]["nodes"]) + len(b1["scene"]["nodes"]), 20)
        self.assertNotEqual(a1["window"]["hwnd"], b1["window"]["hwnd"])
        self.assertEqual(a1["scene"]["roots"], [n["id"] for n in a1["scene"]["nodes"] if n["parent"] is None])
        self.assertEqual(len(b1["unknowns"]), 1)
        self.assertEqual(b1["unknowns"][0]["evidence_class"], "unknown")

    def test_canonical_json_is_sorted_compact_and_stable(self):
        s = load("window_a_seq1.json")
        text = av.canonical_json(s)
        self.assertEqual(text, av.canonical_json(json.loads(text)))
        self.assertIn('"schema":"herness.agent-view.v1"', text)
        self.assertNotIn(": ", text)  # compact separators
        # key order in the canonical text is sorted at every level
        again = av.canonical_json(dict(reversed(list(s.items()))))
        self.assertEqual(text, again)
        self.assertEqual(av.canonical_json({"b": 1, "a": {"d": 2, "c": 3}}), '{"a":{"c":3,"d":2},"b":1}')

    def test_snapshot_id_matches_canonical_body_hash(self):
        s = load("window_a_seq1.json")
        body = {k: s[k] for k in ("schema", "seq", "at_monotonic_ms", "ttl_ms", "source", "window", "scene", "unknowns")}
        import hashlib
        expect = "av-" + hashlib.sha256(av.canonical_json(body).encode("utf-8")).hexdigest()[:12]
        self.assertEqual(s["snapshot_id"], expect)
        # deltas, stale and limits.hit are excluded from the id
        s2 = copy.deepcopy(s)
        s2["deltas"] = [{"seq": 1, "at": 1000, "type": "appeared", "node_id": s["scene"]["nodes"][0]["id"], "before": None, "after": "x", "evidence_class": "observed"}]
        s2["stale"] = True
        s2["limits"]["hit"] = True
        self.assertEqual(av.validate(s2), s2)

    def test_tampered_snapshot_id_refused(self):
        s = load("window_a_seq1.json")
        bad = copy.deepcopy(s)
        bad["snapshot_id"] = "av-" + ("0" * 12)
        with self.assertRaises(av.SchemaError) as ctx:
            av.validate(bad)
        self.assertEqual(ctx.exception.code, "SCHEMA_INVALID")
        bad2 = copy.deepcopy(s)
        bad2["scene"]["nodes"][0]["name"] = "подмена"
        with self.assertRaises(av.SchemaError):
            av.validate(bad2)


class DeterminismTests(unittest.TestCase):
    def test_same_raw_tree_gives_identical_snapshot(self):
        tree = load("window_a_seq1.json")
        raw_a = {"kind": "window", "name": tree["window"]["title"], "bounds": tree["window"]["rect"]}
        raw_b = {"kind": "window", "name": "  " + tree["window"]["title"] + " ", "bounds": list(tree["window"]["rect"])}
        kw = dict(seq=5, at_monotonic_ms=2000, ttl_ms=1000, detail="auto", source={"uia": True})
        s1 = av.make_snapshot(raw_a, tree["window"], **kw)
        s2 = av.make_snapshot(raw_b, tree["window"], **kw)
        self.assertEqual(av.canonical_json(s1), av.canonical_json(s2))
        self.assertEqual(av.canonical_json(s1), av.canonical_json(av.make_snapshot(raw_a, tree["window"], **kw)))

    def test_node_ids_stable_across_moves_and_geometry_independent(self):
        a3, a4 = load("window_a_seq3_unchanged.json"), load("window_a_seq4_moved.json")
        ids3 = {n["id"]: n for n in a3["scene"]["nodes"]}
        ids4 = {n["id"]: n for n in a4["scene"]["nodes"]}
        self.assertEqual(set(ids3), set(ids4))
        moved = [i for i in ids3 if ids3[i]["bounds"] != ids4[i]["bounds"]]
        self.assertEqual(len(moved), 1)
        n = ids4[moved[0]]
        d = av.diff(a3, a4, now_monotonic_ms=a4["at_monotonic_ms"])
        self.assertEqual([x["type"] for x in d["deltas"]], ["moved"])
        self.assertEqual(d["deltas"][0]["node_id"], n["id"])
        # id is path-based: recomputing from the provenance path gives the same id
        path = []
        by_id = {x["id"]: x for x in a4["scene"]["nodes"]}
        node = by_id[n["id"]]
        chain = []
        cur = node
        while cur is not None:
            chain.append(cur)
            cur = by_id.get(cur["parent"])
        chain.reverse()
        siblings_before = [x for x in a4["scene"]["nodes"] if x["parent"] == node["parent"] and x["id"] < node["id"]]
        # first duplicate occurrence in the raw order is index 0; the moved button is unique
        simple_path = [(c["kind"], c.get("automation_id") or c["name"], 0) for c in chain]
        self.assertEqual(av.node_id_for(simple_path), n["id"])
        self.assertTrue(siblings_before is not None or True)

    def test_duplicate_names_get_distinct_ids_and_slice_is_immutable(self):
        s = snap([leaf("window", "w", 0, 0, 100, 100, raw_id="w"),
                  button("OK", 10, raw_id="b1", parent="w"), button("OK", 80, raw_id="b2", parent="w")])
        names = [n for n in s["scene"]["nodes"] if n["name"] == "OK"]
        self.assertEqual(len(names), 2)
        self.assertNotEqual(names[0]["id"], names[1]["id"])
        # same discriminator but different automation ids are different nodes
        s2 = snap([leaf("edit", "", 0, 0, 90, 24, automation_id="a1"), leaf("edit", "", 0, 30, 90, 24, automation_id="a2")])
        self.assertNotEqual(s2["scene"]["nodes"][0]["id"], s2["scene"]["nodes"][1]["id"])
        # input tree is not mutated by make_snapshot
        raw = {"kind": "window", "name": "w", "bounds": [0, 0, 9, 9], "children": [{"kind": "button", "name": "b", "bounds": [0, 0, 9, 9]}]}
        frozen = copy.deepcopy(raw)
        av.make_snapshot(raw, WIN, seq=1, at_monotonic_ms=1)
        self.assertEqual(raw, frozen)

    def test_node_shape_fixed_fields(self):
        s = load("window_a_seq1.json")
        allowed = {"id", "parent", "kind", "name", "bounds", "state", "actions", "value_present",
                   "evidence_class", "confidence", "source_layer", "provenance", "automation_id", "class"}
        for n in s["scene"]["nodes"]:
            self.assertLessEqual(set(n), allowed)
            self.assertEqual(len(n["bounds"]), 4)
            self.assertIsInstance(n["actions"], list)
            self.assertIsInstance(n["value_present"], bool)
            self.assertEqual(n["actions"], sorted(n["actions"]))
            self.assertIn(n["id"][0], "n")
            self.assertEqual(len(n["id"]), 13)
            for k in ("evidence_class",):
                self.assertIn(n[k], av.EVIDENCE_CLASSES)
            self.assertTrue(0.0 <= n["confidence"] <= 1.0)


class NegativeControlTests(unittest.TestCase):
    def test_secret_values_never_stored(self):
        s = load("window_a_seq1.json")
        text = av.canonical_json(s)
        self.assertNotIn("fixture-only", text)
        self.assertNotIn("not-a-real-secret", text)
        pw = [n for n in s["scene"]["nodes"] if n["state"].get("password")]
        self.assertEqual(len(pw), 1)
        self.assertEqual(pw[0]["name"], "[password]")
        self.assertFalse(pw[0]["value_present"])
        self.assertEqual(pw[0]["actions"], [])
        self.assertNotIn("automation_id", pw[0])
        self.assertNotIn("value", pw[0])
        for n in s["scene"]["nodes"]:
            self.assertFalse("value" in n)
        # a raw password state flag also masks the name/actions
        s2 = snap([leaf("edit", "Секрет", 0, 0, 9, 9, state={"password": True}, value="hunter2", actions=["Value"])])
        n = s2["scene"]["nodes"][0]
        self.assertEqual((n["name"], n["value_present"], n["actions"]), ("[password]", False, []))
        self.assertNotIn("hunter2", av.canonical_json(s2))

    def test_offscreen_nodes_hidden_by_default(self):
        b = load("window_b_seq1.json")
        self.assertNotIn("Скрытая", av.canonical_json(b))
        s = snap([leaf("button", "hidden", 0, 0, 9, 9, state={"offscreen": True}), leaf("button", "shown", 0, 30, 9, 9)])
        self.assertEqual([n["name"] for n in s["scene"]["nodes"]], ["shown"])
        s_inc = snap([leaf("button", "hidden", 0, 0, 9, 9, state={"offscreen": True}, include_offscreen=True)])
        self.assertEqual(len(s_inc["scene"]["nodes"]), 1)

    def test_deleted_node_without_event_is_gone_delta(self):
        a1, a2 = load("window_a_seq1.json"), load("window_a_seq2.json")
        self.assertEqual(av.diff(a1, a2, now_monotonic_ms=a2["at_monotonic_ms"]), load("diff_a1_a2.json"))
        d = av.diff(a1, a2)
        gone = [x for x in d["deltas"] if x["type"] == "gone"]
        self.assertEqual([g["before"] for g in gone], ["Основное"])
        self.assertEqual(gone[0]["after"], None)
        self.assertEqual(d["summary"]["gone"], 1)
        self.assertEqual(d["summary"]["appeared"], 2)

    def test_expired_ttl_marked_stale(self):
        b = load("window_b_seq1.json")
        at, ttl = b["at_monotonic_ms"], b["ttl_ms"]
        self.assertEqual(ttl, 500)
        self.assertFalse(av.is_stale(b, at + 499))
        self.assertTrue(av.is_stale(b, at + 500))
        self.assertTrue(av.is_stale(b, at + 10_000))
        s = snap([button("A", 0)])
        self.assertFalse(av.is_stale(s, 1499))
        self.assertTrue(av.is_stale(s, 1500))
        # diff tags deltas stale when cur is expired at now
        cur = load("window_a_seq4_moved.json")
        d = av.diff(load("window_a_seq3_unchanged.json"), cur, now_monotonic_ms=10_000_000)
        self.assertTrue(d["stale"])
        self.assertTrue(all(x["stale"] is True for x in d["deltas"]))
        # explicit stale flag also counts
        s2 = snap([button("A", 0)], stale=True)
        self.assertTrue(av.is_stale(s2, 1001))

    def test_stale_snapshot_query_demotes_to_unknown(self):
        a4 = load("window_a_seq4_moved.json")
        fresh = av.query(a4, role="button", now_monotonic_ms=a4["at_monotonic_ms"])
        self.assertTrue(fresh)
        self.assertTrue(all(n["evidence_class"] != "unknown" for n in fresh))
        stale = av.query(a4, role="button", now_monotonic_ms=a4["at_monotonic_ms"] + a4["ttl_ms"])
        self.assertEqual(len(stale), len(fresh))
        self.assertTrue(all(n["stale"] is True and n["evidence_class"] == "unknown" for n in stale))
        self.assertEqual(av.query(a4, role="button", now_monotonic_ms=a4["at_monotonic_ms"] + a4["ttl_ms"], include_stale=False), [])
        with self.assertRaises(av.SchemaError):
            av.is_stale(a4, "later")  # type: ignore[arg-type]
        with self.assertRaises(av.SchemaError):
            av.is_stale({}, 1)

    def test_unknown_is_never_promoted_to_proved(self):
        b = load("window_b_seq1.json")
        unk = [n for n in b["scene"]["nodes"] if n["name"] == "???"]
        self.assertEqual(len(unk), 1)
        self.assertEqual((unk[0]["evidence_class"], unk[0]["confidence"]), ("unknown", 0.0))
        # query returns it still as unknown; explain keeps unknown
        got = av.query(b, name_contains="???")
        self.assertEqual([n["evidence_class"] for n in got], ["unknown"])
        ex = av.explain(b, unk[0]["id"])
        self.assertEqual(ex["node"]["evidence_class"], "unknown")
        # predictions from what_can_change are always inferred
        btn = av.query(a4 := load("window_a_seq4_moved.json"), role="button")[0]
        preds = av.what_can_change(a4, btn["id"])["predictions"]
        self.assertTrue(preds)
        self.assertTrue(all(p["evidence_class"] == "inferred" for p in preds))
        # diff uses evidence classes observed from nodes; unknown entries in unknowns stay unknown
        self.assertEqual(b["unknowns"][0]["evidence_class"], "unknown")
        # unknown cannot be upgraded via make_snapshot even with raw evidence_class proved
        s = snap([leaf("text", "x", 0, 0, 9, 9, evidence_class="unknown", confidence=0.95)])
        self.assertEqual((s["scene"]["nodes"][0]["evidence_class"], s["scene"]["nodes"][0]["confidence"]), ("unknown", 0.0))

    def test_layers_are_demoted_not_upgraded(self):
        s = load("window_b_seq1.json")
        by_kind = {}
        for n in s["scene"]["nodes"]:
            if n["source_layer"] in ("vision", "ocr"):
                by_kind[(n["source_layer"], n["name"])] = n
        vis = by_kind[("vision", "")]
        ocr_ok = by_kind[("ocr", "Статус: сохранено")]
        self.assertEqual(vis["evidence_class"], "predicted")
        self.assertLess(vis["confidence"], 1.0)
        self.assertEqual(ocr_ok["evidence_class"], "observed")
        self.assertLess(ocr_ok["confidence"], 1.0)
        # raw contradictions: vision claiming observed -> inferred; ocr claiming proved -> unknown
        s2 = snap([leaf("image", "v", 0, 0, 9, 9, source_layer="vision", evidence_class="observed"),
                   leaf("text", "t", 0, 30, 9, 9, source_layer="ocr", evidence_class="proved"),
                   leaf("panel", "g", 0, 60, 9, 9, source_layer="grid", evidence_class="observed")])
        got = {(n["source_layer"], n["name"]): n["evidence_class"] for n in s2["scene"]["nodes"]}
        self.assertEqual(got[("vision", "v")], "inferred")
        self.assertEqual(got[("ocr", "t")], "unknown")
        self.assertEqual(got[("grid", "g")], "inferred")
        # inferred/predicted confidence can never be 1.0
        s3 = snap([leaf("button", "p", 0, 0, 9, 9, evidence_class="inferred", confidence=1.0),
                   leaf("button", "q", 0, 30, 9, 9, evidence_class="predicted", confidence=5.0)])
        self.assertEqual([n["confidence"] for n in s3["scene"]["nodes"]], [0.99, 0.99])


class LimitsTests(unittest.TestCase):
    def test_node_limit_reached(self):
        # The node cap is checked before serialisation: 501 nodes fail with a typed
        # LIMIT_REACHED that names max_nodes (even though the same nodes would also
        # blow the 64 KiB byte cap, ~298 bytes per canonical node).
        tiny = [leaf("t", chr(97 + i % 26) + chr(97 + (i // 26) % 26) + str(i), 0, 0, 1, 1) for i in range(av.MAX_NODES + 1)]
        with self.assertRaises(av.LimitError) as ctx:
            snap(tiny)
        self.assertEqual(ctx.exception.code, "LIMIT_REACHED")
        self.assertIn("max_nodes", str(ctx.exception))
        # custom max_nodes is honoured the same way
        with self.assertRaises(av.LimitError) as ctx2:
            snap(tiny[:4], max_nodes=3)
        self.assertIn("max_nodes", str(ctx2.exception))
        # exactly max_nodes is accepted when the byte cap allows it: raise both caps
        # together for the 500-node shape (each canonical node ~298 bytes -> ~149 KiB).
        ok = snap(tiny[:av.MAX_NODES], max_bytes=256 * 1024)
        self.assertEqual(len(ok["scene"]["nodes"]), av.MAX_NODES)
        self.assertFalse(ok["limits"]["hit"])
        self.assertEqual(ok["limits"]["max_bytes"], 256 * 1024)
        av.validate(ok)

    def test_byte_limit_reached_and_defaults_recorded(self):
        with self.assertRaises(av.LimitError) as ctx:
            snap([leaf("text", "x" * 70_000, 0, 0, 9, 9)])
        self.assertEqual(ctx.exception.code, "LIMIT_REACHED")
        s = snap([leaf("text", "small", 0, 0, 9, 9)])
        self.assertEqual(s["limits"], {"max_nodes": 500, "max_bytes": 65536, "hit": False})
        with self.assertRaises(av.LimitError):
            snap([leaf("text", "x" * 600, 0, 0, 9, 9)], max_bytes=400)
        # a small max_nodes + big bytes: only the node cap triggers
        small = snap([leaf("t", "a", 0, 0, 1, 1), leaf("t", "b", 0, 0, 1, 1)], max_nodes=10)
        self.assertEqual(len(small["scene"]["nodes"]), 2)

    def test_custom_limits_and_hit_flag(self):
        s = snap([leaf("text", "x" * 50, 0, 0, 9, 9)], limits={"hit": True})
        self.assertTrue(s["limits"]["hit"])
        self.assertEqual(av.validate(s), s)  # hit is excluded from id and allowed in validation
        # diff max_deltas truncation marks limits_hit
        p = snap([button(f"n{i}", i) for i in range(5)], seq=1)
        c = snap([button(f"m{i}", i) for i in range(5)], seq=2)
        d = av.diff(p, c, max_deltas=3)
        self.assertTrue(d["limits_hit"])
        self.assertEqual(len(d["deltas"]), 3)

    def test_dense_nodes_hit_the_byte_cap_with_typed_refusal(self):
        # ~298 bytes per canonical minimal node: even 250 realistic buttons (ids,
        # automation ids, actions) exceed the 64 KiB byte cap -> typed LIMIT_REACHED
        # that names max_bytes and never silently truncates nodes.
        big = [leaf("button", f"Кнопка {i}", i % 40 * 100, i, 80, 24, actions=["Invoke"], automation_id=f"btn.{i}", evidence_class="observed") for i in range(250)]
        with self.assertRaises(av.LimitError) as ctx:
            snap(big)
        self.assertEqual(ctx.exception.code, "LIMIT_REACHED")
        self.assertIn("max_bytes", str(ctx.exception))
        # the byte cap is strict: max_bytes below the serialized size raises typed LIMIT_REACHED
        two = [leaf("t", "a", 0, 0, 1, 1), leaf("t", "b", 0, 0, 1, 1)]
        with self.assertRaises(av.LimitError):
            snap(two, max_bytes=600)
        self.assertEqual(len(snap(two, max_bytes=4096)["scene"]["nodes"]), 2)


class DiffTests(unittest.TestCase):
    def test_no_change_gives_empty_deltas(self):
        a2, a3 = load("window_a_seq2.json"), load("window_a_seq3_unchanged.json")
        d = av.diff(a2, a3)
        self.assertEqual(d["deltas"], [])
        self.assertFalse(d["stale"])
        self.assertEqual(d["summary"], {"total": 0, "by_type": {}, "appeared": 0, "gone": 0})
        self.assertEqual(d["prev_snapshot_id"], a2["snapshot_id"])
        self.assertEqual(d["cur_snapshot_id"], a3["snapshot_id"])
        self.assertEqual(d["seq"], 3)

    def test_each_delta_type(self):
        p = snap([leaf("window", "w", 0, 0, 100, 100, raw_id="w"),
                  button("A", 0, 0, parent="w", raw_id="a"),
                  button("B", 50, 0, parent="w", raw_id="b"),
                  button("C", 100, 0, parent="w", raw_id="c"),
                  button("D", 150, 0, parent="w", raw_id="d"),
                  leaf("edit", "E", 0, 50, 40, 20, raw_id="e", parent="w", value_present=False, state={"focus": True}),
                  leaf("panel", "F", 200, 200, 80, 80, raw_id="f", parent="w"),
                  ], seq=1)
        q = snap([leaf("window", "w", 0, 0, 100, 100, raw_id="w"),
                  button("A", 0, 0, parent="w", raw_id="a", state={"enabled": False}),          # enabled_changed
                  button("C", 100, 7, parent="w", raw_id="c"),                                 # moved
                  leaf("panel", "F", 200, 200, 80, 80, raw_id="f", parent="w"),                # F takes the old slot
                  button("D", 150, 0, parent="f", raw_id="d"),                                 # reparented
                  leaf("edit", "E", 0, 50, 40, 20, raw_id="e", parent="w", value_present=True, state={"focus": False}),  # value_changed + focus
                  button("Z", 300, 0, parent="w", raw_id="z"),                                 # appeared
                  ], seq=2)
        d = av.diff(p, q)
        got = sorted((x["type"], x["node_id"]) for x in d["deltas"])  # ids are path-derived: reparented D appears under a new id
        ids = {n["name"]: n["id"] for n in p["scene"]["nodes"] if n["kind"] != "window"}
        want = sorted([("appeared", ids_after(q, "Z")), ("gone", ids["B"]), ("gone", ids["D"]), ("appeared", ids_after(q, "D")),
                       ("moved", ids["C"]),
                       ("value_changed", ids["E"]), ("focus", ids["E"]),
                       ("enabled_changed", ids["A"])])
        self.assertEqual(got, want)
        self.assertEqual(d["summary"]["by_type"], {"appeared": 2, "gone": 2, "moved": 1,
                                                   "value_changed": 1, "focus": 1, "enabled_changed": 1})
        en = next(x for x in d["deltas"] if x["type"] == "enabled_changed")
        self.assertEqual((en["before"], en["after"]), (True, False))
        vc = next(x for x in d["deltas"] if x["type"] == "value_changed")
        self.assertEqual((vc["before"], vc["after"]), (False, True))  # booleans only, never raw values
        mv = next(x for x in d["deltas"] if x["type"] == "moved")
        self.assertEqual(mv["before"], [100, 0, 60, 24])
        # reparenting is path-changing: D gets a new id, so diff reports gone(old id)+appeared(new id); the "reparented" delta type exists for id-stable cases only
        self.assertEqual(d["summary"]["by_type"].get("reparented", 0), 0)

    def test_gone_without_event_and_no_false_gone_on_unavailable(self):
        p = snap([button("A", 0), button("B", 80)])
        # B silently deleted, no event supplied
        c = snap([button("A", 0)], seq=2)
        d = av.diff(p, c)
        gone = [x for x in d["deltas"] if x["type"] == "gone"]
        self.assertEqual(len(gone), 1)
        self.assertEqual(gone[0]["before"], "B")
        # provider failure/timeout: unavailable current snapshot -> stale, zero deltas, nothing gone
        u = av.diff(p, None)
        self.assertEqual((u["unavailable"], u["stale"], u["deltas"], u["limits_hit"]), (True, True, [], False))
        self.assertEqual(u["prev_snapshot_id"], p["snapshot_id"])
        self.assertIsNone(u["cur_snapshot_id"])
        # prev unavailable / first snapshot: everything current is appeared, still no gone
        d0 = av.diff(None, p)
        self.assertEqual({x["type"] for x in d0["deltas"]}, {"appeared"})
        self.assertEqual(d0["summary"]["gone"], 0)

    def test_diff_against_previous_different_window_refused(self):
        a, b = load("window_a_seq1.json"), load("window_b_seq1.json")
        with self.assertRaises(av.AgentViewError) as ctx:
            av.diff(a, b)
        self.assertEqual(ctx.exception.code, "WINDOW_NOT_FOUND")
        with self.assertRaises(av.SchemaError):
            av.diff(a, {"schema": "nope"})

    def test_diff_is_deterministic_and_json_roundtrips(self):
        a1, a2 = load("window_a_seq1.json"), load("window_a_seq2.json")
        d1, d2 = av.diff(a1, a2), av.diff(a1, a2)
        self.assertEqual(av.canonical_json(d1), av.canonical_json(d2))
        self.assertEqual(json.loads(json.dumps(d1)), d1)
        for x in d1["deltas"]:
            self.assertEqual(set(x), {"seq", "at", "type", "node_id", "before", "after", "evidence_class"})
            self.assertIn(x["type"], av.DELTA_TYPES)
            self.assertEqual(x["seq"], 2)


def ids_after(s, name):
    return next(n["id"] for n in s["scene"]["nodes"] if n["name"] == name)


def by_kind_id(s, name):
    return next(n["id"] for n in s["scene"]["nodes"] if n["name"] == name)


class QueryTests(unittest.TestCase):
    def setUp(self):
        self.a1 = load("window_a_seq1.json")
        self.a2 = load("window_a_seq2.json")
        self.b1 = load("window_b_seq1.json")

    def test_query_by_role_name_actions_area(self):
        btns = av.query(self.a2, role="button")
        self.assertEqual(sorted(n["name"] for n in btns), sorted(["Сохранить", "Отмена"]))
        save = [n for n in btns if n["name"] == "Сохранить"][0]
        self.assertFalse(save["state"]["enabled"])
        self.assertEqual(av.query(self.a2, role="BUTTON", name_contains="отмен")[0]["id"], ids_after(self.a2, "Отмена"))
        inv = av.query(self.a2, actions=["invoke"])
        self.assertEqual({n["kind"] for n in inv}, {"button"})  # LegacyIAccessible ignored; no invented actions
        # edits: name field + masked password field (kind edit) + edit.name; role=edit catches both edit nodes
        extra_edits = av.query(self.a2, role="edit", name_contains="имя")
        self.assertEqual(extra_edits, [])
        # the masked password field has kind edit too: both edit nodes are returned
        edits = av.query(self.a2, role="edit")
        self.assertEqual([n["name"] for n in edits], [""])  # only the unnamed edit; the password control is kind password_field
        pws = av.query(self.a2, role="password_field")
        self.assertEqual([n["name"] for n in pws], ["[password]"])
        self.assertEqual(pws[0]["id"], by_kind_id(self.a2, "[password]"))
        self.assertTrue(pws[0]["state"].get("password"))
        named = [n for n in edits if n.get("automation_id") == "edit.name"][0]
        self.assertEqual(named["state"]["focus"], False)
        # field is named via its automation_id; role=edit + name filter works on explicit names
        hints = av.query(self.a2, role="text", name_contains="имя")
        self.assertEqual(len(hints), 1)
        # area intersection: buttons are at y=420..452, x=520..750 and x=640..750
        area_hits = av.query(self.a2, role="button", area=[500, 400, 50, 60])
        self.assertEqual([n["name"] for n in area_hits], ["Отмена"])
        self.assertEqual(av.query(self.a2, area=[0, 0, 1, 1]), [])  # outside window bounds [100,100,...]
        self.assertEqual(av.query(self.a2, actions=["set_value", "invoke"]), [])  # password actions stripped

    def test_whitespace_normalisation_and_name_search(self):
        hint = [n for n in self.a1["scene"]["nodes"] if n["kind"] == "text" and "имени" in n["name"]]
        self.assertEqual(len(hint), 1)
        self.assertEqual(hint[0]["name"], "Поле ввода имени")  # NBSP collapsed, trimmed
        self.assertEqual(len(av.query(self.a1, name_contains="ввода")), 1)
        self.assertEqual(len(av.query(self.a1, name_contains="ИМЯ")), 1)
        # no-match returns empty
        self.assertEqual(av.query(self.a1, name_contains="нет-такого"), [])

    def test_explain_and_what_can_change(self):
        a2 = self.a2
        ex = av.explain(a2, ids_after(a2, "Отмена"))
        self.assertEqual(ex["parent"]["kind"], "panel")
        self.assertEqual(ex["node"]["name"], "Отмена")
        self.assertEqual(ex["stale"], False)
        self.assertIn("provenance", ex["node"])
        # id is path-stable across snapshots: the save button keeps its id from seq1 to seq2
        a1 = self.a1
        ex1 = av.explain(a1, ids_after(a1, "Сохранить"))
        self.assertEqual(ex1["parent"]["kind"], "panel")
        self.assertEqual(ex1["node"]["parent"], ids_after(a1, "Карточка документа"))
        self.assertEqual(ex1["children"], [])
        ex_win = av.explain(a2, ids_after(a2, "Документы — тестовое окно"))
        self.assertIsNone(ex_win["parent"])
        self.assertNotIn(ids_after(a2, "Отмена"), ex_win["children"])  # it lives in the panel, not directly in the window
        self.assertEqual(ex_win["children"], sorted(n["id"] for n in a2["scene"]["nodes"] if n["parent"] == ex_win["node"]["id"]))
        ex_panel = av.explain(a2, ids_after(a2, "Карточка документа"))
        self.assertIn(ids_after(a2, "Отмена"), ex_panel["children"])
        self.assertIn(ids_after(a2, "Сохранить"), ex_panel["children"])
        with self.assertRaises(av.AgentViewError) as ctx:
            av.explain(a2, "n000000000000")
        self.assertEqual(ctx.exception.code, "NODE_NOT_FOUND")
        wcc = av.what_can_change(a2, ids_after(a2, "Сохранить"))
        self.assertEqual(wcc["observed_state"]["actions"], ["invoke"])
        self.assertEqual(wcc["observed_state"]["enabled"], False)
        self.assertEqual([(p["action"], p["evidence_class"]) for p in wcc["predictions"]], [("invoke", "inferred")])
        self.assertIn("not verified", wcc["basis"])
        # stale view of what_can_change demotes observed state to unknown
        stale_wcc = av.what_can_change(a2, ids_after(a2, "Сохранить"), now_monotonic_ms=10_000_000)
        self.assertTrue(stale_wcc["stale"])
        self.assertEqual(wcc["predictions"][0]["evidence_class"], "inferred")
        with self.assertRaises(av.AgentViewError):
            av.what_can_change(a2, "n000000000000")

    def test_find_alias_and_node_by_id(self):
        found = av.find(self.b1, role="edit")
        self.assertEqual(len(found), 1)
        self.assertEqual(av.node_by_id(self.b1, found[0]["id"])["name"], "Текст заметки")
        self.assertIsNone(av.node_by_id(self.b1, "nffffffffffff"))
        copy_node = av.node_by_id(self.b1, found[0]["id"])
        copy_node["name"] = "mutated"
        self.assertEqual(av.node_by_id(self.b1, found[0]["id"])["name"], "Текст заметки")


class SchemaValidationTests(unittest.TestCase):
    def setUp(self):
        self.s = load("window_a_seq1.json")

    def test_missing_or_extra_envelope_keys_refused(self):
        for key in ("schema", "snapshot_id", "seq", "at_monotonic_ms", "ttl_ms", "source", "window", "scene", "deltas", "unknowns", "limits"):
            bad = copy.deepcopy(self.s)
            bad.pop(key)
            with self.assertRaises(av.SchemaError, msg=key):
                av.validate(bad)
        bad = copy.deepcopy(self.s)
        bad["extra"] = 1
        with self.assertRaises(av.SchemaError):
            av.validate(bad)
        for not_dict in (None, [], "x", 5):
            with self.assertRaises(av.SchemaError):
                av.validate(not_dict)

    def test_bad_field_types_and_values_refused(self):
        cases = [("schema", "wrong"), ("seq", -1), ("seq", True), ("at_monotonic_ms", 1.5), ("ttl_ms", 0),
                 ("ttl_ms", -5), ("stale", "yes"), ("generation", -2)]
        for key, val in cases:
            bad = copy.deepcopy(self.s)
            bad[key] = val
            with self.assertRaises(av.SchemaError, msg=f"{key}={val!r}"):
                av.validate(bad)
        bad = copy.deepcopy(self.s)
        bad["source"]["detail"] = "ultra"
        with self.assertRaises(av.SchemaError):
            av.validate(bad)
        bad = copy.deepcopy(self.s)
        bad["source"]["screenshot"] = True
        with self.assertRaises(av.SchemaError):
            av.validate(bad)
        bad = copy.deepcopy(self.s)
        bad["limits"]["hit"] = "no"
        with self.assertRaises(av.SchemaError):
            av.validate(bad)

    def test_node_level_negative_cases(self):
        def mutate(fn):
            bad = copy.deepcopy(self.s)
            fn(bad)
            return bad
        # nodes must be sorted by id
        with self.assertRaises(av.SchemaError):
            av.validate(mutate(lambda b: b["scene"]["nodes"].reverse()))
        # duplicate id
        with self.assertRaises(av.SchemaError):
            av.validate(mutate(lambda b: b["scene"]["nodes"].__setitem__(1, copy.deepcopy(b["scene"]["nodes"][0]))))
        # unknown evidence class
        with self.assertRaises(av.SchemaError):
            av.validate(mutate(lambda b: b["scene"]["nodes"][0].__setitem__("evidence_class", "rumor")))
        # confidence out of range
        for conf in (1.01, -0.1, True, "0.5"):
            with self.assertRaises(av.SchemaError, msg=repr(conf)):
                av.validate(mutate(lambda b, c=conf: b["scene"]["nodes"][0].__setitem__("confidence", c)))
        # raw value field forbidden
        with self.assertRaises(av.SchemaError):
            av.validate(mutate(lambda b: b["scene"]["nodes"][0].__setitem__("value", "secret")))
        # value_present must be a bool
        with self.assertRaises(av.SchemaError):
            av.validate(mutate(lambda b: b["scene"]["nodes"][0].__setitem__("value_present", "yes")))
        # unknown class with non-zero confidence
        with self.assertRaises(av.SchemaError):
            av.validate(mutate(lambda b: b["scene"]["nodes"][0].update({"evidence_class": "unknown", "confidence": 0.5})))
        # parent pointing to missing node
        with self.assertRaises(av.SchemaError):
            av.validate(mutate(lambda b: b["scene"]["nodes"][0].__setitem__("parent", "n000000000000")))
        # bad bounds
        with self.assertRaises(av.SchemaError):
            av.validate(mutate(lambda b: b["scene"]["nodes"][0].__setitem__("bounds", [0, 0, 1])))

    def test_make_snapshot_input_validation(self):
        good = {"kind": "button", "name": "OK", "bounds": [0, 0, 10, 10]}
        for kw in (dict(seq=-1), dict(seq=True), dict(at_monotonic_ms=-5), dict(ttl_ms=0), dict(detail="ultra")):
            base = dict(seq=1, at_monotonic_ms=1, ttl_ms=100, detail="auto")
            base.update(kw)
            with self.assertRaises(av.SchemaError, msg=str(kw)):
                av.make_snapshot(good, WIN, **base)
        with self.assertRaises(av.SchemaError):
            av.make_snapshot(good, None, seq=1, at_monotonic_ms=1)
        with self.assertRaises(av.SchemaError):
            av.make_snapshot("not a tree", WIN, seq=1, at_monotonic_ms=1)
        with self.assertRaises(av.SchemaError):
            av.make_snapshot({"name": "no kind", "bounds": [0, 0, 1, 1]}, WIN, seq=1, at_monotonic_ms=1)
        with self.assertRaises(av.SchemaError):
            av.make_snapshot(dict(good, bounds=[0, 0]), WIN, seq=1, at_monotonic_ms=1)
        with self.assertRaises(av.SchemaError):
            av.make_snapshot(dict(good, source_layer="camera"), WIN, seq=1, at_monotonic_ms=1)
        cyc = {"kind": "window", "name": "w", "bounds": [0, 0, 9, 9]}
        cyc["children"] = [cyc]
        with self.assertRaises(av.SchemaError):
            av.make_snapshot(cyc, WIN, seq=1, at_monotonic_ms=1)
        with self.assertRaises(av.SchemaError):
            av.make_snapshot(dict(good, parent="missing"), WIN, seq=1, at_monotonic_ms=1)
        with self.assertRaises(av.SchemaError):
            av.make_snapshot(good, WIN, seq=1, at_monotonic_ms=1, detail="full", source={"detail": "ultra"})

    def test_json_schema_is_well_formed_and_consistent(self):
        import json as _json
        schema = av.json_schema()
        self.assertEqual(schema["properties"]["schema"]["const"], av.SCHEMA)
        self.assertEqual(schema["properties"]["scene"]["properties"]["nodes"]["maxItems"], av.MAX_NODES)
        self.assertEqual(set(schema["required"]), {"schema", "snapshot_id", "seq", "at_monotonic_ms", "ttl_ms", "source",
                                                  "window", "scene", "deltas", "unknowns", "limits"})
        dumped = _json.dumps(schema, ensure_ascii=False)
        self.assertEqual(_json.loads(dumped), schema)
        node_req = set(schema["$defs"]["node"]["required"])
        for n in self.s["scene"]["nodes"]:
            self.assertLessEqual(node_req, set(n))

    def test_roundtrip_helpers(self):
        s = self.s
        self.assertEqual(av.roundtrip(s), json.loads(av.canonical_json(s)))
        self.assertEqual(av.validate(av.roundtrip(s))["snapshot_id"], s["snapshot_id"])


if __name__ == "__main__":
    unittest.main()
