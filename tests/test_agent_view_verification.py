"""T-562 AV-4 independent reference oracle, synthetic fixtures only. No AV-0/AV-1 import or live UIA."""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import struct
import tempfile
import time
import unittest
import zlib

ROOT = Path(__file__).resolve().parent.parent
SAMPLE_PATH = ROOT / "docs" / "nexus" / "agent-view-sample.json"
SCHEMA = "herness.agent-view.v1"
EVIDENCE = {"observed", "inferred", "proved", "predicted", "unknown"}
DISPLAY = (1280, 720)


class TypedFailure(Exception):
    def __init__(self, code: str, *, unknown: str = ""):
        self.code, self.unknown = code, unknown
        super().__init__(code)

    def __str__(self):
        return self.code


class UiaFixture:
    """In-memory stand-in only; it cannot capture a real window."""
    def __init__(self):
        self.reads = 0

    def read(self, raw):
        self.reads += 1
        v = ReferenceView(f"fixture-{self.reads}", seq=self.reads, at_ms=1000 * self.reads)
        return v.make(raw, {"hwnd": 31001, "pid": 102, "title": "Synthetic fixture", "rect": [10, 20, 960, 640]})


class ReferenceView:
    """Fixture oracle for contract checks, not a shipped collector or AgentView implementation."""
    def __init__(self, uid: str, *, seq: int, at_ms: int, ttl_ms: int = 500):
        if type(seq) is not int or seq < 0 or type(at_ms) is not int or at_ms < 0 or type(ttl_ms) is not int or ttl_ms < 1:
            raise TypedFailure("SCHEMA_INVALID")
        self.uid, self.seq, self.at_ms, self.ttl_ms = uid, seq, at_ms, ttl_ms

    @staticmethod
    def canonical(value: object) -> str:
        return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)

    @staticmethod
    def node_key(node: dict) -> str:
        role = node.get("kind", node.get("role", "")).lower()
        return "|".join((str(node.get("automation_id", "")), role, ReferenceView.clean_name(node.get("name", "")), str(node.get("geometry_key", ""))))

    @staticmethod
    def clean_name(name: str) -> str:
        if not isinstance(name, str):
            raise TypedFailure("SCHEMA_INVALID")
        return " ".join(name.strip().split())

    @staticmethod
    def sensitive(node: dict, inherited: bool = False) -> bool:
        role = str(node.get("kind", node.get("role", ""))).casefold()
        flags = node.get("state", {})
        if not isinstance(flags, dict):
            raise TypedFailure("SCHEMA_INVALID")
        return inherited or bool(node.get("is_password") or flags.get("is_password")) or any(part in role.replace("_", "").replace("-", "") for part in ("password", "secret")) or ReferenceView.clean_name(node.get("name", "")).casefold() in {"password", "passphrase", "passcode"}

    @staticmethod
    def excluded(node: dict) -> bool:
        flags = node.get("state", {})
        return bool(flags.get("offscreen", node.get("offscreen", False)) or flags.get("hidden", node.get("hidden", False)) or node.get("hidden", False) or node.get("is_hidden", False) or not flags.get("enabled", node.get("visible", True)))

    @classmethod
    def check_safe_node(cls, node: dict) -> None:
        if not isinstance(node, dict) or not isinstance(node.get("name"), str) or not isinstance(node.get("kind"), str):
            raise TypedFailure("SCHEMA_INVALID")
        if {"value", "is_password", "secret", "credential", "password"} & node.keys():
            raise TypedFailure("SCHEMA_INVALID")
        state = node.get("state", {})
        if not isinstance(state, dict) or cls.sensitive(node) or state.get("offscreen") or state.get("hidden"):
            raise TypedFailure("SCHEMA_INVALID")
        for key in ("id", "parent", "bounds", "actions", "evidence_class", "confidence", "source_layer", "provenance"):
            if key not in node:
                raise TypedFailure("SCHEMA_INVALID")
        if not isinstance(node["id"], str) or not node["id"] or not isinstance(node["bounds"], list) or len(node["bounds"]) != 4 or any(type(x) is not int for x in node["bounds"]):
            raise TypedFailure("SCHEMA_INVALID")
        if node["evidence_class"] not in EVIDENCE or type(node["confidence"]) not in (int, float) or not 0 <= node["confidence"] <= 1:
            raise TypedFailure("SCHEMA_INVALID")
        if node["evidence_class"] == "inferred" and not node["confidence"] < 1:
            raise TypedFailure("SCHEMA_INVALID")
        if node["evidence_class"] == "proved" and not node["provenance"].get("proof"):
            raise TypedFailure("SCHEMA_INVALID")
        if node["evidence_class"] == "unknown" and node["confidence"] != 0:
            raise TypedFailure("SCHEMA_INVALID")

    @classmethod
    def validate(cls, obj: object) -> None:
        if not isinstance(obj, dict) or obj.get("schema") != SCHEMA:
            raise TypedFailure("SCHEMA_INVALID")
        for key in ("snapshot_id", "seq", "at_monotonic_ms", "ttl_ms", "source", "window", "scene", "deltas", "unknowns", "limits"):
            if key not in obj:
                raise TypedFailure("SCHEMA_INVALID")
        if any(type(obj[k]) is not int or obj[k] < 0 for k in ("seq", "at_monotonic_ms")) or type(obj["ttl_ms"]) is not int or obj["ttl_ms"] <= 0:
            raise TypedFailure("SCHEMA_INVALID")
        source = obj["source"]
        if not isinstance(source, dict) or not all(type(source.get(k)) is bool for k in ("uia", "grid", "ocr")) or source.get("detail") not in {"auto", "full", "minimal"}:
            raise TypedFailure("SCHEMA_INVALID")
        scene = obj["scene"]
        if not isinstance(scene, dict) or set(scene) != {"nodes", "roots"} or not isinstance(scene["nodes"], list) or not isinstance(scene["roots"], list):
            raise TypedFailure("SCHEMA_INVALID")
        nodes = scene["nodes"]
        for n in nodes:
            cls.check_safe_node(n)
        by_id = {n["id"]: n for n in nodes}
        if len(nodes) != len(by_id):
            raise TypedFailure("SCHEMA_INVALID")
        if not isinstance(scene["roots"], list) or len(by_id) != len(nodes) or len(scene["roots"]) != len(set(scene["roots"])) or any(r not in by_id for r in scene["roots"]):
            raise TypedFailure("SCHEMA_INVALID")
        for n in nodes:
            if (n["parent"] is None) != (n["id"] in scene["roots"]) or (n["parent"] is not None and (n["parent"] == n["id"] or n["parent"] not in by_id)):
                raise TypedFailure("SCHEMA_INVALID")
            ancestors = set()
            cur = n
            while cur["parent"] is not None:
                if cur["id"] in ancestors:
                    raise TypedFailure("SCHEMA_INVALID")
                ancestors.add(cur["id"]); cur = by_id[cur["parent"]]
        # The scene hash is one independent fixture domain, not a prescribed AV-0 implementation.
        hashed = {"window": obj["window"], "nodes": nodes, "roots": scene["roots"], "source": {k: source[k] for k in ("uia", "grid", "ocr")}}
        if obj.get("sample_meta") is None and obj["snapshot_id"] != "av-" + hashlib.sha256(cls.canonical(hashed).encode("utf-8")).hexdigest()[:12]:
            raise TypedFailure("SCHEMA_INVALID")
        limits = obj["limits"]
        if not isinstance(limits, dict) or limits.get("hit") or type(limits.get("max_nodes")) is not int or not 0 < limits["max_nodes"] <= 500 or type(limits.get("max_bytes")) is not int or not 0 < limits["max_bytes"] <= 65536:
            raise TypedFailure("LIMIT_REACHED")
        if len(nodes) > limits["max_nodes"] or len(cls.canonical(obj).encode("utf-8")) > limits["max_bytes"]:
            raise TypedFailure("LIMIT_REACHED")
        for d in obj["deltas"]:
            if not isinstance(d, dict) or d.get("type") not in {"appeared", "gone", "moved", "value_changed", "focus", "enabled_changed", "reparented"} or d.get("node_id") not in by_id or d.get("evidence_class") not in EVIDENCE or type(d.get("seq")) is not int or type(d.get("at")) is not int:
                raise TypedFailure("SCHEMA_INVALID")
            if not {"before", "after"} <= d.keys() or d["type"] == "value_changed" and any(isinstance(d[k], str) and d[k] for k in ("before", "after")):
                raise TypedFailure("SCHEMA_INVALID")
        if not isinstance(obj["unknowns"], list) or any(not isinstance(u, dict) or u.get("evidence_class") != "unknown" or not u.get("what") or not u.get("node_or_area") for u in obj["unknowns"]):
            raise TypedFailure("SCHEMA_INVALID")
        flags = obj.get("verification")
        if flags is not None and (not isinstance(flags, dict) or type(flags.get("stale")) is not bool):
            raise TypedFailure("SCHEMA_INVALID")

    def project(self, raw: list, window: dict) -> list[dict]:
        rect = window.get("rect")
        if not isinstance(rect, list) or len(rect) != 4 or any(type(x) is not int or x < 0 for x in rect):
            raise TypedFailure("SCHEMA_INVALID")
        if 0 in rect[2:]:
            raise TypedFailure("WINDOW_NOT_FOUND", unknown="0x0 window is not a usable observation.")
        if not isinstance(raw, list):
            raise TypedFailure("UIA_UNAVAILABLE", unknown="UIA provider has no result; do not fabricate nodes.")
        root = {**window, "kind": "Window", "automation_id": f"root:{window['hwnd']}:{window['pid']}", "bounds": rect,
                "state": {"enabled": True, "offscreen": False}, "children": raw}
        # Each child ID is allocated even if it is dropped. No raw sensitive or hidden entry is copied to output.
        selected = []
        def visit(entry, chain, parent, inherited_hidden=False, inherited_password=False):
            if not isinstance(entry, dict) or not isinstance(entry.get("children", []), list):
                raise TypedFailure("SCHEMA_INVALID")
            hidden = inherited_hidden or self.excluded(entry)
            password = self.sensitive(entry, inherited_password)
            if not hidden and not password:
                # The fixture treats absent raw value as empty input; an explicit null is still unknown,
                # and public diagnostics are derived only from a nonempty nonsecret observation.
                if entry.get("kind", entry.get("role")) in {"Edit", "text_field"} and "value" not in entry:
                    raise TypedFailure("SCHEMA_INVALID")
                if isinstance(entry.get("value"), bool):
                    raise TypedFailure("SCHEMA_INVALID")
                item = self.node(entry, self.node_digest(chain), parent)
                if entry.get("kind", entry.get("role")) in {"Edit", "text_field"} and not item.get("value_present"):
                    # Empty editable control is not evidence of text, but keep its public name in this fixture. No value/presence claim.
                    pass
                node_id_for_parent = item["id"]
                selected.append((item, chain))
            for child in entry.get("children", []):
                if not hidden and not password:
                    current = self.node_digest((self.uid, chain, self.node_key(child)))
                    child_parent = parent if parent is not None else node_id_for_parent
                else:
                    child_parent = parent
                visit(child, (*chain, self.node_digest((self.uid, chain, self.node_key(child)))), child_parent, hidden, password)
        for top in raw:
            visit(top, (), None)
        ids = {n["id"] for n, _ in selected}
        if any(n["parent"] is not None and n["parent"] not in ids for n, _ in selected):
            raise TypedFailure("SCHEMA_INVALID")
        return sorted((n for n, _ in selected), key=lambda n: n["id"])

    def node_digest(self, chain: tuple[int, ...]) -> str:
        return "n" + hashlib.sha256((self.uid + "|" + repr(chain)).encode("utf-8")).hexdigest()[:16]

    def node(self, entry: dict, nid: str, parent: str | None) -> dict:
        # No raw values are copied. Validate raw safety without re-checking unfiltered role/value keys as output fields.
        if not isinstance(self.clean_name(entry.get("name", "")), str) or not isinstance(entry.get("kind", entry.get("role", "")), str):
            raise TypedFailure("SCHEMA_INVALID")
        if not isinstance(entry.get("bounds"), list) or len(entry["bounds"]) != 4 or any(type(x) is not int or x < 0 for x in entry["bounds"]):
            raise TypedFailure("SCHEMA_INVALID")
        node = {"id": nid, "parent": parent, "kind": entry.get("kind", entry.get("role", "")), "name": self.clean_name(entry.get("name", "")),
                "bounds": list(entry.get("bounds", [])), "state": {k: v for k, v in entry.get("state", {}).items() if k in {"enabled", "offscreen", "has_keyboard_focus", "selected", "expanded"}},
                "actions": sorted(set(entry.get("actions", []))), "evidence_class": entry.get("evidence_class", "observed"), "confidence": entry.get("confidence", 1.0), "source_layer": "uia", "provenance": entry.get("provenance", {"scan": self.uid})}
        if bool(entry.get("value_public", False)) or isinstance(entry.get("value"), str) and len(entry["value"]) > 0:
            node["value_present"] = True
        self.check_safe_node(node)
        return node

    def snapshot(self, raw: list | None, window: dict, previous: dict | None = None) -> dict:
        if raw is None:
            if previous is None or previous["window"]["hwnd"] != window["hwnd"] or previous["window"]["pid"] != window["pid"]:
                raise TypedFailure("UIA_UNAVAILABLE", unknown="No current tree; no previous eligible observation for this window.")
            nodes = deepcopy(previous["scene"]["nodes"])
            roots = [n["id"] for n in nodes if n["parent"] is None]
            snap = deepcopy(previous)
            snap.update(seq=self.seq, at_monotonic_ms=self.at_ms, ttl_ms=self.ttl_ms, source={"uia": False, "grid": False, "ocr": False, "detail": "auto"}, scene={"nodes": nodes, "roots": roots})
            snap["unknowns"] = [{"node_or_area": f"window[{window['hwnd']}]", "what": "UIA unavailable; retained last known projection", "evidence_class": "unknown", "suggested_probe": "retry authorized UIA read"}]
            snap["verification"] = {"stale": True, "previous_snapshot_id": previous["snapshot_id"], "previous_at_ms": previous["at_monotonic_ms"]}
        else:
            nodes = self.project(raw, window)
            roots = [n["id"] for n in nodes if n["parent"] is None]
            source = {"uia": True, "grid": False, "ocr": False, "detail": "auto"}
            hashed = {"window": window, "nodes": nodes, "roots": roots, "source": {k: source[k] for k in ("uia", "grid", "ocr")}}
            snap = {"schema": SCHEMA, "snapshot_id": "av-" + hashlib.sha256(self.canonical(hashed).encode("utf-8")).hexdigest()[:12], "seq": self.seq, "at_monotonic_ms": self.at_ms, "ttl_ms": self.ttl_ms,
                    "source": source, "window": deepcopy(window), "scene": {"nodes": nodes, "roots": roots}, "deltas": [],
                    "unknowns": [], "limits": {"max_nodes": 500, "max_bytes": 65536, "hit": False}, "verification": {"stale": False}}
        self.validate(snap)
        return snap

    def is_stale(self, now_ms: int) -> bool:
        return type(now_ms) is not int or now_ms < self.at_ms or now_ms >= self.at_ms + self.ttl_ms


