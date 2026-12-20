"""Кодек: lossless store (L0) -> lossy проекции L1..L4 с обязательным сертификатом.
Правило: проекция НИКОГДА не подаётся в diff (см. agent_view.diff)."""
from __future__ import annotations
import copy

LEVELS = ("L0_full", "L1_interactive", "L2_task", "L3_delta", "L4_handle")

FULL_ENTITY_FIELDS = ("eid", "id_conf", "kind", "role_id", "name", "name_norm", "rect",
                      "state", "value", "value_policy", "caps", "src", "ev", "conf",
                      "first_seq", "last_seq", "ttl_ms", "sig", "parent")
FULL_CAP_FIELDS = ("cid", "eid", "verb", "pre", "args_schema", "effect", "effect_ev",
                   "effect_conf", "support", "verify", "authority", "risk",
                   "cost_ms_est", "status")

_STRIP_E = {
    "L0_full": (),
    "L1_interactive": ("sig", "role_id", "first_seq", "last_seq"),
    "L2_task": ("sig", "role_id", "first_seq", "last_seq"),
    "L3_delta": ("sig", "role_id", "first_seq", "last_seq"),
    "L4_handle": tuple(f for f in FULL_ENTITY_FIELDS if f not in ("eid", "kind", "name", "rect", "caps")),
}
_STRIP_C = {
    "L0_full": (),
    "L1_interactive": ("pre", "args_schema", "cost_ms_est"),
    "L2_task": ("pre", "args_schema", "cost_ms_est"),
    "L3_delta": ("pre", "args_schema", "cost_ms_est"),
    "L4_handle": tuple(f for f in FULL_CAP_FIELDS if f not in ("cid", "eid", "verb")),
}
REQUIRED_ENTITY_BY_LEVEL = {lv: tuple(f for f in FULL_ENTITY_FIELDS if f not in _STRIP_E[lv]) for lv in LEVELS}
REQUIRED_CAP_BY_LEVEL = {lv: tuple(f for f in FULL_CAP_FIELDS if f not in _STRIP_C[lv]) for lv in LEVELS}

LANDMARKS = {"window", "dialog", "menu", "menubar", "toolbar", "tab", "list",
             "table", "tree", "document", "statusbar"}


def _overlap(a, b) -> bool:
    ax, ay, aw, ah = a; bx, by, bw, bh = b
    return (max(0, min(ax + aw, bx + bw) - max(ax, bx)) *
            max(0, min(ay + ah, by + bh) - max(ay, by))) > 0


def _score(e: dict, caps_by_eid: dict, q: dict) -> float:
    s = 0.0
    if q.get("name_contains") and q["name_contains"].casefold() in e.get("name_norm", ""):
        s += 3.0
    if q.get("kind") and q["kind"] == e["kind"]:
        s += 2.0
    if q.get("verb") and any(c["verb"] == q["verb"] for c in caps_by_eid.get(e["eid"], [])):
        s += 2.0
    if q.get("area") and _overlap(e["rect"], q["area"]):
        s += 2.0
    if e.get("state", {}).get("focused"):
        s += 1.0
    if e.get("caps"):
        s += 0.5
    return s


def project(doc: dict, level: str = "L1_interactive", query: dict | None = None, k: int = 25) -> dict:
    if level not in LEVELS:
        raise ValueError("BAD_LEVEL:" + str(level))
    d = copy.deepcopy(doc)
    ents = d["entities"]
    caps_by_eid: dict[str, list] = {}
    for c in d["capabilities"]:
        caps_by_eid.setdefault(c["eid"], []).append(c)

    if level == "L0_full":
        keep = list(ents)
    elif level == "L1_interactive":
        keep = [e for e in ents if e["caps"] or e["kind"] in LANDMARKS]
    elif level == "L2_task":
        q = query or {}
        ranked = sorted(ents, key=lambda e: (-_score(e, caps_by_eid, q), e["eid"]))
        keep = ranked[:max(0, k)]
        by_id = {e["eid"]: e for e in ents}
        seen = {e["eid"] for e in keep}
        for e in list(keep):                      # контекст: цепочка родителей
            p = e.get("parent")
            while p and p in by_id and p not in seen:
                seen.add(p); keep.append(by_id[p]); p = by_id[p].get("parent")
    elif level == "L3_delta":
        touched = {x.get("eid") for x in d["deltas"] if x.get("eid")}
        keep = [e for e in ents if e["eid"] in touched or e.get("state", {}).get("focused")]
    else:  # L4_handle
        keep = [e for e in ents if e["caps"] or e.get("state", {}).get("focused")]

    keep_ids = {e["eid"] for e in keep}
    se, sc = _STRIP_E[level], _STRIP_C[level]
    d["entities"] = [{f: e[f] for f in FULL_ENTITY_FIELDS if f not in se and f in e}
                     for e in sorted(keep, key=lambda x: x["eid"])]
    d["capabilities"] = [{f: c[f] for f in FULL_CAP_FIELDS if f not in sc and f in c}
                         for c in d["capabilities"] if c["eid"] in keep_ids]
    lossy = level != "L0_full"
    d["codec"] = {
        "level": level, "lossy": lossy,
        "dropped": {"nodes": len(ents) - len(keep), "fields": list(se) + ["cap:" + f for f in sc]},
        "recoverable_by": ["explain(eid)", "snapshot(level=L0_full)"] if lossy else [],
    }
    return d
