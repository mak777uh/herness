"""T-560 AGENT-VIEW AV-0: pure-stdlib ``herness.agent-view.v1`` snapshot model.

S0 design-only helper: NO Win32, no network, no runtime wiring, no clicks or
keyboard.  It turns a caller-supplied raw accessibility tree (dict) into a
canonical, delta-updatable, TTL-stamped snapshot for an agent, validates the
envelope, emits canonical JSON, computes typed differences and serves read-only
queries.  The Windows collector (AV-1) is a separate module.

Canonical rules (see docs/nexus/AGENT-VIEW-R0.md):
  * nodes are sorted by id; ids are stable path hashes ``n<hex12>`` derived only
    from the path of (kind, automation_id-or-name, occurrence index), never from
    geometry or time, so a moved node keeps its id and a same-role same-name
    duplicate stays distinguishable.
  * ``canonical_json`` = sorted keys, compact separators, ensure_ascii=False.
  * ``snapshot_id`` = ``av-`` + first 12 hex of sha256 over the canonical body
    without ``snapshot_id``/``deltas`` (seq and at_monotonic_ms included, so an
    unchanged re-capture with a new seq/time is still a different snapshot id).
  * a node's ``evidence_class`` is ``unknown`` whenever its source layer cannot
    justify it (ocr/grid/vision never become ``observed``); ``unknown`` is never
    promoted to a fact by diff/query/explain.  Predictions are ``inferred``.
  * ``value_present`` is a boolean only: no raw values, no passwords, no
    secrets are stored in this slice.  A field marked ``is_password`` or of a
    password kind is forced to ``value_present=False``, ``actions=[]`` and
    never exposes a value.
  * TTL: ``is_stale(snapshot, now_monotonic_ms)`` is true when
    now >= at_monotonic_ms + ttl_ms; a stale snapshot's nodes/answers carry
    ``stale=True`` and are marked ``evidence_class="unknown"`` in query
    results; ``diff`` still emits deltas but tags them ``stale=True`` when the
    current snapshot is expired, and ``diff(..., cur=None)`` (unavailable)
    marks the result ``stale=True`` and never emits ``gone``.
"""
from __future__ import annotations

import copy
import hashlib
import json
from typing import Any, Iterable

SCHEMA = "herness.agent-view.v1"
ID_PREFIX = "av-"
NODE_ID_PREFIX = "n"

MAX_NODES = 500
MAX_BYTES = 65536
DEFAULT_TTL_MS = 1000

EVIDENCE_CLASSES = ("observed", "inferred", "proved", "predicted", "unknown")
SOURCE_LAYERS = ("uia", "grid", "ocr", "vision")
DETAILS = ("auto", "minimal", "full")
DELTA_TYPES = ("appeared", "gone", "moved", "value_changed", "focus", "enabled_changed", "reparented")
_KEY_FIELDS = ("schema", "snapshot_id", "seq", "at_monotonic_ms", "ttl_ms", "source", "window",
               "scene", "deltas", "unknowns", "limits")
_SOURCE_FLAGS = ("uia", "grid", "ocr", "vision")
_PASSWORD_KINDS = ("password", "password_field", "password_edit", "edit_password")

# Failure codes (typed; also mirrored in the CLI error envelope).
E_SCHEMA = "SCHEMA_INVALID"
E_LIMIT = "LIMIT_REACHED"
E_WINDOW = "WINDOW_NOT_FOUND"
E_UIA = "UIA_UNAVAILABLE"


class AgentViewError(ValueError):
    """Typed validation/limit error; ``code`` is a stable token."""

    def __init__(self, code: str, message: str, path: str = "") -> None:
        super().__init__(f"{code}: {message}" if message else code)
        self.code = code
        self.message = message
        self.path = path


class SchemaError(AgentViewError):
    """Envelope/node/snapshot violates herness.agent-view.v1."""

    def __init__(self, message: str, path: str = "") -> None:
        super().__init__(E_SCHEMA, message, path)


class LimitError(AgentViewError):
    """Snapshot exceeds node/byte limits (typ. LIMIT_REACHED)."""

    def __init__(self, message: str, code: str = "LIMIT_REACHED", path: str = "") -> None:
        super().__init__(code, message, path)


# ---------------------------------------------------------------------------
# canonical JSON / id helpers
# ---------------------------------------------------------------------------
def canonical_json(obj: Any) -> str:
    """Stable compact JSON (sorted keys) used for bodies, hashes and outputs."""
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def canon_text(value: object) -> str:
    """Normalise a label: Unicode NFKC, whitespace collapse, strip."""
    import unicodedata
    if not isinstance(value, str):
        return ""
    text = unicodedata.normalize("NFKC", value)
    return " ".join(text.split())


def node_id_for(path: list[tuple[str, str, int]]) -> str:
    """Deterministic node id from the ancestor chain of (kind, key, occurrence)."""
    payload = canonical_json(path).encode("utf-8")
    return NODE_ID_PREFIX + hashlib.sha256(payload).hexdigest()[:12]


def _sha12(obj: Any) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()[:12]


# ---------------------------------------------------------------------------
# Normalisation of raw tree nodes
# ---------------------------------------------------------------------------
_ACTION_ALIASES = {
    "invoke": "invoke", "toggle": "toggle", "selectionitem": "select", "selection": "select",
    "value": "value", "set_value": "set_value", "value.setvalue": "set_value",
    "expandcollapse": "expand_collapse", "expand_collapse": "expand_collapse",
    "select": "select", "scroll": "scroll", "invoke!": "invoke",
    "legacyiaccessible": None, "legacy_iaccessible": None,
}
_STATE_BOOL_KEYS = ("enabled", "offscreen", "focus", "has_focus", "selected", "checked", "expanded",
                    "password", "readonly", "modal")