def changed(before: dict, after: dict, *, unavailable: bool = False) -> tuple[dict, list[tuple[str, str, str]]]:
    """Independent transitions; second result matches historical names to stable IDs by ID only."""
    ReferenceView.validate(before); ReferenceView.validate(after)
    a, b = before["window"], after["window"]
    if (a["hwnd"], a["pid"]) != (b["hwnd"], b["pid"]):
        raise TypedFailure("WINDOW_NOT_FOUND")
    if after["seq"] <= before["seq"] or after["at_monotonic_ms"] < before["at_monotonic_ms"]:
        return {"deltas": [], "stale": True, "reason": "Out-of-order observation cannot be applied fresh."}, []
    if unavailable or not after["source"]["uia"] or after.get("verification", {}).get("stale", False):
        return {"deltas": [], "stale": True, "reason": "No UIA observation: prior state preserved as stale; not disappearance."}, []
    old = {n["id"]: n for n in before["scene"]["nodes"]}; new = {n["id"]: n for n in after["scene"]["nodes"]}
    events, gone_names = [], []
    def emit(t, nid, a=None, b=None):
        events.append({"seq": after["seq"], "at": after["at_monotonic_ms"], "type": t, "node_id": nid, "before": a, "after": b, "evidence_class": "observed"})
    for nid in old.keys() - new.keys():
        emit("gone", nid, {"name": old[nid]["name"]})
        gone_names.append((old[nid]["name"], old[nid]["parent"] or "", nid))
    for nid in new.keys() - old.keys(): emit("appeared", nid, None, {"name": new[nid]["name"]})
    for nid in old.keys() & new.keys():
        x, y = old[nid], new[nid]
        for field, name in (("bounds", "moved"), ("value_present", "value_changed")):
            if x.get(field) != y.get(field): emit(name, nid, x.get(field), y.get(field))
        for field, name in (("enabled", "enabled_changed"), ("has_keyboard_focus", "focus")):
            if x["state"].get(field) != y["state"].get(field): emit(name, nid, x["state"].get(field), y["state"].get(field))
    return {"deltas": events, "stale": False}, gone_names


