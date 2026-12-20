"""Agent-View v2 — чистое ядро: snapshot(L0) / canonical / hash / validate / diff / query / explain.
Без Win32, без сети, без RNG. stdlib only."""
from __future__ import annotations
import copy, hashlib, json, unicodedata

from core.agent_view_identity import associate, signature
from core.agent_view_caps import capabilities_for, kind_of
from core import agent_view_codec as codec

SCHEMA_ID = "herness.agent-view.v2"
EVIDENCE = ("observed", "inferred", "predicted", "proved", "unknown")
DELTA_TYPES = ("appeared", "gone", "maybe_gone", "moved", "resized", "renamed",
               "value_changed", "focus", "enabled_changed", "checked_changed",
               "expanded_changed", "offscreen_changed", "reparented", "frame_changed",
               "identity_split", "identity_merge", "unknown_gap")
CODES = ("UIA_UNAVAILABLE", "WINDOW_NOT_FOUND", "WINDOW_MINIMIZED", "LIMIT_REACHED",
         "SCHEMA_INVALID", "TIMEOUT_PROVIDER", "CAPTURE_FAILED", "OCR_UNAVAILABLE",
         "POLICY_REFUSED", "NODE_NOT_FOUND", "PROJECTION_DIFF_FORBIDDEN",
         "STORE_REQUIRED", "NOT_IMPLEMENTED_R03")
DEFAULT_LIMITS = {"max_nodes": 500, "max_bytes": 65536}
TTL_MS = 800
PROBE_COSTS = {"uia_refresh": (60, 3000), "grid": (25, 3500),
               "ocr": (90, 2200), "vision": (1500, 1200)}

REQUIRED_TOP = ("schema", "view_id", "generation", "seq", "clock", "frame", "window",
                "coverage", "codec", "entities", "capabilities", "deltas", "unknowns",
                "provenance", "limits")
REQUIRED_ENTITY = codec.REQUIRED_ENTITY_BY_LEVEL["L0_full"]
REQUIRED_CAP = codec.REQUIRED_CAP_BY_LEVEL["L0_full"]


class AVError(Exception):
    def __init__(self, code: str, message: str = "", **ctx):
        super().__init__(message or code)
        self.code = code if code in CODES else "SCHEMA_INVALID"
        self.ctx = ctx

    def to_dict(self) -> dict:
        return {"error": self.code, "message": str(self), "ctx": self.ctx}


def norm_text(s) -> str:
    return unicodedata.normalize("NFC", str(s or "")).strip()


def name_norm(s) -> str:
    return norm_text(s).casefold()


def canonical_json(obj) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _client_rect(r, ox: int, oy: int) -> list[int]:
    return [int(r[0]) - ox, int(r[1]) - oy, int(r[2]), int(r[3])]


def _state_core(doc: dict) -> dict:
    d = copy.deepcopy({k: v for k, v in doc.items()
                       if k not in ("view_id", "seq", "clock", "deltas", "provenance")})
    d["coverage"].pop("age_ms", None)
    for e in d["entities"]:
        e.pop("first_seq", None); e.pop("last_seq", None)
    return d


def content_hash(doc: dict) -> str:
    return "av2-" + hashlib.sha256(canonical_json(_state_core(doc)).encode("utf-8")).hexdigest()[:12]


def _mask(s: str, policy: str) -> str:
    if policy == "hash":
        return "h:" + hashlib.sha256(norm_text(s).encode("utf-8")).hexdigest()[:8]
    return norm_text(s)


def _value_of(n: dict, policy: str):
    if n.get("is_password"):
        return None, "redacted:password"
    if n.get("offscreen"):
        return None, "omitted:offscreen"
    v = n.get("value")
    if v is None or v == "":
        return None, "omitted:empty"
    if policy == "hash":
        return _mask(v, policy), "redacted:policy"
    return norm_text(v), "provided"


def _delta(cur: dict, typ: str, eid, before=None, after=None, ev="observed") -> dict:
    return {"seq": cur["seq"], "at": cur["clock"]["mono_ms"], "type": typ,
            "eid": eid, "before": before, "after": after, "ev": ev}


def _brief(e: dict) -> dict:
    return {"eid": e["eid"], "kind": e["kind"], "name": e["name"], "rect": e["rect"]}


def _tracked(e: dict) -> str:
    return canonical_json({
        "rect": e["rect"], "name": e["name_norm"], "value": e["value"],
        "state": {k: e["state"].get(k) for k in
                  ("enabled", "focused", "checked", "expanded", "offscreen")},
        "parent": e.get("parent"),
    })