def _normalise_actions(raw: object) -> list[str]:
    if raw is None:
        return []
    if isinstance(raw, str):
        raw = [raw]
    if not isinstance(raw, (list, tuple)):
        raise SchemaError("actions must be a list of pattern names")
    out: set[str] = set()
    for a in raw:
        if not isinstance(a, str):
            raise SchemaError("action names must be strings")
        key = canon_text(a).lower()
        mapped = _ACTION_ALIASES.get(key, None)
        if mapped is None:  # unknown or explicitly non-action pattern -> ignored, never invented
            continue
        out.add(mapped)
    return sorted(out)


def _normalise_state(raw: object, *, is_password: bool) -> dict[str, Any]:
    state: dict[str, Any] = {"enabled": True, "offscreen": False, "focus": False}
    if raw is not None and not isinstance(raw, dict):
        raise SchemaError("state must be an object")
    for k, v in (raw or {}).items():
        if k in _STATE_BOOL_KEYS:
            state["focus" if k == "has_focus" else k] = bool(v)
        elif k == "value_present":
            state["value_present"] = bool(v)  # seen but kept out of state; accepted for raw input
    if is_password:
        state["password"] = True
    return {k: state[k] for k in sorted(state)}


def _bounds(raw: object) -> list[int]:
    if not isinstance(raw, (list, tuple)) or len(raw) != 4 or any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in raw):
        raise SchemaError("bounds must be [x, y, w, h] numbers")
    x, y, w, h = (int(round(v)) for v in raw)
    return [x, y, max(0, w), max(0, h)]


def _evidence_for(layer: str, raw_class: object) -> str:
    """Evidence class a node may hold given its source layer (never upgraded beyond it).

    ``observed`` on a UIA node means "this element was present in the accessibility
    tree" (not that its label is true).  Non-UIA layers can only carry their own
    weaker classes: grid/vision are never better than ``inferred``/``predicted``,
    OCR may be ``observed`` (text was read) or weaker, never ``proved``.  An
    unknown or missing class on a non-UIA layer stays ``unknown``.
    """
    candidate = raw_class if isinstance(raw_class, str) and raw_class in EVIDENCE_CLASSES else None
    if layer == "uia":
        return candidate or "observed"
    if layer == "ocr":
        if candidate in ("observed", "inferred", "predicted", "unknown"):
            return candidate if candidate != "observed" else "observed"
        return "unknown"
    # grid / vision: geometry or vision heuristics; never observed/proved.
    if candidate in ("inferred", "predicted", "unknown"):
        return candidate
    if candidate == "observed":
        return "inferred"  # demote unsupported claim from a non-UIA source
    return "unknown" if layer == "vision" else "inferred"


def _confidence(layer: str, cls: str, raw: object) -> float:
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        c = float(raw)
    else:
        c = 1.0 if layer == "uia" and cls in ("observed", "proved") else 0.5
    c = max(0.0, min(1.0, c))
    if cls == "unknown":
        c = min(c, 0.0)
    if cls == "inferred":
        c = min(c, 0.99)  # an inference never claims certainty
    if cls == "predicted":
        c = min(c, 0.99)
    return round(c, 3)


