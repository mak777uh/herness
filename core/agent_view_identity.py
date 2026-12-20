"""Идентичность как гипотеза: сигнатуры + детерминированная ассоциация.
R0: жадная ассоциация по стоимости (без RNG). R1.1: IDF1-экзамен на реальных окнах.
Никаких импортов из agent_view (нет циклов)."""
from __future__ import annotations
import difflib, hashlib, json

ACCEPT_THRESHOLD = 0.45


def _cj(o) -> str:
    return json.dumps(o, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _iou(a, b) -> float:
    ax, ay, aw, ah = a; bx, by, bw, bh = b
    ix = max(0, min(ax + aw, bx + bw) - max(ax, bx))
    iy = max(0, min(ay + ah, by + bh) - max(ay, by))
    inter = ix * iy
    union = aw * ah + bw * bh - inter
    return (inter / union) if union > 0 else 0.0


def _sim(a: str, b: str) -> float:
    if a == b:
        return 1.0
    if not a or not b:
        return 0.0
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def signature(node: dict, rect_client: list[int], parent_key: str, name_norm: str) -> dict:
    """runtime_id СОЗНАТЕЛЬНО не входит: он нестабилен при ре-рендере."""
    return {
        "aid": node.get("automation_id") or "",
        "cls": node.get("class") or "",
        "ct": int(node.get("control_type") or 0),
        "nm": name_norm,
        "rect": list(rect_client),
        "pkey": parent_key,
    }


def assoc_cost(p: dict, c: dict) -> float:
    if p["aid"] and c["aid"]:
        base = 0.0 if p["aid"] == c["aid"] else 0.55
    else:
        base = 0.25
    cost = base
    cost += 0.15 if p["cls"] != c["cls"] else 0.0
    cost += 0.15 if p["ct"] != c["ct"] else 0.0
    cost += 0.20 * (1.0 - _sim(p["nm"], c["nm"]))
    cost += 0.20 * (1.0 - _iou(p["rect"], c["rect"]))
    cost += 0.10 if p["pkey"] != c["pkey"] else 0.0
    return round(min(1.0, cost), 6)


def new_eid(sig: dict, seq: int, idx: int, taken: set[str]) -> str:
    # lead patch: content-derived eid must not depend on seq/arrival index (canonical content hash
    # must be stable across seq per T04 test_04_hash_excludes_seq; deterministic for same raw bytes)
    seed = _cj(sig)
    for n in (8, 12, 16, 32):
        eid = "e_" + hashlib.sha256(seed.encode("utf-8")).hexdigest()[:n]
        if eid not in taken:
            return eid
    raise RuntimeError("EID_COLLISION")


def associate(prev_entities: list[dict], cur_items: list[dict], seq: int,
              threshold: float = ACCEPT_THRESHOLD):
    """cur_items: [{"key": int, "sig": dict}].
    Возвращает (mapping key->(eid, id_conf, is_new), hypotheses)."""
    pairs = []
    for p in prev_entities:
        for c in cur_items:
            cost = assoc_cost(p["sig"], c["sig"])
            if cost <= threshold:
                pairs.append((cost, p["eid"], c["key"]))
    pairs.sort()  # (cost, eid, key) — полный детерминированный порядок

    used_p: set[str] = set(); used_c: set[int] = set()
    mapping: dict[int, tuple] = {}
    for cost, peid, ckey in pairs:
        if peid in used_p or ckey in used_c:
            continue
        used_p.add(peid); used_c.add(ckey)
        mapping[ckey] = (peid, round(1.0 - cost, 3), False)

    taken = {p["eid"] for p in prev_entities}
    for c in cur_items:
        if c["key"] not in mapping:
            eid = new_eid(c["sig"], seq, c["key"], taken)
            taken.add(eid)
            mapping[c["key"]] = (eid, 1.0, True)

    hyp = []
    for cost, peid, ckey in pairs:
        got = mapping[ckey][0]
        if got == peid:
            continue
        if mapping[ckey][2]:
            hyp.append({"type": "identity_split", "eid": got,
                        "prev_eid": peid, "conf": round(1.0 - cost, 3)})
        elif peid not in used_p:
            hyp.append({"type": "identity_merge", "eid": got,
                        "prev_eid": peid, "conf": round(1.0 - cost, 3)})
    return mapping, hyp