def make_snapshot(raw: dict, *, prev: dict | None = None, seq: int, at_ms: int,
                  generation: int = 1, stale: bool = False, limits: dict | None = None,
                  name_policy: str = "plain", detail: str = "auto") -> dict:
    lim = {**DEFAULT_LIMITS, **(limits or {})}
    win = raw["window"]
    client = win["client_rect_screen"]
    ox, oy = int(client[0]), int(client[1])
    dpi = int(win.get("dpi") or 96)
    provider = raw.get("provider", "uia")
    read = dict(raw.get("read") or {"call": "none", "at_ms": at_ms, "dur_ms": 0, "rc": 0, "count": 0})
    read.setdefault("provider", provider)
    failed = bool(raw.get("provider_failed"))
    minimized = bool(win.get("minimized"))

    if failed and prev is None:
        raise AVError("TIMEOUT_PROVIDER", "provider failed and no previous snapshot")

    frame = {"origin": "client", "units": "phys_px", "dpi": dpi,
             "window_rect_screen": list(win["window_rect_screen"]),
             "client_rect_screen": list(client), "to_dip": round(96.0 / dpi, 4)}
    window = {"hwnd": int(win.get("hwnd") or 0), "pid": int(win.get("pid") or 0),
              "class": norm_text(win.get("class")),
              "title": {"text": _mask(win.get("title"), name_policy),
                        "redacted": name_policy == "hash"}}

    hits: list[str] = []
    identity_hyp: list[dict] = []
    if failed:
        entities = copy.deepcopy(prev["entities"])
        caps = copy.deepcopy(prev["capabilities"])
        reads = list(prev["provenance"]["reads"]) + [read]
        complete = False
        hits.append("provider_failed")
    else:
        nodes = [] if minimized else list(raw.get("nodes") or [])
        if minimized:
            hits.append("window_minimized")
        if len(nodes) > lim["max_nodes"]:
            nodes = nodes[:lim["max_nodes"]]
            hits.append("max_nodes")

        pkeys = []
        for n in nodes:
            pi = n.get("parent")
            if pi is None:
                pkeys.append("root")
            else:
                p = nodes[pi]
                pkeys.append(p.get("automation_id") or (str(p.get("control_type")) + ":" + name_norm(p.get("name"))))
        rects = [_client_rect(n["rect_screen"], ox, oy) for n in nodes]
        items = [{"key": i, "sig": signature(n, rects[i], pkeys[i], name_norm(n.get("name")))}
                 for i, n in enumerate(nodes)]
        prev_ents = prev["entities"] if prev else []
        mapping, hyp = associate(prev_ents, items, seq)
        prev_by_eid = {e["eid"]: e for e in prev_ents}

        entities, caps = [], []
        for i, n in enumerate(nodes):
            eid, idc, is_new = mapping[i]
            nm = _mask(n.get("name"), name_policy)
            val, vpol = _value_of(n, name_policy)
            ct = int(n.get("control_type") or 0)
            ecaps = capabilities_for(eid, ct, n.get("patterns") or [], bool(n.get("enabled", True)))
            caps += ecaps
            pi = n.get("parent")
            entities.append({
                "eid": eid, "id_conf": idc, "kind": kind_of(ct), "role_id": ct,
                "name": nm, "name_norm": name_norm(nm), "rect": rects[i],
                "state": {"enabled": bool(n.get("enabled", True)),
                          "visible": not bool(n.get("offscreen")),
                          "focused": bool(n.get("focused")),
                          "offscreen": bool(n.get("offscreen")),
                          "checked": n.get("toggle_state"),
                          "expanded": n.get("expanded")},
                "value": val, "value_policy": vpol,
                "caps": [c["cid"] for c in ecaps],
                "src": [provider], "ev": "observed", "conf": 1.0,
                "first_seq": seq if is_new else prev_by_eid[eid]["first_seq"],
                "last_seq": seq, "ttl_ms": TTL_MS, "sig": items[i]["sig"],
                "parent": mapping[pi][0] if pi is not None and pi in mapping else None,
            })
        reads = [read]
        complete = bool(raw.get("complete", True)) and not hits
        entities.sort(key=lambda e: e["eid"])
        identity_hyp = hyp

    coverage = {"scope": "subtree", "provider": provider,
                "complete": bool(complete and not stale),
                "truncated_by": hits + (["provider_stale"] if stale else []),
                "unobserved_areas": [_client_rect(a, ox, oy) for a in raw.get("unobserved_areas", [])],
                "stale": bool(stale or failed), "age_ms": max(0, at_ms - int(read.get("at_ms", at_ms))),
                "side_effects": list(raw.get("side_effects", []))}

    unknowns = []
    for u in raw.get("unknowns", []):
        ms, by = PROBE_COSTS.get(u.get("suggested_probe", "grid"), PROBE_COSTS["grid"])
        unknowns.append({"area": _client_rect(u["area"], ox, oy), "what": u.get("what", ""),
                         "ev": "unknown",
                         "suggested_probe": {"kind": u.get("suggested_probe", "grid"),
                                             "cost_ms_est": ms, "bytes_est": by}})
    if not coverage["complete"]:
        unknowns.append({"area": None, "what": "coverage_incomplete:" + ",".join(coverage["truncated_by"]),
                         "ev": "unknown",
                         "suggested_probe": {"kind": "uia_refresh",
                                             "cost_ms_est": PROBE_COSTS["uia_refresh"][0],
                                             "bytes_est": PROBE_COSTS["uia_refresh"][1]}})

    doc = {"schema": SCHEMA_ID, "view_id": "av2-" + "0" * 12, "generation": generation,
           "seq": seq, "clock": {"mono_ms": int(at_ms), "wall_iso": raw.get("wall_iso", "1970-01-01T00:00:00Z")},
           "frame": frame, "window": window, "coverage": coverage,
           "codec": {"level": "L0_full", "lossy": False,
                     "dropped": {"nodes": 0, "fields": []}, "recoverable_by": []},
           "entities": entities, "capabilities": caps, "deltas": [],
           "unknowns": unknowns, "provenance": {"detail": detail, "reads": reads},
           "limits": {**lim, "hit": hits}}
    doc["view_id"] = content_hash(doc)

    if failed:
        doc["deltas"] = [_delta(doc, "unknown_gap", None, ev="unknown")]
    elif prev is not None:
        doc["deltas"] = diff(prev, doc)["deltas"] + [
            _delta(doc, h["type"], h["eid"], before=h["prev_eid"], after=h["eid"], ev="inferred")
            for h in identity_hyp]
    validate(doc)
    return doc