def _walk(raw_tree: Any, max_nodes: int) -> list[dict]:
    """Flatten a raw tree into canonical node dicts.

    ``raw_tree`` may be a single node, a list of nodes, or {"nodes": [...]}.
    Nodes may carry nested ``children``.  A flat node may instead carry
    ``parent`` as a raw id (declared via ``raw_id`` on an earlier node) or as
    an earlier node's index.  Unsupported objects or unknown references raise
    SchemaError; more than ``max_nodes`` nodes raises LimitError.
    """
    if isinstance(raw_tree, dict) and isinstance(raw_tree.get("nodes"), list):
        nodes_in = raw_tree["nodes"]
    elif isinstance(raw_tree, dict):
        nodes_in = [raw_tree]
    elif isinstance(raw_tree, list):
        nodes_in = raw_tree
    else:
        raise SchemaError("raw_tree must be a node dict, list of nodes, or {'nodes': [...]}")
    expanded: list[tuple[dict, int | None]] = []
    seen_objs: set[int] = set()

    def visit(node: object, parent_pos: int | None) -> None:
        if not isinstance(node, dict):
            raise SchemaError("raw node must be an object")
        if id(node) in seen_objs:
            raise SchemaError("raw_tree contains a cycle or a shared object")
        seen_objs.add(id(node))
        item = {k: v for k, v in node.items() if k != "children"}
        expanded.append((item, parent_pos))
        my_index = len(expanded) - 1
        children = node.get("children")
        if children is not None:
            if not isinstance(children, (list, tuple)):
                raise SchemaError("children must be a list")
            for ch in children:
                visit(ch, my_index)

    for n in nodes_in:
        visit(n, None)
    if len(expanded) > max_nodes:
        raise LimitError(f"node count {len(expanded)} exceeds max_nodes {max_nodes}")
    raw_ids_to_pos: dict[str, int] = {}
    for idx, (item, _parent_pos) in enumerate(expanded):
        rid = item.get("raw_id")
        if isinstance(rid, str) and rid:
            if rid in raw_ids_to_pos:
                raise SchemaError(f"duplicate raw_id {rid!r}")
            raw_ids_to_pos[rid] = idx
    pos_to_id: dict[int, str] = {}
    paths: dict[int, list[tuple[str, str, int]]] = {}
    occurrences: dict[tuple[str, str, str, int], int] = {}
    nodes: list[dict] = []
    for idx, (item, parent_pos) in enumerate(expanded):
        parent_id: str | None = None
        parent_path: list[tuple[str, str, int]] = []
        if parent_pos is not None:
            parent_id = pos_to_id[parent_pos]
            parent_path = paths[parent_pos]
        else:
            pref = item.get("parent")
            if pref is None or pref == "":
                pass
            elif isinstance(pref, str):
                ppos = raw_ids_to_pos.get(pref)
                if ppos is None or ppos >= idx:
                    raise SchemaError(f"parent reference {pref!r} is unknown or not earlier in the tree")
                parent_id = pos_to_id[ppos]
                parent_path = paths[ppos]
            elif type(pref) is int:
                if pref < 0 or pref >= idx:
                    raise SchemaError("integer parent must reference an earlier node")
                parent_id = pos_to_id[pref]
                parent_path = paths[pref]
            else:
                raise SchemaError("parent must be a raw id, an earlier index or null")
        kind = canon_text(item.get("kind") or item.get("role") or "")
        if not kind:
            raise SchemaError("node kind/role is required")
        kind_key = kind.lower()
        state_raw = item.get("state")
        is_password = bool(item.get("is_password") or (isinstance(state_raw, dict) and state_raw.get("password"))
                           or kind_key in _PASSWORD_KINDS)
        name = "[password]" if is_password else canon_text(item.get("name", ""))
        auto_id = "" if is_password else canon_text(item.get("automation_id", ""))
        layer = canon_text(item.get("source_layer") or "").lower() or "uia"
        if layer not in SOURCE_LAYERS:
            raise SchemaError(f"unknown source_layer {layer!r}")
        discriminator = auto_id or name
        # occurrence index: per (resolved parent, kind, discriminator); flat roots are
        # distinguished by position so identical root nodes never collide.
        occ_key = (parent_id or "<root>", kind_key, discriminator, 0) if parent_id else ("<root>", kind_key, discriminator, idx)
        occ = occurrences.get(occ_key, 0)
        occurrences[occ_key] = occ + 1
        path = parent_path + [(kind_key, discriminator, occ + (idx if not parent_id else 0))]
        nid = node_id_for(path)
        if any(n["id"] == nid for n in nodes):
            raise SchemaError("node id collision in raw tree")
        paths[idx] = path
        pos_to_id[idx] = nid
        raw_cls = item.get("evidence_class")
        cls = _evidence_for(layer, raw_cls)
        state = _normalise_state(state_raw, is_password=is_password)
        offscreen = bool(state.get("offscreen", False))
        if offscreen and not bool(item.get("include_offscreen")):
            continue
        state.pop("value_present", None)
        actions = [] if is_password else _normalise_actions(item.get("actions"))
        if is_password:
            value_present = False
        else:
            value_present = bool(item.get("value_present") is True or bool(item.get("has_value"))
                                 or item.get("value") not in (None, ""))
        node: dict[str, Any] = {
            "id": nid, "parent": parent_id, "kind": kind_key, "name": name,
            "bounds": _bounds(item.get("bounds", [0, 0, 0, 0])),
            "state": state, "actions": actions, "value_present": value_present,
            "evidence_class": cls, "confidence": _confidence(layer, cls, item.get("confidence")),
            "source_layer": layer,
            "provenance": {"source_layer": layer, "source": canon_text(item.get("source", "")),
                           "path": [p[0] for p in path]},
        }
        if auto_id and not is_password:
            node["automation_id"] = auto_id
        if isinstance(item.get("class"), str) and item["class"]:
            node["class"] = canon_text(item["class"])
        nodes.append(node)
    return nodes


