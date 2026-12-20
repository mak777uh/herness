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
    Возвращает (mapping key->(eid, id_conf, is_new), hypotheses).

    T-574: globally minimum-cost one-to-one matching (Hungarian assignment) with a
    threshold-gated reject. Only assignment arithmetic changes here, not identity evidence.
    """
    if not 0.0 <= threshold <= 1.0:
        raise ValueError('threshold_out_of_range')
    # Canonical signature order (still unique EID one-to-one; not arrival order or mutable seq).
    ordered_p = sorted(prev_entities, key=lambda p: _cj(p['sig']))
    if len({p['eid'] for p in ordered_p}) != len(ordered_p):
        raise ValueError('duplicate_prev_eid')
    if len({c['key'] for c in cur_items}) != len(cur_items):
        raise ValueError('duplicate_cur_key')
    # Ties in costs use stable signature order; keys are unique.
    ordered_c = sorted(cur_items, key=lambda c: _cj(c['sig']))
    n_prev, n_cur = len(ordered_p), len(ordered_c)
    matrix = [[assoc_cost(p['sig'], c['sig']) for c in ordered_c] for p in ordered_p]
    pairs = [(matrix[i][j], p['eid'], c['key']) for i, p in enumerate(ordered_p)
             for j, c in enumerate(ordered_c) if matrix[i][j] <= threshold]
    pairs.sort(key=lambda pair: (pair[0], pair[1], _cj(next(c['sig'] for c in ordered_c if c['key'] == pair[2]))))
    # Sparse threshold graph: primal-dual maximum-weight bipartite matching, with
    # positive weight 1-cost. This is exact for integer-scaled costs and avoids a
    # dense padding matrix where zero-weight dummy edges could bias augmentation.
    allowed = [[(j, round(1.0 - matrix[i][j], 6)) for j in range(n_cur)
                if matrix[i][j] <= threshold] for i in range(n_prev)]
    lx = [threshold + 1.0] * n_prev
    ly = [0.0] * n_cur
    match_c = [-1] * n_cur
    # Hungarian augmenting-path algorithm (minimize cost) on the sparse admissible graph.
    # Duals are kept feasible; each new row is matched through a shortest path or left
    # unmatched if no thresholded edge exists. The small negative slack tolerance protects
    # round() cost values while no arbitrary dummy prize can displace a real match.
    for u in range(n_prev):
        set_u = [u]
        by_u = {u: None}
        by_j = {}
        if not allowed[u]:
            continue
        while True:
            best = None
            for a in set_u:
                for j, w in allowed[a]:
                    if j in by_j:
                        continue
                    delta = round(lx[a] + ly[j] - w, 9)
                    if best is None or delta < best[0]:
                        best = (delta, a, j)
            assert best is not None
            delta = best[0]
            if delta > 1e-8:
                for a in set_u: lx[a] -= delta
                for j in by_j: ly[j] += delta
            _, a, j = best
            by_j[j] = a
            if match_c[j] == -1:
                while j != -1:
                    a = by_j[j]
                    prev_j = match_c[j]
                    match_c[j] = a
                    if a == u: break
                    j = next(k for k, val in by_j.items() if val == a and k != j)
                break
            nxt = match_c[j]
            if nxt in by_u:
                continue
            by_u[nxt] = j
            set_u.append(nxt)
    used_p = set(); mapping: dict[int, tuple] = {}
    for j, i in sorted(enumerate(match_c), key=lambda pair: ordered_c[pair[0]]['key']):
        if i >= 0 and matrix[i][j] <= threshold:
            peid = ordered_p[i]['eid']
            used_p.add(peid)
            mapping[ordered_c[j]['key']] = (peid, round(1.0 - matrix[i][j], 3), False)
    taken = {p['eid'] for p in ordered_p}
    for c in ordered_c:
        if c['key'] not in mapping:
            eid = new_eid(c['sig'], seq, c['key'], taken)
            taken.add(eid)
            mapping[c['key']] = (eid, 1.0, True)
    # One-to-one identity hypotheses, deterministic and distinct. These are evidence
    # about a mismatch, not a claim that two previously distinct objects were merged.
    hyp = []
    emitted = set()
    for cost, peid, ckey in pairs:
        got = mapping[ckey][0]
        if got == peid:
            continue
        typ = 'identity_split' if mapping[ckey][2] else 'identity_merge' if peid not in used_p else None
        if typ is None:
            continue
        h = {'type':typ, 'eid':got, 'prev_eid':peid, 'conf':round(1.0-cost, 3)}
        tag = (typ,got,peid)
        if tag not in emitted:
            emitted.add(tag); hyp.append(h)
    hyp.sort(key=lambda h:(h['type'],h['eid'],h['prev_eid']))
    return mapping, hyp