def diff(prev: dict, cur: dict) -> dict:
    for d in (prev, cur):
        if d.get("codec", {}).get("lossy"):
            raise AVError("PROJECTION_DIFF_FORBIDDEN", "diff requires lossless L0 documents")
    pe = {e["eid"]: e for e in prev["entities"]}
    ce = {e["eid"]: e for e in cur["entities"]}
    out: list[dict] = []
    if prev["frame"] != cur["frame"]:
        out.append(_delta(cur, "frame_changed", None, before=prev["frame"], after=cur["frame"]))

    complete = cur["coverage"]["complete"] and not cur["coverage"]["stale"]
    prev_complete = prev["coverage"]["complete"] and not prev["coverage"]["stale"]
    changed: set[str] = set()

    for eid in sorted(set(pe) | set(ce)):
        if eid in pe and eid not in ce:
            changed.add(eid)
            out.append(_delta(cur, "gone", eid, before=_brief(pe[eid]), ev="observed")
                       if complete else
                       _delta(cur, "maybe_gone", eid, before=_brief(pe[eid]), ev="unknown"))
        elif eid in ce and eid not in pe:
            changed.add(eid)
            out.append(_delta(cur, "appeared", eid, after=_brief(ce[eid]),
                              ev="observed" if prev_complete else "inferred"))
        else:
            a, b = pe[eid], ce[eid]
            if _tracked(a) != _tracked(b):
                changed.add(eid)
            if a["rect"][:2] != b["rect"][:2]:
                out.append(_delta(cur, "moved", eid, a["rect"][:2], b["rect"][:2]))
            if a["rect"][2:] != b["rect"][2:]:
                out.append(_delta(cur, "resized", eid, a["rect"][2:], b["rect"][2:]))
            if a["name_norm"] != b["name_norm"]:
                out.append(_delta(cur, "renamed", eid, a["name"], b["name"]))
            if a["value"] != b["value"]:
                out.append(_delta(cur, "value_changed", eid, a["value"], b["value"]))
            for f, t in (("enabled", "enabled_changed"), ("focused", "focus"),
                         ("checked", "checked_changed"), ("expanded", "expanded_changed"),
                         ("offscreen", "offscreen_changed")):
                if a["state"].get(f) != b["state"].get(f):
                    out.append(_delta(cur, t, eid, a["state"].get(f), b["state"].get(f)))
            if a.get("parent") != b.get("parent"):
                out.append(_delta(cur, "reparented", eid, a.get("parent"), b.get("parent")))

    covered = {d["eid"] for d in out if d["eid"]}
    cert = {"changed": len(changed), "covered": len(changed & covered),
            "complete": changed <= covered, "prev_n": len(pe), "cur_n": len(ce)}
    return {"schema": SCHEMA_ID, "from": prev["view_id"], "to": cur["view_id"],
            "seq": cur["seq"], "deltas": out, "certificate": cert}