# ---------------------------------------------------------------------------
# Snapshot construction / validation
# ---------------------------------------------------------------------------
def make_snapshot(raw_tree: Any, window: dict | None, *, seq: int, at_monotonic_ms: int, ttl_ms: int | None = None,
                  detail: str = "auto", source: dict | None = None, unknowns: list | None = None,
                  deltas: list | None = None, limits: dict | None = None, max_nodes: int = MAX_NODES,
                  max_bytes: int = MAX_BYTES, stale: bool = False, generation: int | None = None) -> dict:
    """Build a canonical, validated snapshot from a synthetic raw tree (pure).

    ``window``: {"hwnd": int, "pid": int, "title": str, "rect": [x,y,w,h]}.
    ``source``: {"uia": bool, "grid": bool, "ocr": bool, "vision": bool(optional), "detail": str}.
    ``raw_tree`` may be a node, a list of nodes, or {"nodes": [...]}; nodes may be
    nested via ``children`` or flat with ``parent`` raw ids.  Raises SchemaError /
    LimitError on invalid input or when node/byte limits are exceeded.
    """
    if type(seq) is not int or seq < 0:
        raise SchemaError("seq must be a non-negative integer")
    if type(at_monotonic_ms) is not int or at_monotonic_ms < 0:
        raise SchemaError("at_monotonic_ms must be a non-negative integer")
    ttl = DEFAULT_TTL_MS if ttl_ms is None else ttl_ms
    if type(ttl) is not int or ttl <= 0:
        raise SchemaError("ttl_ms must be a positive integer")
    if detail not in DETAILS:
        raise SchemaError(f"detail must be one of {', '.join(DETAILS)}")
    if not isinstance(window, dict):
        raise SchemaError("window must be an object")
    w = {"hwnd": int(window.get("hwnd", 0)), "pid": int(window.get("pid", 0)),
         "title": canon_text(window.get("title", "")), "rect": _bounds(window.get("rect", [0, 0, 0, 0]))}
    if type(window.get("hwnd", 0)) is not int or type(window.get("pid", 0)) is not int:
        raise SchemaError("window hwnd/pid must be integers")
    src = {"uia": False, "grid": False, "ocr": False, "vision": False, "detail": detail}
    for k, v in (source or {}).items():
        if k not in src:
            raise SchemaError(f"unknown source key {k!r}")
        if k == "detail":
            if v not in DETAILS:
                raise SchemaError(f"detail must be one of {', '.join(DETAILS)}")
            src[k] = v
        else:
            src[k] = bool(v)
    nodes = _walk(raw_tree, max_nodes)
    nodes.sort(key=lambda n: n["id"])
    # roots: nodes whose parent is None (or parent not present)
    present = {n["id"] for n in nodes}
    roots = sorted(n["id"] for n in nodes if n["parent"] is None or n["parent"] not in present)
    for n in nodes:
        if n["parent"] is not None and n["parent"] not in present:
            n["parent"] = None  # parent was filtered out (e.g. offscreen); keep node as a root
    limits_out = {"max_nodes": max_nodes, "max_bytes": max_bytes, "hit": False}
    if isinstance(limits, dict):
        limits_out.update(limits)
    body: dict[str, Any] = {
        "schema": SCHEMA, "seq": seq, "at_monotonic_ms": at_monotonic_ms, "ttl_ms": ttl,
        "source": {k: src[k] for k in sorted(src)},
        "window": w,
        "scene": {"nodes": nodes, "roots": roots},
        "unknowns": _normalise_unknowns(unknowns),
    }
    if generation is not None:
        if type(generation) is not int or generation < 0:
            raise SchemaError("generation must be a non-negative integer")
        body["generation"] = generation
    sid = ID_PREFIX + _sha12(body)
    lim_hit = bool(isinstance(limits, dict) and limits.get("hit"))
    snap: dict[str, Any] = {"schema": SCHEMA, "snapshot_id": sid,
                            **{k: v for k, v in body.items() if k != "schema"},
                            "deltas": _normalise_deltas(deltas or [], default_seq=seq, default_at=at_monotonic_ms),
                            "limits": {"max_nodes": max_nodes, "max_bytes": max_bytes, "hit": lim_hit}}
    if stale:
        snap["stale"] = True
    size = len(canonical_json(snap).encode("utf-8"))
    if size > max_bytes:
        raise LimitError(f"snapshot is {size} bytes > max_bytes {max_bytes}")
    return snap


def _normalise_unknowns(items: object) -> list[dict]:
    if items is None:
        return []
    if not isinstance(items, (list, tuple)):
        raise SchemaError("unknowns must be a list")
    out = []
    for u in items:
        if isinstance(u, str):
            out.append({"what": canon_text(u), "evidence_class": "unknown"})
            continue
        if not isinstance(u, dict):
            raise SchemaError("unknown item must be an object or string")
        item = {"node_or_area": canon_text(str(u.get("node_or_area", ""))), "what": canon_text(str(u.get("what", ""))),
                "evidence_class": "unknown"}
        for k in ("suggested_probe", "suggested_action"):
            if u.get(k):
                item[k] = canon_text(str(u[k]))
        out.append(item)
    out.sort(key=lambda d: canonical_json(d))
    return out


def _normalise_delta(raw: object, default_seq: int = 0, default_at: int = 0) -> dict:
    if not isinstance(raw, dict):
        raise SchemaError("delta must be an object")
    t = raw.get("type")
    if t not in DELTA_TYPES:
        raise SchemaError(f"delta type must be one of {', '.join(DELTA_TYPES)}")
    nid = raw.get("node_id")
    if not isinstance(nid, str) or not nid:
        raise SchemaError("delta.node_id must be a nonempty node id")
    cls = raw.get("evidence_class", "observed")
    if cls not in EVIDENCE_CLASSES:
        raise SchemaError("delta.evidence_class unknown")
    d = {"seq": int(raw.get("seq", default_seq)), "at": int(raw.get("at", default_at)), "type": t,
         "node_id": nid, "before": copy.deepcopy(raw.get("before")), "after": copy.deepcopy(raw.get("after")),
         "evidence_class": cls}
    if raw.get("stale") is True or raw.get("stale") is False:
        d["stale"] = bool(raw["stale"])
    return d


def _normalise_deltas(items: object, default_seq: int = 0, default_at: int = 0) -> list[dict]:
    if not isinstance(items, (list, tuple)):
        raise SchemaError("deltas must be a list")
    out = [_normalise_delta(d, default_seq, default_at) for d in items]
    out.sort(key=lambda d: (d["seq"], d["at"], d["node_id"], d["type"], canonical_json(d)))
    return out


def _is_int(v: object) -> bool:
    return type(v) is int