def transition(*args, **kwargs):
    return changed(*args, **kwargs)[0]


def rgb_frame(width: int = DISPLAY[0], height: int = DISPLAY[1]):
    """Deterministic RGB 8-bit synthetic window (not captured or inspected)."""
    ink, panel, rule, accent = [43, 51, 68], [231, 237, 244], [195, 207, 222], [54, 119, 182]
    for y in range(height):
        line = bytearray(panel * width)
        if y < 24 or y >= height - 24:
            row = bytearray(ink * width)
        else:
            row = line
            row[24*3:(width-24)*3] = bytes(panel) * (width-48)
            if 52 <= y < 82: row[48*3:(width-48)*3] = bytes([196, 214, 232]) * (width-96)
            if 40 <= y < 56:
                for x in range(64, width-130, 91):
                    row[x*3:(x+29)*3] = bytes(ink) * 29
            if y % 34 < 4 and 126 <= y < height-112: row[76*3:(width-76)*3] = bytes(rule) * (width-152)
            if 106 <= y < 132:
                for x in (104, 660): row[x*3+18:(x+152)*3+18] = bytes(accent) * 134
            if y % 16 < 3:
                for x in range(108, width-140, 131):
                    row[x*3:(x+47)*3] = bytes(ink) * 47
        yield bytes(row)