def query(doc: dict, kind: str | None = None, name_contains: str | None = None,
          area=None, verb: str | None = None) -> list[dict]:
    caps_by_eid: dict[str, list] = {}
    for c in doc["capabilities"]:
        caps_by_eid.setdefault(c["eid"], []).append(c)
    res = []
    for e in doc["entities"]:
        if kind and e["kind"] != kind:
            continue
        if name_contains and name_contains.casefold() not in e.get("name_norm", ""):
            continue
        if area and not codec._overlap(e["rect"], list(area)):
            continue
        if verb and not any(c["verb"] == verb for c in caps_by_eid.get(e["eid"], [])):
            continue
        res.append(e)
    return sorted(res, key=lambda e: e["eid"])


def explain(store: dict, eid: str) -> dict:
    if store.get("codec", {}).get("lossy"):
        raise AVError("STORE_REQUIRED", "explain requires lossless L0 store")
    for e in store["entities"]:
        if e["eid"] == eid:
            return {"entity": e,
                    "capabilities": [c for c in store["capabilities"] if c["eid"] == eid],
                    "provenance": store["provenance"]}
    raise AVError("NODE_NOT_FOUND", eid)


def validate(doc: dict) -> None:
    if not isinstance(doc, dict):
        raise AVError("SCHEMA_INVALID", "not an object")
    if doc.get("schema") != SCHEMA_ID:
        raise AVError("SCHEMA_INVALID", "bad schema id")
    for k in REQUIRED_TOP:
        if k not in doc:
            raise AVError("SCHEMA_INVALID", "missing top:" + k)
    level = doc["codec"]["level"]
    if level not in codec.LEVELS:
        raise AVError("SCHEMA_INVALID", "bad codec level")
    req_e = codec.REQUIRED_ENTITY_BY_LEVEL[level]
    req_c = codec.REQUIRED_CAP_BY_LEVEL[level]
    providers = {r.get("provider") for r in doc["provenance"]["reads"]}
    seen: set[str] = set()
    for e in doc["entities"]:
        for k in req_e:
            if k not in e:
                raise AVError("SCHEMA_INVALID", "entity missing:" + k)
        if e["eid"] in seen:
            raise AVError("SCHEMA_INVALID", "duplicate eid:" + e["eid"])
        seen.add(e["eid"])
        if not (isinstance(e["rect"], list) and len(e["rect"]) == 4):
            raise AVError("SCHEMA_INVALID", "bad rect")
        if "ev" in e:
            if e["ev"] not in EVIDENCE:
                raise AVError("SCHEMA_INVALID", "bad ev")
            if not (0.0 <= float(e["conf"]) <= 1.0):
                raise AVError("SCHEMA_INVALID", "bad conf")
            if e["ev"] == "observed" and not set(e["src"]) <= providers:
                raise AVError("SCHEMA_INVALID", "observed without provenance witness:" + e["eid"])
    cids = set()
    for c in doc["capabilities"]:
        for k in req_c:
            if k not in c:
                raise AVError("SCHEMA_INVALID", "cap missing:" + k)
        if c["cid"] in cids:
            raise AVError("SCHEMA_INVALID", "duplicate cid")
        cids.add(c["cid"])
        if c["eid"] not in seen:
            raise AVError("SCHEMA_INVALID", "cap orphan:" + c["cid"])
    for e in doc["entities"]:
        if not set(e["caps"]) <= cids:
            raise AVError("SCHEMA_INVALID", "entity refs missing cap:" + e["eid"])
    for d in doc["deltas"]:
        if d["type"] not in DELTA_TYPES:
            raise AVError("SCHEMA_INVALID", "bad delta type:" + d["type"])
        if d["type"] == "gone" and d["ev"] == "observed":
            if not (doc["coverage"]["complete"] and not doc["coverage"]["stale"]):
                raise AVError("SCHEMA_INVALID", "false-gone guard violated")
    if doc["codec"]["lossy"] and not doc["codec"]["recoverable_by"]:
        raise AVError("SCHEMA_INVALID", "lossy view without recovery certificate")