def validate(obj: object) -> dict:
    """Validate a snapshot structurally; returns it unchanged or raises SchemaError."""
    if not isinstance(obj, dict):
        raise SchemaError("snapshot must be an object")
    missing = [k for k in _KEY_FIELDS if k not in obj]
    if missing:
        raise SchemaError(f"missing keys: {', '.join(missing)}")
    extra = sorted(set(obj) - set(_KEY_FIELDS) - {"stale", "generation"})
    if extra:
        raise SchemaError(f"unknown keys: {', '.join(extra)}")
    if obj["schema"] != SCHEMA:
        raise SchemaError("schema must be herness.agent-view.v1", "schema")
    sid = obj["snapshot_id"]
    if not isinstance(sid, str) or not sid.startswith(ID_PREFIX) or len(sid) != len(ID_PREFIX) + 12 or any(c not in "0123456789abcdef" for c in sid[len(ID_PREFIX):]):
        raise SchemaError("snapshot_id must be av-<12 hex>", "snapshot_id")
    if not _is_int(obj["seq"]) or obj["seq"] < 0:
        raise SchemaError("seq must be a non-negative int", "seq")
    if not _is_int(obj["at_monotonic_ms"]) or obj["at_monotonic_ms"] < 0:
        raise SchemaError("at_monotonic_ms must be a non-negative int", "at_monotonic_ms")
    if not _is_int(obj["ttl_ms"]) or obj["ttl_ms"] <= 0:
        raise SchemaError("ttl_ms must be a positive int", "ttl_ms")
    if "stale" in obj and not isinstance(obj["stale"], bool):
        raise SchemaError("stale must be a bool", "stale")
    if "generation" in obj and (not _is_int(obj["generation"]) or obj["generation"] < 0):
        raise SchemaError("generation must be a non-negative int", "generation")
    src = obj["source"]
    if not isinstance(src, dict):
        raise SchemaError("source must be an object", "source")
    if set(src) - set(_SOURCE_FLAGS) - {"detail"} or any(k not in src for k in ("uia", "grid", "ocr", "detail")):
        raise SchemaError("source must contain uia/grid/ocr/detail and only known layers", "source")
    for k in _SOURCE_FLAGS:
        if k in src and not isinstance(src[k], bool):
            raise SchemaError(f"source.{k} must be a bool", f"source.{k}")
    if src["detail"] not in DETAILS:
        raise SchemaError("source.detail unknown", "source.detail")
    win = obj["window"]
    if not isinstance(win, dict) or set(win) != {"hwnd", "pid", "title", "rect"}:
        raise SchemaError("window must have hwnd/pid/title/rect", "window")
    if not _is_int(win["hwnd"]) or not _is_int(win["pid"]) or not isinstance(win["title"], str):
        raise SchemaError("window hwnd/pid/title types invalid", "window")
    if _bounds(win["rect"]) != win["rect"]:
        raise SchemaError("window.rect must be [x,y,w,h] ints with non-negative w,h", "window.rect")
    scene = obj["scene"]
    if not isinstance(scene, dict) or set(scene) != {"nodes", "roots"}:
        raise SchemaError("scene must be {nodes, roots}", "scene")
    nodes = scene["nodes"]
    if not isinstance(nodes, list):
        raise SchemaError("scene.nodes must be a list", "scene.nodes")
    if len(nodes) > MAX_NODES:
        raise SchemaError(f"scene.nodes exceeds {MAX_NODES}", "scene.nodes")
    ids = []
    for i, n in enumerate(nodes):
        _validate_node(n, i)
        ids.append(n["id"])
    if ids != sorted(ids):
        raise SchemaError("scene.nodes must be sorted by id", "scene.nodes")
    if len(set(ids)) != len(ids):
        raise SchemaError("duplicate node ids", "scene.nodes")
    roots = scene["roots"]
    if not isinstance(roots, list) or any(not isinstance(r, str) for r in roots) or roots != sorted(roots):
        raise SchemaError("scene.roots must be a sorted list of node ids", "scene.roots")
    if not set(roots) <= set(ids):
        raise SchemaError("scene.roots references unknown nodes", "scene.roots")
    for n in nodes:
        if n["parent"] is not None and n["parent"] not in set(ids):
            raise SchemaError("node.parent references unknown node", "scene.nodes")
    lim = obj["limits"]
    if not isinstance(lim, dict) or set(lim) != {"max_nodes", "max_bytes", "hit"}:
        raise SchemaError("limits must be {max_nodes,max_bytes,hit}", "limits")
    if not _is_int(lim["max_nodes"]) or not _is_int(lim["max_bytes"]) or not isinstance(lim["hit"], bool):
        raise SchemaError("limits types invalid", "limits")
    if not isinstance(obj["deltas"], list):
        raise SchemaError("deltas must be a list", "deltas")
    for d in obj["deltas"]:
        _normalise_delta(d)
    unks = obj["unknowns"]
    if not isinstance(unks, list):
        raise SchemaError("unknowns must be a list", "unknowns")
    for u in unks:
        if not isinstance(u, dict) or u.get("evidence_class") != "unknown" or not isinstance(u.get("what"), str):
            raise SchemaError("unknowns items must carry evidence_class=unknown", "unknowns")
    # identity check: snapshot_id must equal the recomputed digest of the body
    probe = {k: obj[k] for k in ("schema", "seq", "at_monotonic_ms", "ttl_ms", "source", "window", "scene", "unknowns")}
    if "generation" in obj:
        probe["generation"] = obj["generation"]
    if ID_PREFIX + _sha12(probe) != sid:
        raise SchemaError("snapshot_id does not match canonical body hash", "snapshot_id")
    size = len(canonical_json(obj).encode("utf-8"))
    if size > lim["max_bytes"]:
        raise LimitError(f"snapshot is {size} bytes > max_bytes {lim['max_bytes']}")
    return obj