def make_png(width: int = DISPLAY[0], height: int = DISPLAY[1]) -> tuple[bytes, int]:
    def chunk(tag: bytes, body: bytes) -> bytes:
        return struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body) & 0xffffffff)
    raw = b"".join(b"\0" + line for line in rgb_frame(width, height))
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    data += chunk(b"IDAT", zlib.compress(raw, level=6)) + chunk(b"IEND", b"")
    return data, len(raw)


class AgentViewVerification(unittest.TestCase):
    """Independent in-test reference: PASS here means protocol checks, not author-product verification."""
    def setUp(self):
        self.uid = "av-oracle-0001"
        self.window = {"hwnd": 24101, "pid": 2345, "title": "Synthetic verification window", "rect": [40, 40, 1024, 620]}
        self.v = ReferenceView(self.uid, seq=21, at_ms=1000)
        self.raw = [self.item("Synthetic document", "Window", bounds=[40, 40, 1024, 620], children=[self.button("Save"), self.field("Name")])]
        self.prev = self.v.snapshot(self.raw, self.window)
        self.by_name = {n["name"]: n["id"] for n in self.prev["scene"]["nodes"]}
        self.secrets = ("SYNTHETIC_PASSWORD_SENTINEL_T562", "SYNTHETIC_NESTED_VALUE_T562", "SYNTHETIC_OFFSCREEN_VALUE_T562", "SYNTHETIC_GRANDCHILD_T562")

    def item(self, name, role="Text", *, bounds=None, value=None, **kw):
        return {"name": name, "role": role, "bounds": bounds or [70, 84, 140, 24], "state": {"enabled": True, "offscreen": False, "has_keyboard_focus": False}, "value": value, "children": [], "automation_id": "synthetic:" + name, **kw}

    def button(self, name):
        return self.item(name, "Button", actions=["Invoke"], bounds=[110, 400, 100, 30])

    def field(self, name):
        return self.item(name, "Edit", value="Synthetic text", actions=["ValuePattern.SetValue"])

    def test_sample_is_explicit_synthetic_schema_with_two_windows_twenty_nodes_three_deltas_one_unknown(self):
        raw = SAMPLE_PATH.read_text(encoding="utf-8"); s = json.loads(raw)
        s_copy = deepcopy(s); s_copy.pop("sample_meta"); s_copy.pop("windows"); s_copy.pop("status"); s_copy.pop("source")["synthetic_fixture"]
        ReferenceView.validate(s_copy)
        self.assertEqual(raw.encode("utf-8"), ReferenceView.canonical(s).encode("utf-8"))
        self.assertEqual((len(s["scene"]["nodes"]), len(s["deltas"]), len(s["unknowns"])), (20, 3, 1))
        self.assertTrue(s["source"]["synthetic_fixture"] and s["sample_meta"]["mock_verification"])
        self.assertEqual({d["type"] for d in s["deltas"]}, {"moved", "focus", "enabled_changed"})
        self.assertEqual((s["window"]["hwnd"], s["windows"][0]["window"]["hwnd"]), (40701, 40702))
        self.assertTrue(s["windows"][0]["active"])
        self.assertEqual(s["windows"][0]["roots"], [])
        self.assertEqual(len(raw.encode("utf-8")), len(ReferenceView.canonical(s).encode("utf-8")))

    def test_canonical_size_time_independent_reordered_sibling_determinism_and_no_spurious_delta(self):
        rev = deepcopy(self.raw); rev[0]["children"].reverse()
        later = ReferenceView(self.uid, seq=22, at_ms=1250).snapshot(rev, self.window)
        self.assertEqual(later["snapshot_id"], self.prev["snapshot_id"])
        self.assertNotEqual(later["seq"], self.prev["seq"]); self.assertNotEqual(later["at_monotonic_ms"], self.prev["at_monotonic_ms"])
        payload = ReferenceView.canonical(self.prev)
        self.assertEqual(payload, ReferenceView.canonical(json.loads(payload)))
        self.assertEqual(len(payload.encode("utf-8")), len(ReferenceView.canonical(later).encode("utf-8")))
        self.assertLess(len(payload.encode("utf-8")), 16384)  # canonical in-memory snapshot; not transport envelope
        self.assertEqual(transition(self.prev, later)["deltas"], [])
        self.assertEqual([n["id"] for n in self.prev["scene"]["nodes"]], sorted(n["id"] for n in self.prev["scene"]["nodes"]))
        self.assertEqual([n["id"] for n in self.prev["scene"]["nodes"]], sorted(self.by_name.values()))

    def test_password_hidden_nested_and_empty_fields_never_leak_or_reparent_normally(self):
        password_s, masked_s, hidden_s, nested_s = self.secrets
        ps = self.item("password", "Edit", value=password_s, state={"enabled": True, "offscreen": False, "is_password": True})
        role_mask = self.item("Synthetic secret field", "PasswordField", value=masked_s)
        nested = self.item("Hidden child", "Edit", value=nested_s, state={"enabled": True, "offscreen": False})
        hidden = self.item("Hidden group", "Pane", value=hidden_s, state={"enabled": True, "offscreen": True}, children=[nested])
        empty = self.item("Empty field", "Edit", value="")
        sentinel = self.item("No keyboard focus", "Pane", children=[ps, role_mask, hidden, empty])
        raw = deepcopy(self.raw); raw[0]["children"].append(sentinel)
        snap = self.v.snapshot(raw, self.window)
        wire = ReferenceView.canonical(snap) + ReferenceView.canonical(snap["unknowns"])
        for value in self.secrets: self.assertNotIn(value, wire)
        self.assertNotIn("Empty field", {n["name"] for n in snap["scene"]["nodes"] if "value_present" in n}); self.assertNotIn('"Hidden group"', wire); self.assertNotIn('"Hidden child"', wire); self.assertNotIn("StandardPasswordSentinel", wire)
        self.assertTrue(all("automation_id" not in n for n in snap["scene"]["nodes"]))
        self.assertTrue(all("value" not in n and "role" not in n for n in snap["scene"]["nodes"]))
        self.assertEqual({n["kind"] for n in snap["scene"]["nodes"]}, {"Window", "Button", "Edit", "Pane"})
        self.assertEqual({n["id"] for n in snap["scene"]["nodes"] if n["name"] in {"Name", "Synthetic document"}}, {self.by_name["Name"], self.by_name["Synthetic document"]})
        # Password and hidden nodes were never in the prior scene: their filtering is not a transition to a lie.
        self.assertEqual({d["type"] for d in transition(self.prev, snap)["deltas"]}, {"appeared"})
        self.assertTrue(all("is_password" not in n["state"] for n in snap["scene"]["nodes"]))
        for poison in ({"value": password_s}, {"is_password": True}, {"state": {"offscreen": True}}):
            bad = deepcopy(self.prev); bad["scene"]["nodes"][0].update(poison)
            with self.assertRaises(TypedFailure): ReferenceView.validate(bad)
            with self.assertRaises(TypedFailure): transition(self.prev, bad)
        self.assertEqual(len(self.prev["scene"]["nodes"]), 4)

    def test_empty_nonpassword_no_value_presence_in_serialization(self):
        raw = deepcopy(self.raw); raw[0]["children"].extend([self.item("Empty edit", "Edit", value=""), self.item("Nonempty edit", "Edit", value="synthetic sample")])
        snap = self.v.snapshot(raw, self.window)
        nodes = {n["name"]: n for n in snap["scene"]["nodes"]}
        self.assertNotIn("value_present", nodes["Empty edit"]); self.assertTrue(nodes["Nonempty edit"]["value_present"])
        self.assertNotIn("synthetic sample", ReferenceView.canonical(snap))

    def test_removed_node_without_event_produces_gone_not_silent(self):
        modified = deepcopy(self.raw); modified[0]["children"] = [c for c in modified[0]["children"] if c["name"] != "Save"]
        after = self.v.snapshot(modified, self.window)
        self.assertEqual(after["deltas"], [])
        diff = transition(self.prev, after)
        self.assertEqual([(d["type"], d["node_id"]) for d in diff["deltas"]], [("gone", self.by_name["Save"])])
        self.assertFalse(diff["stale"])
        self.assertEqual(transition(self.prev, self.prev)["deltas"], [])

    def test_hidden_change_is_not_a_gone_event_however_new_scene_hash_changes(self):
        raw = deepcopy(self.raw); raw[0]["children"].append(self.item("Visible popup", "Pane", value="Synthetic only"))
        first = self.v.snapshot(raw, self.window)
        raw[0]["children"][-1]["state"]["offscreen"] = True
        second = self.v.snapshot(raw, self.window)
        self.assertNotEqual(first["snapshot_id"], second["snapshot_id"])
        self.assertNotIn('"Visible popup"', ReferenceView.canonical(second))
        self.assertEqual(transition(first, second)["deltas"], [])

    def test_ttl_boundary_plus_failure_cache_preserves_history_with_no_gone(self):
        self.assertFalse(self.v.is_stale(1000)); self.assertFalse(self.v.is_stale(1499))
        self.assertTrue(self.v.is_stale(1500)); self.assertTrue(self.v.is_stale(1700)); self.assertTrue(self.v.is_stale(999))
        last = self.prev
        for step in range(6):
            provider = ReferenceView(self.uid, seq=22 + step, at_ms=1700 + 100 * step)
            with self.assertRaises(TypedFailure) as ctx:
                provider.snapshot(None, self.window)
            self.assertEqual(ctx.exception.code, "UIA_UNAVAILABLE")
            fresh = provider.snapshot(None, self.window, previous=self.prev)
            self.assertTrue(fresh["verification"]["stale"]); self.assertFalse(fresh["source"]["uia"])
            self.assertEqual([(n["id"], n["name"], n["value_present"]) for n in fresh["scene"]["nodes"]],
                             [(n["id"], n["name"], n["value_present"]) for n in self.prev["scene"]["nodes"]])
            self.assertEqual(transition(last, fresh)["deltas"], [])
            self.assertTrue(transition(last, fresh)["stale"])
            self.assertTrue(provider.is_stale(fresh["at_monotonic_ms"]))
            last = fresh
        self.assertTrue(self.prev["verification"]["stale"] is False)
        self.assertTrue(self.v.is_stale(1500) and not self.v.is_stale(1499))

    def test_unavailable_new_window_is_typed_not_an_invented_empty_scene(self):
        provider = ReferenceView(self.uid, seq=22, at_ms=1100)
        with self.assertRaises(TypedFailure) as ctx:
            provider.snapshot(None, self.window)
        self.assertEqual(ctx.exception.code, "UIA_UNAVAILABLE")
        with self.assertRaises(TypedFailure) as ctx:
            provider.snapshot(None, dict(self.window, hwnd=24102), previous=self.prev)
        self.assertEqual(ctx.exception.code, "UIA_UNAVAILABLE")
        fixture = UiaFixture()
        self.assertEqual(len(fixture.read(self.raw)["scene"]["nodes"]), 4)
        self.assertEqual(fixture.reads, 1)

    def test_empty_tree_and_missing_bounds_do_not_make_fabricated_nodes(self):
        with self.assertRaises(TypedFailure) as ctx:
            self.v.snapshot([], self.window)
        self.assertEqual(ctx.exception.code, "UIA_UNAVAILABLE")
        only_unknown = self.v.snapshot([self.item("Unknown box", "Pane", evidence_class="unknown", confidence=0.0)], self.window)
        # This fixture caller explicitly supplied UNKNOWN. Collection of a blank provider cannot infer one.
        self.assertEqual(only_unknown["scene"]["nodes"][0]["evidence_class"], "unknown")
        with self.assertRaises(TypedFailure):
            ReferenceView.validate({**only_unknown, "source": only_unknown["source"], "schema": "wrong"})

    def test_untrusted_unknown_prediction_inferred_and_proved_never_promoted(self):
        raw = deepcopy(self.raw); raw[0]["children"].append(self.item("Probable action", evidence_class="inferred", confidence=1.0))
        with self.assertRaises(TypedFailure): self.v.snapshot(raw, self.window)
        raw[0]["children"][-1]["confidence"] = 0.7
        v = self.v.snapshot(raw, self.window)
        node = next(n for n in v["scene"]["nodes"] if n["name"] == "Probable action")
        self.assertEqual(node["evidence_class"], "inferred")
        with self.assertRaises(TypedFailure):
            ReferenceView.validate({**v, "scene": {"nodes": [dict(n, evidence_class="proved") if n["id"] == node["id"] else n for n in v["scene"]["nodes"]], "roots": v["scene"]["roots"]}})
        raw[0]["children"][-1].update(evidence_class="proved", confidence=1.0)
        with self.assertRaises(TypedFailure): self.v.snapshot(raw, self.window)
        proven = deepcopy(self.prev); n = proven["scene"]["nodes"][0]; n.update(evidence_class="proved", provenance={"proof": "synthetic proof file digest only"})
        ReferenceView.validate(proven)
        unproven = deepcopy(proven); unproven["scene"]["nodes"][0]["provenance"] = {}
        with self.assertRaises(TypedFailure): ReferenceView.validate(unproven)
        asserted = deepcopy(self.prev); asserted["scene"]["nodes"][0]["evidence_class"] = "unknown"
        with self.assertRaises(TypedFailure): ReferenceView.validate(asserted)

    def test_0x0_and_inverted_windows_fail_without_fabricated_scenes(self):
        for rect in ([0, 0, 0, 0], [400, 320, 0, 0], [60, 60, 0, 500], [60, 60, 500, 0]):
            with self.subTest(rect=rect), self.assertRaises(TypedFailure) as ctx:
                self.v.snapshot(self.raw, dict(self.window, rect=rect))
            self.assertEqual(ctx.exception.code, "WINDOW_NOT_FOUND")
        for rect in ([-1, 0, 10, 10], [0, 0, -1, 100], [1, 2, 3], [0, 0, 10, True]):
            with self.subTest(rect=rect), self.assertRaises(TypedFailure) as ctx:
                self.v.snapshot(self.raw, dict(self.window, rect=rect))
            self.assertEqual(ctx.exception.code, "SCHEMA_INVALID")

    def test_three_observable_scene_transitions_and_reordered_observation_type_error(self):
        raw = deepcopy(self.raw); raw[0]["children"][1]["bounds"] = [130, 400, 100, 30]
        next_v = ReferenceView(self.uid, seq=22, at_ms=1200).snapshot(raw, self.window)
        types = {d["type"] for d in transition(self.prev, next_v)["deltas"]}
        self.assertEqual(types, {"moved"})
        old_seq = transition(next_v, self.prev)
        self.assertEqual((old_seq["deltas"], old_seq["stale"]), ([], True))
        raw[0]["children"][1]["state"]["enabled"] = False
        next_v = ReferenceView(self.uid, seq=24, at_ms=1300).snapshot(raw, self.window)
        self.assertEqual({d["type"] for d in transition(self.prev, next_v)["deltas"]}, {"moved", "enabled_changed"})
        with self.assertRaises(TypedFailure): transition(next_v, self.prev)

    def test_explicit_twenty_pair_staircase_all_gone_counts_without_silence(self):
        counts, change_rows = Counter(), []
        for i in range(32):
            raw = deepcopy(self.raw)
            remove = [n["name"] for n in raw[0]["children"][: len(raw[0]["children"]) - 1]] if i in {19, 31} else []
            removed_ids = [self.by_name[name] for name in remove]
            raw[0]["children"] = [c for c in raw[0]["children"] if c["name"] not in remove]
            after = ReferenceView(self.uid, seq=22 + i, at_ms=1100 + i).snapshot(raw, self.window)
            row = transition(self.prev, after)
            if row["deltas"]:
                change_rows.append(row)
                counts.update(d["type"] for d in row["deltas"])
            for nid in removed_ids: self.assertIn(nid, {d["node_id"] for d in row["deltas"] if d["type"] == "gone"})
        self.assertEqual(len(change_rows), 2); self.assertEqual(counts, Counter({"gone": 2}))
        self.assertEqual(len(self.raw[0]["children"]), 2)

    def test_png_1280_720_real_deflate_bytes_and_crcs_with_temp_write(self):
        png, raw = make_png()
        self.assertEqual((len(raw), DISPLAY), (1280 * 720 * 3, DISPLAY))
        self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
        at = 8; ids = []; bodies = {}
        while at < len(png):
            length = int.from_bytes(png[at:at+4], "big"); tag = png[at+4:at+8]; body = png[at+8:at+8+length]
            self.assertEqual(int.from_bytes(png[at+8+length:at+12+length], "big"), zlib.crc32(tag + body) & 0xffffffff)
            ids.append(tag); bodies.setdefault(tag, []).append(body); at += 12 + length
        self.assertEqual((ids[0], ids[-1], at, ids.count(b"IDAT")), (b"IHDR", b"IEND", len(png), 1))
        w, h, depth, color, compression, filter_method, interlace = struct.unpack(">IIBBBBB", bodies[b"IHDR"][0])
        self.assertEqual((w, h, depth, color, compression, filter_method, interlace), (1280, 720, 8, 2, 0, 0, 0))
        scan = zlib.decompress(bodies[b"IDAT"][0])
        self.assertEqual(len(scan), 720 * (1 + 3 * 1280))
        self.assertTrue(all(scan[y * (1 + 3 * 1280)] == 0 for y in range(720)))
        self.assertEqual(b"".join(scan[y*(1+3*1280)+1:(y+1)*(1+3*1280)] for y in range(720)), raw)
        with tempfile.TemporaryDirectory(prefix="t562-png-") as td:
            path = Path(td) / "synthetic-1280x720.png"; path.write_bytes(png)
            self.assertEqual(path.read_bytes(), png)

    def test_mock_latency_counts_construction_only_and_measurements_are_positive(self):
        for _ in range(3): self.v.snapshot(self.raw, self.window)
        elapsed = []
        for _ in range(7):
            t0 = time.perf_counter_ns()
            snap = self.v.snapshot(self.raw, self.window)
            after = ReferenceView.canonical(snap)
            t1 = time.perf_counter_ns()
            elapsed.append((t1 - t0) / 1_000_000)
            self.assertEqual(ReferenceView.canonical(json.loads(after)), after)
        self.assertEqual(len(elapsed), 7); self.assertTrue(all(t > 0 for t in elapsed))


if __name__ == "__main__":
    unittest.main()