def _validate_node(n: object, i: int) -> None:
    path = f"scene.nodes[{i}]"
    if not isinstance(n, dict):
        raise SchemaError("node must be an object", path)
    need = {"id", "parent", "kind", "name", "bounds", "state", "actions", "value_present",
            "evidence_class", "confidence", "source_layer", "provenance"}
    if not need <= set(n):
        raise SchemaError(f"node missing fields: {', '.join(sorted(need - set(n)))}", path)
    if not isinstance(n["id"], str) or not n["id"].startswith(NODE_ID_PREFIX) or len(n["id"]) != 13:
        raise SchemaError("node id must be n<12 hex>", path)
    if n["parent"] is not None and not isinstance(n["parent"], str):
        raise SchemaError("node.parent must be null or a node id", path)
    if not isinstance(n["kind"], str) or not n["kind"]:
        raise SchemaError("node.kind must be a nonempty string", path)
    if not isinstance(n["name"], str) or not isinstance(n["bounds"], list) or len(n["bounds"]) != 4 or any(not _is_int(v) for v in n["bounds"]):
        raise SchemaError("node name/bounds invalid", path)
    if n["bounds"][2] < 0 or n["bounds"][3] < 0:
        raise SchemaError("node bounds width/height must be non-negative", path)
    if not isinstance(n["state"], dict) or any(not isinstance(k, str) or not isinstance(v, bool) for k, v in n["state"].items()):
        raise SchemaError("node.state must be a bool map", path)
    if not isinstance(n["actions"], list) or any(not isinstance(a, str) or not a for a in n["actions"]) or n["actions"] != sorted(n["actions"]):
        raise SchemaError("node.actions must be a sorted list of strings", path)
    if type(n["value_present"]) is not bool:
        raise SchemaError("node.value_present must be bool (values are never stored)", path)
    if "value" in n or "password" in n and not isinstance(n.get("password"), bool):
        raise SchemaError("raw node values are not allowed in the snapshot", path)
    if n["evidence_class"] not in EVIDENCE_CLASSES:
        raise SchemaError("node.evidence_class unknown", path)
    conf = n["confidence"]
    if isinstance(conf, bool) or not isinstance(conf, (int, float)) or not 0.0 <= float(conf) <= 1.0:
        raise SchemaError("node.confidence must be in 0..1", path)
    if n["source_layer"] not in SOURCE_LAYERS:
        raise SchemaError("node.source_layer unknown", path)
    if n["evidence_class"] == "unknown" and float(conf) != 0.0:
        raise SchemaError("unknown evidence must carry confidence 0.0", path)
    if not isinstance(n["provenance"], dict):
        raise SchemaError("node.provenance must be an object", path)
    for k in ("automation_id", "class"):
        if k in n and not isinstance(n[k], str):
            raise SchemaError(f"node.{k} must be a string", path)


# ---------------------------------------------------------------------------
# TTL / staleness
# ---------------------------------------------------------------------------
def is_stale(snapshot: dict, now_monotonic_ms: int) -> bool:
    """True when snapshot TTL elapsed at ``now_monotonic_ms`` (>= boundary) or it was marked stale."""
    if not isinstance(snapshot, dict) or not _is_int(now_monotonic_ms):
        raise SchemaError("is_stale needs snapshot dict and integer monotonic ms")
    if snapshot.get("stale") is True:
        return True
    at, ttl = snapshot.get("at_monotonic_ms"), snapshot.get("ttl_ms")
    if not _is_int(at) or not _is_int(ttl) or ttl <= 0:
        raise SchemaError("snapshot lacks monotonic timestamps")
    return now_monotonic_ms >= at + ttl


# ---------------------------------------------------------------------------
# diff
# ---------------------------------------------------------------------------
def diff(prev: dict | None, cur: dict | None, *, now_monotonic_ms: int | None = None,
         max_deltas: int | None = None) -> dict:
    """Typed deltas between two snapshots (only changes).  See module docstring.

    ``cur is None`` means "unavailable" (e.g. UIA provider failed or timeout):
    the result is ``stale=True`` and contains NO deltas and NO gone nodes.
    ``prev is None`` treats every current node as appeared (still stale-aware).
    """
    result = {"prev_snapshot_id": prev.get("snapshot_id") if isinstance(prev, dict) else None,
              "cur_snapshot_id": cur.get("snapshot_id") if isinstance(cur, dict) else None,
              "seq": cur.get("seq") if isinstance(cur, dict) else None,
              "at_monotonic_ms": cur.get("at_monotonic_ms") if isinstance(cur, dict) else None,
              "stale": False, "unavailable": cur is None, "deltas": [], "limits_hit": False,
              "summary": {}}
    if cur is None:
        result["stale"] = True
        result["reason"] = "current snapshot unavailable; previous nodes not marked gone"
        return result
    if prev is not None:
        validate(prev)
    validate(cur)
    if prev is not None and prev["window"]["hwnd"] != cur["window"]["hwnd"]:
        raise AgentViewError("WINDOW_NOT_FOUND", "snapshots belong to different windows")
    cur_stale = is_stale(cur, now_monotonic_ms) if now_monotonic_ms is not None else bool(cur.get("stale") is True)
    result["stale"] = cur_stale
    if prev is not None:
        prev_stale = is_stale(prev, now_monotonic_ms) if now_monotonic_ms is not None else bool(prev.get("stale") is True)
    else:
        prev_stale = False
    pnodes = {n["id"]: n for n in prev["scene"]["nodes"]} if prev is not None else {}
    cnodes = {n["id"]: n for n in cur["scene"]["nodes"]}
    seq, at = cur["seq"], cur["at_monotonic_ms"]

    def mk(t: str, nid: str, before: Any, after: Any, cls: str) -> dict:
        d = {"seq": seq, "at": at, "type": t, "node_id": nid, "before": before, "after": after, "evidence_class": cls}
        if cur_stale:
            d["stale"] = True
        return d

    deltas: list[dict] = []
    if prev is None:
        for nid in sorted(cnodes):
            deltas.append(mk("appeared", nid, None, cnodes[nid]["name"], cnodes[nid]["evidence_class"]))
    else:
        for nid in sorted(set(pnodes) - set(cnodes)):
            # A node present before and absent now without an explicit event is still a gone delta.
            deltas.append(mk("gone", nid, pnodes[nid]["name"], None, "observed"))
        for nid in sorted(set(cnodes) - set(pnodes)):
            deltas.append(mk("appeared", nid, None, cnodes[nid]["name"], cnodes[nid]["evidence_class"]))
        for nid in sorted(set(cnodes) & set(pnodes)):
            a, b = pnodes[nid], cnodes[nid]
            cls = b["evidence_class"] if b["evidence_class"] != "unknown" else a["evidence_class"]
            if a["parent"] != b["parent"]:
                deltas.append(mk("reparented", nid, a["parent"], b["parent"], cls))
            if a["bounds"] != b["bounds"]:
                deltas.append(mk("moved", nid, a["bounds"], b["bounds"], cls))
            av, bv = bool(a.get("value_present")), bool(b.get("value_present"))
            if av != bv:
                deltas.append(mk("value_changed", nid, av, bv, cls))
            af, bf = bool(a["state"].get("focus")), bool(b["state"].get("focus"))
            if af != bf:
                deltas.append(mk("focus", nid, af, bf, cls))
            ae, be = bool(a["state"].get("enabled", True)), bool(b["state"].get("enabled", True))
            if ae != be:
                deltas.append(mk("enabled_changed", nid, ae, be, cls))
    deltas.sort(key=lambda d: (d["seq"], d["at"], d["node_id"], d["type"], canonical_json(d)))
    hit = False
    if max_deltas is not None and len(deltas) > max_deltas:
        hit = True
        deltas = deltas[:max_deltas]
    result["deltas"] = deltas
    result["limits_hit"] = hit
    counts: dict[str, int] = {}
    for d in deltas:
        counts[d["type"]] = counts.get(d["type"], 0) + 1
    result["summary"] = {"total": len(deltas), "by_type": counts,
                         "appeared": len(set(cnodes) - set(pnodes)), "gone": len(set(pnodes) - set(cnodes)) if prev is not None else 0}
    return result


# ---------------------------------------------------------------------------
# query / explain / predictions
# ---------------------------------------------------------------------------
def _intersects(a: list[int], b: list[int]) -> bool:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah


def _effective_node(n: dict, stale: bool) -> dict:
    out = copy.deepcopy(n)
    if stale:
        out["stale"] = True
        out["evidence_class"] = "unknown"
    return out


def query(snapshot: dict, role: str | None = None, name_contains: str | None = None,
          actions: Iterable[str] | None = None, area: list[int] | tuple[int, ...] | None = None,
          *, now_monotonic_ms: int | None = None, include_stale: bool = True) -> list[dict]:
    """Read-only find over the snapshot's nodes (sorted by id).

    role: exact kind (case-insensitive).  name_contains: case-insensitive substring
    of the normalised name.  actions: node must offer all given canonical actions.
    area: [x,y,w,h] intersects the node's bounds.  When the snapshot is stale the
    returned nodes carry stale=True and evidence_class is demoted to ``unknown``
    (unknown is never returned as a fact); unknown nodes are never upgraded.
    """
    validate(snapshot)
    stale = is_stale(snapshot, now_monotonic_ms) if now_monotonic_ms is not None else bool(snapshot.get("stale") is True)
    if stale and not include_stale:
        return []
    want_role = canon_text(role).lower() if role is not None else None
    want_name = canon_text(name_contains).lower() if name_contains is not None else None
    want_actions = set(_normalise_actions(list(actions))) if actions else set()
    want_area = _bounds(area) if area is not None else None
    out = []
    for n in snapshot["scene"]["nodes"]:
        if want_role is not None and n["kind"] != want_role:
            continue
        if want_name is not None and want_name not in n["name"].lower():
            continue
        if want_actions and not want_actions <= set(n["actions"]):
            continue
        if want_area is not None and not _intersects(n["bounds"], want_area):
            continue
        out.append(_effective_node(n, stale))
    return out


def explain(snapshot: dict, node_id: str, *, now_monotonic_ms: int | None = None) -> dict:
    """Human/machine readable explanation for one node id: provenance, state, limits."""
    validate(snapshot)
    stale = is_stale(snapshot, now_monotonic_ms) if now_monotonic_ms is not None else bool(snapshot.get("stale") is True)
    nodes = {n["id"]: n for n in snapshot["scene"]["nodes"]}
    if node_id not in nodes:
        raise AgentViewError("NODE_NOT_FOUND", f"node {node_id!r} is not in snapshot {snapshot['snapshot_id']}")
    n = _effective_node(nodes[node_id], stale)
    parent = nodes.get(n["parent"])
    children = sorted(x["id"] for x in snapshot["scene"]["nodes"] if x["parent"] == node_id)
    facts_note = ("stale snapshot: node facts are demoted to unknown" if stale else
                  "unknown-class nodes are not evidence of behaviour")
    return {"node": n, "stale": stale, "parent": None if parent is None else {"id": parent["id"], "kind": parent["kind"], "name": parent["name"]},
            "children": children, "limits": dict(snapshot["limits"]), "unknowns": list(snapshot["unknowns"]),
            "note": facts_note}


def what_can_change(snapshot: dict, node_id: str, *, now_monotonic_ms: int | None = None) -> dict:
    """Advisory predictions: what each declared action of a node is expected to change.

    Pure lookup from the node's declared ``actions``; every prediction is labelled
    ``inferred`` (never presented as fact), and stale snapshots demote the basis.
    """
    validate(snapshot)
    stale = is_stale(snapshot, now_monotonic_ms) if now_monotonic_ms is not None else bool(snapshot.get("stale") is True)
    nodes = {n["id"]: n for n in snapshot["scene"]["nodes"]}
    if node_id not in nodes:
        raise AgentViewError("NODE_NOT_FOUND", f"node {node_id!r} is not in snapshot {snapshot['snapshot_id']}")
    n = _effective_node(nodes[node_id], stale)
    effects = {
        "invoke": ["activation of the element may change its own state or open a child surface"],
        "toggle": ["toggle state may flip"],
        "select": ["selection state may move to this item"],
        "value": ["value may accept edits"],
        "set_value": ["value_present may change"],
        "expand_collapse": ["children may appear or disappear"],
        "scroll": ["viewport-relative bounds of descendants may move; node ids stay path-stable"],
    }
    predictions = []
    for a in n["actions"]:
        for effect in effects.get(a, ["unmodelled action"]):
            predictions.append({"action": a, "predicted_effect": effect, "evidence_class": "inferred", "confidence": 0.5})
    return {"node_id": node_id, "stale": stale, "observed_state": {"enabled": n["state"].get("enabled", True),
                                                                  "focus": n["state"].get("focus", False),
                                                                  "actions": list(n["actions"])},
            "predictions": predictions, "basis": "declared UIA actions only; not verified by this module"}


# ---------------------------------------------------------------------------
# Convenience query aliases (spec names)
# ---------------------------------------------------------------------------
def find(snapshot: dict, *, role: str | None = None, name: str | None = None, actions: Iterable[str] | None = None,
         area: list[int] | tuple[int, ...] | None = None, now_monotonic_ms: int | None = None) -> list[dict]:
    return query(snapshot, role=role, name_contains=name, actions=actions, area=area, now_monotonic_ms=now_monotonic_ms)


def node_by_id(snapshot: dict, node_id: str) -> dict | None:
    validate(snapshot)
    for n in snapshot["scene"]["nodes"]:
        if n["id"] == node_id:
            return copy.deepcopy(n)
    return None


def roundtrip(snapshot: dict) -> dict:
    """Validate a snapshot serialised through canonical JSON (JSON round-trip)."""
    return validate(json.loads(canonical_json(snapshot)))


def json_schema() -> dict:
    """Compact JSON Schema (draft 2020-12 subset) for herness.agent-view.v1 nodes/envelope."""
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "herness.agent-view.v1",
        "title": "herness.agent-view.v1 snapshot",
        "type": "object",
        "required": list(_KEY_FIELDS),
        "properties": {
            "schema": {"const": SCHEMA}, "snapshot_id": {"type": "string", "pattern": "^av-[0-9a-f]{12}$"},
            "seq": {"type": "integer", "minimum": 0}, "at_monotonic_ms": {"type": "integer", "minimum": 0},
            "ttl_ms": {"type": "integer", "minimum": 1}, "stale": {"type": "boolean"},
            "generation": {"type": "integer", "minimum": 0},
            "source": {"type": "object", "required": ["uia", "grid", "ocr", "detail"],
                       "properties": {"uia": {"type": "boolean"}, "grid": {"type": "boolean"}, "ocr": {"type": "boolean"},
                                      "vision": {"type": "boolean"}, "detail": {"enum": list(DETAILS)}},
                       "additionalProperties": False},
            "window": {"type": "object", "required": ["hwnd", "pid", "title", "rect"], "additionalProperties": False,
                       "properties": {"hwnd": {"type": "integer"}, "pid": {"type": "integer"}, "title": {"type": "string"},
                                      "rect": {"type": "array", "minItems": 4, "maxItems": 4, "items": {"type": "integer"}}}},
            "scene": {"type": "object", "required": ["nodes", "roots"], "additionalProperties": False,
                      "properties": {"nodes": {"type": "array", "maxItems": MAX_NODES, "items": {"$ref": "#/$defs/node"}},
                                     "roots": {"type": "array", "items": {"type": "string"}}}},
            "deltas": {"type": "array", "items": {"$ref": "#/$defs/delta"}},
            "unknowns": {"type": "array", "items": {"type": "object", "required": ["what", "evidence_class"], "properties": {"evidence_class": {"const": "unknown"}}}},
            "limits": {"type": "object", "required": ["max_nodes", "max_bytes", "hit"], "properties": {"max_nodes": {"type": "integer"}, "max_bytes": {"type": "integer"}, "hit": {"type": "boolean"}}},
        },
        "additionalProperties": False,
        "$defs": {
            "node": {"type": "object", "additionalProperties": False,
                     "required": ["id", "parent", "kind", "name", "bounds", "state", "actions", "value_present", "evidence_class", "confidence", "source_layer", "provenance"],
                     "properties": {"id": {"type": "string", "pattern": "^n[0-9a-f]{12}$"}, "parent": {"type": ["string", "null"]}, "kind": {"type": "string"},
                                    "name": {"type": "string"}, "bounds": {"type": "array", "minItems": 4, "maxItems": 4, "items": {"type": "integer"}},
                                    "state": {"type": "object", "additionalProperties": {"type": "boolean"}}, "actions": {"type": "array", "items": {"type": "string"}},
                                    "value_present": {"type": "boolean"}, "evidence_class": {"enum": list(EVIDENCE_CLASSES)},
                                    "confidence": {"type": "number", "minimum": 0, "maximum": 1}, "source_layer": {"enum": list(SOURCE_LAYERS)},
                                    "provenance": {"type": "object"}, "automation_id": {"type": "string"}, "class": {"type": "string"}}},
            "delta": {"type": "object", "required": ["seq", "at", "type", "node_id", "before", "after", "evidence_class"],
                      "properties": {"type": {"enum": list(DELTA_TYPES)}, "evidence_class": {"enum": list(EVIDENCE_CLASSES)}}},
        },
    }
