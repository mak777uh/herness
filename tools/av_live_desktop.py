#!/usr/bin/env python3
"""Live Desktop Runtime v0 вЂ” read/act/wait over av_desktop hidden-desktop sensors.

ScreenState v0 + ActionReceipt v0 contract from lab/pc-control-vectors/LIVE-DESKTOP-V0.md.
Hidden desktop only; no visible input. EXECUTED != PASS: task PASS requires
independent read-back (CDP DOM / UIA tree), not just dispatch.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.av_desktop import HiddenDesktop  # noqa: E402

STATE_SCHEMA = "herness.screen-state.v0"
RECEIPT_SCHEMA = "herness.action-receipt.v0"
TASK_SCHEMA = "herness.live-desktop-task.v0"
DESKTOP = "herness"

CT_ROLE = {
    50000: "Button", 50001: "Calendar", 50002: "CheckBox", 50003: "ComboBox",
    50004: "Edit", 50005: "Hyperlink", 50006: "Image", 50007: "ListItem",
    50008: "List", 50009: "Menu", 50010: "MenuBar", 50011: "MenuItem",
    50012: "ProgressBar", 50013: "RadioButton", 50014: "ScrollBar",
    50015: "Slider", 50016: "Spinner", 50017: "StatusBar", 50018: "Tab",
    50019: "TabItem", 50020: "Text", 50021: "ToolBar", 50022: "ToolTip",
    50023: "Tree", 50024: "TreeItem", 50025: "Custom", 50026: "Group",
    50027: "Thumb", 50028: "DataGrid", 50029: "DataItem", 50030: "Document",
    50031: "SplitButton", 50032: "Window", 50033: "Pane", 50034: "Header",
    50035: "HeaderItem", 50036: "Table", 50037: "TitleBar", 50038: "Separator",
}

ACTIONABLE_ROLES = {
    "Button", "Edit", "CheckBox", "RadioButton", "TabItem", "Hyperlink",
    "MenuItem", "ListItem", "ComboBox", "Slider", "Spinner", "TreeItem",
    "DataItem", "SplitButton", "Document",
}

CDP_AID_MAP = {"uname": "#uname", "email": "#email", "create": "#create"}
INTENT_UA = {"click": "invoke", "invoke": "invoke", "press": "invoke",
             "fill": "setvalue", "setvalue": "setvalue", "set": "setvalue",
             "toggle": "toggle", "type": "type",
             "select": "select", "key": "key", "focus": "focus"}
INTENT_CDP = {"click": "cdp_click", "invoke": "cdp_click", "press": "cdp_click",
              "fill": "cdp_fill", "setvalue": "cdp_fill", "set": "cdp_fill"}


def _looks_aid(target: str) -> bool:
    return bool(target) and target.isascii() and all(
        ch.isalnum() or ch in "_-" for ch in target)


def resolve_act(intent: str, target: str, value=None, via: str | None = None,
                match: str | None = None, role: str | None = None,
                x: float | None = None, y: float | None = None) -> dict:
    intent = (intent or "").lower()
    via = (via or "auto").lower()
    explicit_sel = bool(target) and target[0] in "#.["
    mapped = CDP_AID_MAP.get(target) if match == "webapp" else None
    sel = target if explicit_sel else mapped
    use_cdp = via == "cdp" or (via == "auto" and (explicit_sel or bool(mapped)))
    if via not in ("auto", "cdp", "uia"):
        return {"ok": False, "error": f"bad via {via}"}
    if use_cdp:
        if not sel:
            return {"ok": False, "error": "cdp route needs selector or known web aid"}
        op = INTENT_CDP.get(intent)
        if not op:
            return {"ok": False, "error": f"unsupported cdp intent {intent}"}
        fields = {"sel": sel}
        if op == "cdp_fill":
            if value is None:
                return {"ok": False, "error": "fill needs --value"}
            fields["value"] = value
        return {"ok": True, "op": op, "via": "cdp", "fields": fields,
                "target": {"sel": sel, "intent": intent, "value": value}}
    op = INTENT_UA.get(intent)
    if not op:
        return {"ok": False, "error": f"unsupported uia intent {intent}"}
    fields = {}
    if op in ("setvalue", "type"):
        if value is None:
            return {"ok": False, "error": f"{intent} needs --value"}
        fields["text"] = value
    if op == "key":
        fields["vk"] = target
        if value is not None:
            fields["mods"] = value if isinstance(value, list) else [value]
        target = ""
    if target:
        if _looks_aid(target):
            fields["aid"] = target
        else:
            fields["name"] = target
    if role:
        fields["role"] = role
    if x is not None:
        fields["x"] = x
    if y is not None:
        fields["y"] = y
    return {"ok": True, "op": op, "via": "uia", "fields": fields,
            "target": {"intent": intent, "target": target, "value": value,
                       "role": role, "x": x, "y": y}}


OBSERVE_OPS = {"windows", "tree", "find", "children", "atpoint", "shot",
               "cdp_targets", "cdp_eval", "cdp_verify"}


def _rev(payload: dict) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def _drop_none(d: dict) -> dict:
    return {k: v for k, v in d.items() if v is not None}


def _slim_data(data):
    if data is None:
        return None
    try:
        s = json.dumps(data, ensure_ascii=False)
    except Exception:
        return {"unserializable": True}
    if len(s) <= 800:
        return data
    if isinstance(data, dict):
        return {"keys": sorted(data.keys())[:20], "bytes": len(s)}
    return {"type": type(data).__name__, "bytes": len(s)}


def read_state(hd: HiddenDesktop, tree_match: str | None = None,
               include_tree: bool = True, include_cdp: bool = True,
               tree_hwnd: int | None = None) -> dict:
    t0 = time.perf_counter()
    ops: list[str] = []
    w = hd.windows()
    ops.append("windows")
    windows = (w.get("data") or {}).get("windows", []) if w.get("ok") else []

    elements: list[dict] = []
    tree = None
    if include_tree and tree_match:
        tr = hd.tree(match=tree_match, hwnd=tree_hwnd)
        ops.append("uia_tree")
        d = tr.get("data") or {}
        items = d.get("items") or []
        tree = {"window": d.get("window"), "hwnd": d.get("hwnd"),
                "elements": d.get("elements")}
        for i, it in enumerate(items):
            ct = it.get("ct")
            elements.append({
                "eid": f"e{i}", "ct": ct, "role": CT_ROLE.get(ct, "Unknown"),
                "name": it.get("name"), "aid": it.get("aid"),
                "rect": it.get("rect"), "offscreen": bool(it.get("off")),
                "source": "uia"})

    cdp = None
    if include_cdp:
        tg = hd.cdp_targets()
        ops.append("cdp_targets")
        pages = (tg.get("data") or {}).get("pages", []) if tg.get("ok") else []
        cdp = {"pages": [{"title": p.get("title"), "url": p.get("url")}
                         for p in pages]}

    state = {
        "schema": STATE_SCHEMA,
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "desktop": DESKTOP,
        "revision": None,
        "windows": windows,
        "tree": tree,
        "elements": elements,
        "cdp": cdp,
        "events": [{"type": "read", "at_ms": 0}],
        "provenance": {"ops": ops, "ok": bool(w.get("ok"))},
        "read_ms": 0,
    }
    state["revision"] = _rev({"windows": windows, "elements": elements,
                              "cdp": cdp})
    state["read_ms"] = round((time.perf_counter() - t0) * 1000, 1)
    state["events"][0]["at_ms"] = state["read_ms"]
    return state


def compact_state(state: dict, max_elements: int = 80) -> dict:
    elements = state.get("elements") or []
    by_role: dict[str, int] = {}
    actionable = []
    for el in elements:
        role = el.get("role") or "Unknown"
        by_role[role] = by_role.get(role, 0) + 1
        if role in ACTIONABLE_ROLES or el.get("aid"):
            actionable.append({k: el.get(k) for k in
                               ("eid", "role", "name", "aid", "rect",
                                "offscreen", "source")})
    windows = state.get("windows") or []
    cdp = state.get("cdp") or {}
    pages = cdp.get("pages") or []
    return {
        "schema": "herness.screen-state-compact.v0",
        "revision": state.get("revision"),
        "desktop": state.get("desktop"),
        "read_ms": state.get("read_ms"),
        "window_count": len(windows),
        "windows": [{"hwnd": w.get("hwnd"), "name": w.get("name"),
                     "rect": w.get("rect")} for w in windows[:12]],
        "cdp": {"page_count": len(pages),
                "pages": [{"title": p.get("title"), "url": p.get("url")}
                          for p in pages[:8]]},
        "counts": {"elements": len(elements), "actionable": len(actionable),
                   "by_role": dict(sorted(by_role.items()))},
        "elements": actionable[:max_elements],
        "truncated": len(actionable) > max_elements,
        "unknowns": (["tree unavailable"] if not state.get("tree") else []) +
                    (["cdp unavailable"] if not state.get("cdp") else []),
    }


def _receipt(op: str, via: str, target: dict, r: dict) -> dict:
    ok = bool(r.get("ok"))
    rv = str(r.get("verdict") or "").upper()
    if op in OBSERVE_OPS:
        verdict = "OBSERVED" if ok else ("FAILED" if rv == "FAIL" else "UNKNOWN")
    else:
        verdict = "DISPATCHED" if ok else ("FAILED" if rv == "FAIL" else "UNKNOWN")
    return {
        "schema": RECEIPT_SCHEMA,
        "id": uuid.uuid4().hex[:8],
        "op": op, "via": via, "target": target,
        "dispatched_ms": r.get("ms", r.get("rtt_ms")),
        "ok": ok, "verdict": verdict,
        "response": {"verdict": r.get("verdict"), "error": r.get("error"),
                     "data": _slim_data(r.get("data"))},
    }


def _journal_receipt(rec: dict) -> None:
    try:
        import hashlib, json as _j, datetime as _dt
        from pathlib import Path as _P
        root = _P(__file__).resolve().parents[1]
        jdir = root / "lab" / "pc-control-vectors" / "journal"
        jdir.mkdir(parents=True, exist_ok=True)
        day = _dt.datetime.now().strftime("%Y%m%d")
        jfile = jdir / f"receipts-{day}.jsonl"
        mfile = jdir / f"receipts-{day}.manifest.json"
        prev = ""
        if mfile.exists():
            try:
                prev = _j.loads(mfile.read_text(encoding="utf-8")).get("last_hash", "")
            except Exception:
                prev = ""
        line = _j.dumps(rec, ensure_ascii=False, sort_keys=True)
        h = hashlib.sha256((prev + "\n" + line).encode("utf-8")).hexdigest()
        with jfile.open("a", encoding="utf-8") as f:
            f.write(_j.dumps({"hash": h, "prev": prev, "receipt": rec},
                             ensure_ascii=False) + "\n")
        cnt = sum(1 for _ in open(jfile, encoding="utf-8"))
        mfile.write_text(_j.dumps({"last_hash": h, "count": cnt},
                                  ensure_ascii=False), encoding="utf-8")
    except Exception as e:
        return {"ok": False, "error": f"journal_failed: {type(e).__name__}: {e}"}
    return {"ok": True}

def do_act(hd: HiddenDesktop, op: str, via: str | None = None,
           match: str | None = None, **fields) -> tuple[dict, dict]:
    via = via or ("cdp" if op.startswith("cdp_") else "uia")
    target = {k: v for k, v in fields.items()
              if k in ("aid", "name", "sel", "expr", "text", "value", "x", "y",
                       "hwnd", "url", "role")}
    if match:
        target["match"] = match
    if via == "cdp":
        if op == "cdp_fill":
            r = hd.cdp_fill(fields["sel"], fields["value"], match=match)
        elif op == "cdp_click":
            r = hd.cdp_click(fields["sel"], match=match)
        elif op in ("cdp_eval", "cdp_verify"):
            r = getattr(hd, op)(fields["expr"], match=match)
        elif op == "cdp_targets":
            r = hd.cdp_targets()
        elif op == "cdp_open":
            r = hd.cdp_open(fields["url"])
        else:
            r = {"ok": False, "verdict": "UNKNOWN",
                 "error": f"unsupported cdp op {op}"}
    else:
        kwargs = _drop_none({
            "aid": fields.get("aid"), "name": fields.get("name"),
            "match": match, "hwnd": fields.get("hwnd"),
            "x": fields.get("x"), "y": fields.get("y"),
            "vk": fields.get("vk"), "mods": fields.get("mods"),
            "role": fields.get("role"),
            "direction": fields.get("direction"),
            "amount": fields.get("amount")})
        if op == "type":
            kwargs.update(_drop_none({"enter": fields.get("enter"),
                                      "cps": fields.get("cps")}))
        if op in ("setvalue", "type"):
            kwargs["text"] = fields.get("text", fields.get("value", ""))
        if op in ("invoke", "setvalue", "toggle", "focus", "type", "select", "key",
                  "scroll", "expand", "collapse"):
            r = getattr(hd, op)(**kwargs)
        elif op == "click":
            r = hd.click(fields.get("x"), fields.get("y"), match=match,
                         hwnd=fields.get("hwnd"))
        elif op == "focus_window":
            r = hd.focus_window(match=match, hwnd=fields.get("hwnd"))
        elif op in OBSERVE_OPS:
            if op == "tree":
                r = hd.tree(match=match, hwnd=fields.get("hwnd"))
            elif op == "find":
                r = hd.find(aid=fields.get("aid"), name=fields.get("name"),
                            match=match, hwnd=fields.get("hwnd"))
            elif op == "children":
                r = hd.children(match=match, hwnd=fields.get("hwnd"))
            elif op == "atpoint":
                r = hd.atpoint(fields["x"], fields["y"], match=match,
                               hwnd=fields.get("hwnd"))
            elif op == "shot":
                r = hd.shot(fields["out"], match=match, hwnd=fields.get("hwnd"))
            else:
                r = getattr(hd, op)(**kwargs)
        else:
            r = {"ok": False, "verdict": "UNKNOWN",
                 "error": f"unsupported uia op {op}"}
    rec = _receipt(op, via, target, r)
    _journal_receipt(rec)
    return rec, r


def wait_expr(hd: HiddenDesktop, expr: str, contains: str | None = None,
              match: str | None = None, timeout: float = 5.0,
              interval: float = 0.1) -> dict:
    t0 = time.perf_counter()
    polls = 0
    last = None
    deadline = t0 + timeout
    while time.perf_counter() < deadline:
        r = hd.cdp_eval(expr, match=match)
        polls += 1
        last = r
        if r.get("ok"):
            value = (r.get("data") or {}).get("value")
            if contains is None or contains in str(value):
                return {"ok": True, "verdict": "VERIFIED", "polls": polls,
                        "waited_ms": round((time.perf_counter() - t0) * 1000, 1),
                        "value": _slim_data(value)}
        time.sleep(interval)
    return {"ok": False, "verdict": "TIMEOUT", "polls": polls,
            "waited_ms": round((time.perf_counter() - t0) * 1000, 1),
            "last": {"ok": (last or {}).get("ok"),
                     "error": (last or {}).get("error"),
                     "value": _slim_data(((last or {}).get("data") or {}).get("value"))}}


def wait_text(hd: HiddenDesktop, tree_match: str, needle: str,
              timeout: float = 5.0, interval: float = 0.2,
              include_cdp: bool = False, tree_hwnd: int | None = None) -> dict:
    t0 = time.perf_counter()
    polls = 0
    deadline = t0 + timeout
    last_revision = None
    while time.perf_counter() < deadline:
        st = read_state(hd, tree_match=tree_match, include_tree=True,
                        include_cdp=include_cdp, tree_hwnd=tree_hwnd)
        polls += 1
        last_revision = st.get("revision")
        comp = compact_state(st, max_elements=200)
        for el in comp.get("elements", []):
            name = str(el.get("name") or "")
            if needle in name:
                return {"ok": True, "verdict": "VERIFIED", "polls": polls,
                        "waited_ms": round((time.perf_counter() - t0) * 1000, 1),
                        "revision": last_revision,
                        "hit": {"eid": el.get("eid"), "role": el.get("role"),
                                "name": name, "aid": el.get("aid")}}
        time.sleep(interval)
    return {"ok": False, "verdict": "TIMEOUT", "polls": polls,
            "waited_ms": round((time.perf_counter() - t0) * 1000, 1),
            "last_revision": last_revision}


def wait_revision(hd: HiddenDesktop, tree_match: str, since: str,
                  timeout: float = 5.0, interval: float = 0.2,
                  include_cdp: bool = False,
                  tree_hwnd: int | None = None) -> dict:
    t0 = time.perf_counter()
    polls = 0
    deadline = t0 + timeout
    last = None
    while time.perf_counter() < deadline:
        st = read_state(hd, tree_match=tree_match, include_tree=True,
                        include_cdp=include_cdp, tree_hwnd=tree_hwnd)
        polls += 1
        last = st.get("revision")
        if last and last != since:
            return {"ok": True, "verdict": "VERIFIED", "polls": polls,
                    "waited_ms": round((time.perf_counter() - t0) * 1000, 1),
                    "since": since, "revision": last}
        time.sleep(interval)
    return {"ok": False, "verdict": "TIMEOUT", "polls": polls,
            "waited_ms": round((time.perf_counter() - t0) * 1000, 1),
            "since": since, "last_revision": last}


def _pct(vals: list[float], q: float) -> float | None:
    vals = sorted(v for v in vals if v is not None)
    if not vals:
        return None
    return round(vals[min(len(vals) - 1, int(len(vals) * q))], 1)


def bench_read(hd: HiddenDesktop, tree_match: str, runs: int = 10,
               include_cdp: bool = True) -> dict:
    read_ms, full_b, compact_b = [], [], []
    elements = 0
    for _ in range(runs):
        st = read_state(hd, tree_match=tree_match, include_tree=True,
                        include_cdp=include_cdp)
        comp = compact_state(st)
        read_ms.append(st.get("read_ms"))
        full_b.append(len(json.dumps(st, ensure_ascii=False)))
        compact_b.append(len(json.dumps(comp, ensure_ascii=False)))
        elements = max(elements, len(st.get("elements") or []))
    if elements == 0:
        return {"ok": False, "verdict": "FAIL", "runs": runs,
                "tree_match": tree_match, "include_cdp": include_cdp,
                "error": "tree unavailable or empty",
                "read_p50_ms": None, "read_p95_ms": None,
                "full_bytes_p50": None, "compact_bytes_p50": None,
                "compact_saving_pct": None}
    return {"ok": True, "verdict": "PASS", "runs": runs,
            "tree_match": tree_match, "include_cdp": include_cdp,
            "elements": elements,
            "read_p50_ms": _pct(read_ms, 0.5), "read_p95_ms": _pct(read_ms, 0.95),
            "full_bytes_p50": _pct(full_b, 0.5),
            "compact_bytes_p50": _pct(compact_b, 0.5),
            "compact_saving_pct": (round(100 * (1 - (_pct(compact_b, 0.5) or 0) /
                                                 max(1, _pct(full_b, 0.5) or 1)), 1)
                                   if _pct(full_b, 0.5) else None)}


def cmd_task_webapp_create_user(a) -> int:
    hd = HiddenDesktop(auto_spawn=True, timeout=60)
    user = a.user or f"live{uuid.uuid4().hex[:6]}"
    email = a.email or f"{user}@acme.io"
    t0 = time.perf_counter()

    before = read_state(hd, tree_match=a.uia_match, include_tree=True,
                        include_cdp=True)
    receipts = []
    specs = [
        ("cdp_fill", {"sel": "#uname", "value": user}),
        ("cdp_fill", {"sel": "#email", "value": email}),
        ("cdp_click", {"sel": "#create"}),
    ]
    for op, fields in specs:
        rec, _raw = do_act(hd, op, via="cdp", match=a.match, **fields)
        receipts.append(rec)

    wait = wait_expr(hd, "document.getElementById('users').innerText",
                     contains=user, match=a.match, timeout=a.timeout,
                     interval=a.interval)
    final = hd.cdp_verify("document.getElementById('users').innerText",
                          match=a.match)
    table = str((final.get("data") or {}).get("value", ""))
    has_user = user in table
    has_email = email in table
    verified = bool(wait.get("verdict") == "VERIFIED" and has_user and has_email)

    after = read_state(hd, tree_match=a.uia_match, include_tree=True,
                       include_cdp=True)
    acts_ok = all(r.get("ok") for r in receipts)
    if verified:
        verdict = "PASS"
    elif acts_ok and final.get("ok") and not (has_user or has_email):
        verdict = "FAIL"
    else:
        verdict = "UNKNOWN"

    out = {
        "schema": TASK_SCHEMA,
        "task": "webapp-create-user via ScreenState v0 read/act/wait",
        "user": user, "email": email,
        "verdict": verdict,
        "total_ms": round((time.perf_counter() - t0) * 1000, 1),
        "states": {"before": before, "after": after},
        "receipts": receipts,
        "wait": wait,
        "verify": {"ok": final.get("ok"), "verdict": final.get("verdict"),
                   "ms": final.get("ms"), "rtt_ms": final.get("rtt_ms"),
                   "error": final.get("error"),
                   "contains_user": has_user, "contains_email": has_email,
                   "table_tail": table[-300:]},
    }
    dest = Path(a.out) if a.out else ROOT / "lab" / "demo" / "live_desktop_result.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1),
                    encoding="utf-8")
    print(json.dumps({"verdict": verdict, "total_ms": out["total_ms"],
                      "user": user, "out": str(dest)}, ensure_ascii=False))
    return 0 if verdict == "PASS" else 1


def cmd_task_webapp_create_user_uia(a) -> int:
    hd = HiddenDesktop(auto_spawn=True, timeout=60)
    user = a.user or f"uia{uuid.uuid4().hex[:6]}"
    email = a.email or f"{user}@acme.io"
    t0 = time.perf_counter()

    before = read_state(hd, tree_match=a.uia_match, include_tree=True,
                        include_cdp=True)
    receipts = []
    specs = [
        ("setvalue", {"aid": "uname", "text": user}),
        ("setvalue", {"aid": "email", "text": email}),
        ("invoke", {"aid": "create"}),
    ]
    for op, fields in specs:
        rec, _raw = do_act(hd, op, via="uia", match=a.uia_match, **fields)
        receipts.append(rec)

    wait = wait_expr(hd, "document.getElementById('users').innerText",
                     contains=user, match=a.match, timeout=a.timeout,
                     interval=a.interval)
    final = hd.cdp_verify("document.getElementById('users').innerText",
                          match=a.match)
    table = str((final.get("data") or {}).get("value", ""))
    has_user = user in table
    has_email = email in table
    verified = bool(wait.get("verdict") == "VERIFIED" and has_user and has_email)
    after = read_state(hd, tree_match=a.uia_match, include_tree=True,
                       include_cdp=True)
    acts_ok = all(r.get("ok") for r in receipts)
    if verified:
        verdict = "PASS"
    elif acts_ok and final.get("ok") and not (has_user or has_email):
        verdict = "FAIL"
    else:
        verdict = "UNKNOWN"

    out = {
        "schema": TASK_SCHEMA,
        "task": "webapp-create-user via ScreenState v0 read/act/wait (UIA act)",
        "user": user, "email": email,
        "verdict": verdict,
        "total_ms": round((time.perf_counter() - t0) * 1000, 1),
        "states": {"before": before, "after": after},
        "receipts": receipts,
        "wait": wait,
        "verify": {"ok": final.get("ok"), "verdict": final.get("verdict"),
                   "ms": final.get("ms"), "rtt_ms": final.get("rtt_ms"),
                   "error": final.get("error"),
                   "contains_user": has_user, "contains_email": has_email,
                   "table_tail": table[-300:]},
    }
    dest = Path(a.out) if a.out else ROOT / "lab" / "demo" / "live_desktop_webapp_uia_result.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1),
                    encoding="utf-8")
    print(json.dumps({"verdict": verdict, "total_ms": out["total_ms"],
                      "user": user, "out": str(dest)}, ensure_ascii=False))
    return 0 if verdict == "PASS" else 1


def cmd_task_notepad_setvalue(a) -> int:
    hd = HiddenDesktop(auto_spawn=True, timeout=60)
    text = a.text or "hello-from-live-desktop"
    expected = f"{len(text)} СЃРёРјРІРѕР»"
    t0 = time.perf_counter()

    hwnd = _ensure_notepad(hd, a.match)
    before = read_state(hd, tree_match=a.match, include_tree=True,
                        include_cdp=False, tree_hwnd=hwnd)
    rec, _raw = do_act(hd, "setvalue", via="uia", match=a.match,
                       name=a.name, text=text, hwnd=hwnd)
    wait = wait_text(hd, a.match, needle=expected, timeout=a.timeout,
                     interval=a.interval, include_cdp=False, tree_hwnd=hwnd)
    after = read_state(hd, tree_match=a.match, include_tree=True,
                       include_cdp=False, tree_hwnd=hwnd)

    verified = bool(rec.get("ok") and wait.get("verdict") == "VERIFIED")
    if verified:
        verdict = "PASS"
    elif rec.get("ok") and wait.get("verdict") == "TIMEOUT":
        verdict = "FAIL"
    else:
        verdict = "UNKNOWN"

    out = {
        "schema": TASK_SCHEMA,
        "task": "notepad-setvalue via ScreenState v0 read/act/wait",
        "match": a.match, "name": a.name, "text": text,
        "expected_status": expected,
        "verdict": verdict,
        "total_ms": round((time.perf_counter() - t0) * 1000, 1),
        "states": {"before": before, "after": after},
        "receipt": rec,
        "wait": wait,
    }
    dest = Path(a.out) if a.out else ROOT / "lab" / "demo" / "live_desktop_notepad_result.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1),
                    encoding="utf-8")
    print(json.dumps({"verdict": verdict, "total_ms": out["total_ms"],
                      "expected_status": expected, "out": str(dest)},
                     ensure_ascii=False))
    return 0 if verdict == "PASS" else 1


def _count_role(state: dict, role: str) -> int:
    return sum(1 for el in (state.get("elements") or [])
               if el.get("role") == role)


def _notepad_windows(hd: HiddenDesktop, match: str) -> list[dict]:
    r = hd.windows()
    ws = ((r.get("data") or {}).get("windows") or []) if r.get("ok") else []
    nl = match.lower()
    return [w for w in ws
            if nl in str(w.get("name") or "").lower()
            and "popuphost" not in str(w.get("name") or "").lower()]


def _notepad_tab_count(hd: HiddenDesktop, match: str, hwnd: int,
                       timeout: float = 2.0) -> tuple[int, dict]:
    deadline = time.perf_counter() + timeout
    st: dict = {}
    while time.perf_counter() < deadline:
        st = read_state(hd, tree_match=match, include_tree=True,
                        include_cdp=False, tree_hwnd=hwnd)
        n = _count_role(st, "TabItem")
        if n or (st.get("elements") and
                 (st.get("tree") or {}).get("hwnd") == hwnd):
            return n, st
        time.sleep(0.15)
    return 0, st


def _ensure_notepad(hd: HiddenDesktop, match: str) -> int:
    """Р’РѕР·РІСЂР°С‰Р°РµС‚ hwnd РѕРєРЅР° Р‘Р»РѕРєРЅРѕС‚, СЃРѕР·РґР°РІР°СЏ РµРіРѕ, РµСЃР»Рё РµРіРѕ РЅРµС‚ (С‡РёСЃС‚С‹Р№
    РґРµСЃРєС‚РѕРї). РќСѓР¶РЅРѕ, С‡С‚РѕР±С‹ Р·Р°РґР°С‡Рё setvalue/dialog/open/save СЂР°Р±РѕС‚Р°Р»Рё Рё РёР·
    РїСѓСЃС‚РѕРіРѕ СЃРѕСЃС‚РѕСЏРЅРёСЏ (HANDOFF В§7 step 1: В«РѕСЃС‚Р°РІРёС‚СЊ РѕРґРЅРѕ РѕРєРЅРѕВ» вЂ” РЅРѕ Р»СѓС‡С€Рµ,
    С‡С‚РѕР±С‹ Р·Р°РґР°С‡Р° СЃР°РјР° РіР°СЂР°РЅС‚РёСЂРѕРІР°Р»Р° РѕРєРЅРѕ)."""
    r = hd.windows()
    ws = ((r.get("data") or {}).get("windows") or []) if r.get("ok") else []
    nl = match.lower()
    for w in ws:
        name = str(w.get("name") or "").lower()
        if nl in name and "popuphost" not in name:
            return int(w.get("hwnd") or 0)
    hd.launch("notepad.exe")
    deadline = time.perf_counter() + 10.0
    while time.perf_counter() < deadline:
        r = hd.windows()
        ws = ((r.get("data") or {}).get("windows") or []) if r.get("ok") else []
        for w in ws:
            name = str(w.get("name") or "").lower()
            if nl in name and "popuphost" not in name:
                return int(w.get("hwnd") or 0)
        time.sleep(0.2)
    return 0


def _choose_notepad(hd: HiddenDesktop, match: str) -> tuple[dict | None, dict]:
    def best(cands: list[dict]) -> tuple[dict | None, int, dict]:
        bw, bn, bs = None, None, {}
        for w in cands:
            h = int(w.get("hwnd") or 0)
            n, st = _notepad_tab_count(hd, match, h)
            if bw is None or n < bn:
                bw, bn, bs = w, n, st
        return bw, bn or 0, bs

    cands = _notepad_windows(hd, match)
    before = {int(w.get("hwnd") or 0) for w in cands}
    w, n, st = best(cands)
    if w is not None and n <= 2:
        return w, st
    hd.launch("notepad.exe")
    time.sleep(0.6)
    cands2 = _notepad_windows(hd, match)
    new = [w for w in cands2 if int(w.get("hwnd") or 0) not in before]
    w2, n2, st2 = best(new or cands2)
    if w2 is not None:
        return w2, st2
    return w, st


def _close_notepads(hd: HiddenDesktop, match: str) -> int:
    """Р—Р°РєСЂС‹РІР°РµС‚ РІСЃРµ РѕРєРЅР° Notepad (best effort). РЎ РѕРєРЅР°РјРё Р±РµР· РёР·РјРµРЅРµРЅРёР№
    WM_CLOSE Р·Р°РєСЂС‹РІР°РµС‚; СЃ РЅРµР·Р°РїРѕРјРЅРµРЅРЅС‹РјРё РёР·РјРµРЅРµРЅРёСЏРјРё РјРѕР¶РµС‚ РЅРµ Р·Р°РєСЂС‹С‚СЊСЃСЏ вЂ”
    РЅРѕ РјС‹ РїРѕС‚РѕРј РІСЃС‘ СЂР°РІРЅРѕ Р±РµСЂС‘Рј РќРћР’РћР• РѕРєРЅРѕ РїРѕСЃР»Рµ launch."""
    r = hd.windows()
    ws = ((r.get("data") or {}).get("windows") or []) if r.get("ok") else []
    nl = match.lower()
    n = 0
    for w in ws:
        name = str(w.get("name") or "").lower()
        if nl in name and "popuphost" not in name:
            hd.close(hwnd=int(w.get("hwnd") or 0))
            n += 1
    if n:
        time.sleep(0.8)
    return n


def cmd_task_notepad_new_tab(a) -> int:
    hd = HiddenDesktop(auto_spawn=True, timeout=60)
    t0 = time.perf_counter()

    # РЎРІРµР¶Р°СЏ Notepad-СЃРµСЃСЃРёСЏ: Р·Р°РєСЂС‹С‚СЊ РІСЃРµ РѕРєРЅР°, Р·Р°РїСѓСЃС‚РёС‚СЊ notepad.exe,
    # РІР·СЏС‚СЊ РќРћР’РћР• РѕРєРЅРѕ (РЅРµ Р·Р°РІРёСЃСЏС‰РµРµ РѕС‚ РІРѕСЃСЃС‚Р°РЅРѕРІР»РµРЅРЅРѕР№ РјРЅРѕРіРѕ-РІРєР»Р°РґРѕС‡РЅРѕР№
    # СЃРµСЃСЃРёРё, РіРґРµ AddButton РјРѕР¶РµС‚ Р±С‹С‚СЊ no-op вЂ” СЃРј. HANDOFF В§7 step 2).
    pre = hd.windows()
    pre_windows = ((pre.get("data") or {}).get("windows") or []) if pre.get("ok") else []
    pre_hwns = {int(w.get("hwnd") or 0) for w in pre_windows
                if a.match.lower() in str(w.get("name") or "").lower()
                and "popuphost" not in str(w.get("name") or "").lower()}
    _close_notepads(hd, a.match)
    hd.launch("notepad.exe")
    time.sleep(1.0)

    chosen = None
    before = {}
    deadline = time.perf_counter() + a.timeout
    while time.perf_counter() < deadline:
        ws = ((hd.windows().get("data") or {}).get("windows") or [])
        for w in ws:
            h = int(w.get("hwnd") or 0)
            if h in pre_hwns:
                continue
            name = str(w.get("name") or "").lower()
            if a.match.lower() in name and "popuphost" not in name:
                n, st = _notepad_tab_count(hd, a.match, h)
                chosen, before = w, st
                break
        if chosen is not None:
            break
        time.sleep(a.interval)

    if chosen is None:
        # fallback: Р»СЋР±РѕРµ РѕРєРЅРѕ Notepad
        chosen = _window_named(hd, a.match)
        if chosen is not None:
            before = read_state(hd, tree_match=a.match, include_tree=True,
                               include_cdp=False,
                               tree_hwnd=int(chosen.get("hwnd") or 0))

    hwnd = int((chosen or {}).get("hwnd") or 0)
    max_rec = None
    if chosen is not None:
        if any(el.get("role") == "Button" and el.get("name") == "Р Р°Р·РІРµСЂРЅСѓС‚СЊ"
               for el in (before.get("elements") or [])):
            max_rec, _ = do_act(hd, "invoke", via="uia", match=a.match,
                                name="Р Р°Р·РІРµСЂРЅСѓС‚СЊ", hwnd=hwnd)
            wait_revision(hd, a.match, since=before.get("revision"),
                          timeout=a.timeout, interval=a.interval,
                          include_cdp=False, tree_hwnd=hwnd)
            before = read_state(hd, tree_match=a.match, include_tree=True,
                                include_cdp=False, tree_hwnd=hwnd)
            hwnd = (before.get("tree") or {}).get("hwnd") or hwnd
    rec, _raw = do_act(hd, "invoke", via="uia", match=a.match, aid=a.aid,
                       hwnd=hwnd)
    wait = wait_revision(hd, a.match, since=before.get("revision"),
                        timeout=a.timeout, interval=a.interval,
                        include_cdp=False, tree_hwnd=hwnd)
    after = None
    for _ in range(4):
        after = read_state(hd, tree_match=a.match, include_tree=True,
                           include_cdp=False, tree_hwnd=hwnd)
        if after.get("elements"):
            break
        time.sleep(0.25)
    if after is None:
        after = read_state(hd, tree_match=a.match, include_tree=True,
                          include_cdp=False, tree_hwnd=hwnd)

    before_tabs = _count_role(before, "TabItem")
    after_tabs = _count_role(after, "TabItem")
    grew = after_tabs > before_tabs
    verified = bool(rec.get("ok") and wait.get("verdict") == "VERIFIED" and grew)
    if verified:
        verdict = "PASS"
    elif rec.get("ok") and (wait.get("verdict") == "TIMEOUT" or not grew):
        verdict = "FAIL"
    else:
        verdict = "UNKNOWN"

    # РѕСЃС‚Р°РІРёС‚СЊ СЃРІРµР¶РµРµ РѕРєРЅРѕ РѕС‚РєСЂС‹С‚С‹Рј: СЃР»РµРґСѓСЋС‰Р°СЏ Р·Р°РґР°С‡Р° window-focus Рё
    # act-intent-native РЅСѓР¶РґР°СЋС‚СЃСЏ РІ РѕРєРЅРµ Р‘Р»РѕРєРЅРѕС‚ (РїРѕСЂСЏРґРѕРє РІ suite:
    # notepad-*/window-focus -> notepad-newtab -> act-intent-native).
    # РЎР°РјРѕР·Р°РІРµСЂС€РµРЅРёРµ (Р·Р°РєСЂС‹С‚РёРµ) вЂ” РїСЂРё РїРѕРІС‚РѕСЂРЅРѕРј Р·Р°РїСѓСЃРєРµ Р·Р°РґР°С‡Рё (РѕРЅР° СЃРЅРѕРІР°
    # Р·Р°РєСЂРѕРµС‚ РІСЃРµ Рё СЃРѕР·РґР°СЃС‚ СЃРІРµР¶РµРµ).
    cleanup = None
    closed_fresh = False

    out = {
        "schema": TASK_SCHEMA,
        "task": "notepad-new-tab via ScreenState v0 read/act/wait-revision",
        "match": a.match, "aid": a.aid,
        "hwnd": hwnd,
        "window": (chosen or {}).get("name"),
        "verdict": verdict,
        "total_ms": round((time.perf_counter() - t0) * 1000, 1),
        "tab_items": {"before": before_tabs, "after": after_tabs},
        "states": {"before": before, "after": after},
        "receipt": rec,
        "maximize": max_rec,
        "wait": wait,
        "cleanup": cleanup,
        "fresh_window_closed": closed_fresh,
    }
    dest = Path(a.out) if a.out else ROOT / "lab" / "demo" / "live_desktop_notepad_newtab_result.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1),
                    encoding="utf-8")
    print(json.dumps({"verdict": verdict, "total_ms": out["total_ms"],
                      "tab_items": out["tab_items"], "out": str(dest)},
                     ensure_ascii=False))
    return 0 if verdict == "PASS" else 1


def cmd_task_window_focus_cycle(a) -> int:
    hd = HiddenDesktop(auto_spawn=True, timeout=60)
    t0 = time.perf_counter()
    # РіР°СЂР°РЅС‚РёСЂСѓРµРј РѕР±Р° РѕРєРЅР° (Р‘Р»РѕРєРЅРѕС‚ + charmap), РёРЅР°С‡Рµ focus-window UNKNOWN
    # РёР· С‡РёСЃС‚РѕРіРѕ РґРµСЃРєС‚РѕРїР° (HANDOFF В§7 step 1).
    _ensure_notepad(hd, a.match)
    if not _window_named(hd, a.other):
        hd.launch("charmap.exe")
        time.sleep(1.0)
    seq = [a.match, a.other, a.match]
    receipts, zs = [], []
    for m in seq:
        rec, raw = do_act(hd, "focus_window", via="uia", match=m)
        receipts.append(rec)
        zs.append(((raw.get("data") or {}).get("z_index")))
    ok = all(r.get("ok") for r in receipts)
    z_a1, z_b, z_a2 = zs
    verified = bool(ok and z_a1 is not None and z_b is not None
                    and z_a2 is not None and z_a2 < z_b)
    if verified:
        verdict = "PASS"
    elif ok:
        verdict = "FAIL"
    else:
        verdict = "UNKNOWN"
    out = {
        "schema": TASK_SCHEMA,
        "task": "window-focus-cycle via ScreenState v0 act + z-order verify",
        "match": a.match, "other": a.other, "sequence": seq,
        "z_index": zs, "verdict": verdict,
        "total_ms": round((time.perf_counter() - t0) * 1000, 1),
        "receipts": receipts,
    }
    dest = Path(a.out) if a.out else ROOT / "lab" / "demo" / "live_desktop_window_focus_result.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1),
                    encoding="utf-8")
    print(json.dumps({"verdict": verdict, "total_ms": out["total_ms"],
                      "z_index": zs, "out": str(dest)}, ensure_ascii=False))
    return 0 if verdict == "PASS" else 1


def cmd_task_webapp_new_tab(a) -> int:
    hd = HiddenDesktop(auto_spawn=True, timeout=60)
    marker = f"live-{uuid.uuid4().hex[:8]}"
    url = f"about:blank#{marker}"
    t0 = time.perf_counter()

    before = hd.cdp_targets()
    before_pages = ((before.get("data") or {}).get("pages") or [])
    rec, _raw = do_act(hd, "cdp_open", via="cdp", url=url)

    deadline = time.perf_counter() + a.timeout
    polls = 0
    hit = None
    while time.perf_counter() < deadline:
        cur = hd.cdp_targets()
        polls += 1
        pages = ((cur.get("data") or {}).get("pages") or [])
        hit = next((p for p in pages if marker in str(p.get("url") or "")), None)
        if hit:
            break
        time.sleep(a.interval)
    final = hd.cdp_targets()
    pages = ((final.get("data") or {}).get("pages") or [])
    hit = hit or next((p for p in pages if marker in str(p.get("url") or "")), None)
    cleanup = hd.cdp_activate(match="webapp")
    verified = bool(rec.get("ok") and hit)
    if verified:
        verdict = "PASS"
    elif rec.get("ok"):
        verdict = "FAIL"
    else:
        verdict = "UNKNOWN"

    out = {
        "schema": TASK_SCHEMA,
        "task": "webapp-new-tab via ScreenState v0 act + CDP targets verify",
        "marker": marker, "url": url,
        "pages": {"before": len(before_pages), "after": len(pages)},
        "hit": hit, "polls": polls,
        "verdict": verdict,
        "total_ms": round((time.perf_counter() - t0) * 1000, 1),
        "receipt": rec,
        "cleanup": cleanup,
    }
    dest = Path(a.out) if a.out else ROOT / "lab" / "demo" / "live_desktop_webapp_newtab_result.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1),
                    encoding="utf-8")
    print(json.dumps({"verdict": verdict, "total_ms": out["total_ms"],
                      "pages": out["pages"], "out": str(dest)},
                     ensure_ascii=False))
    return 0 if verdict == "PASS" else 1


def _window_named(hd: HiddenDesktop, needle: str,
                  exclude_hwnd: int | None = None) -> dict | None:
    r = hd.windows()
    ws = ((r.get("data") or {}).get("windows") or []) if r.get("ok") else []
    nl = needle.lower()
    for w in ws:
        if exclude_hwnd is not None and int(w.get("hwnd") or 0) == exclude_hwnd:
            continue
        if nl in str(w.get("name") or "").lower():
            return w
    return None


def _window_alive(hd: HiddenDesktop, hwnd: int) -> bool:
    r = hd.windows()
    ws = ((r.get("data") or {}).get("windows") or []) if r.get("ok") else []
    return any(int(w.get("hwnd") or 0) == int(hwnd) for w in ws)


def _window_new_named(hd: HiddenDesktop, needle: str,
                      exclude_hwns: set[int], timeout: float,
                      interval: float) -> dict | None:
    deadline = time.perf_counter() + timeout
    nl = needle.lower()
    while time.perf_counter() < deadline:
        r = hd.windows()
        ws = ((r.get("data") or {}).get("windows") or []) if r.get("ok") else []
        for w in ws:
            h = int(w.get("hwnd") or 0)
            if h in exclude_hwns:
                continue
            if nl in str(w.get("name") or "").lower():
                return w
        time.sleep(interval)
    return None


def _find_item_scrolled(hd, match, hwnd, needle, max_scrolls=12, interval=0.4):
    t0 = time.perf_counter()
    polls = 0
    seen_names = set()
    for scroll in range(max_scrolls + 1):
        polls += 1
        r = hd.tree(match=match, hwnd=hwnd)
        items = (r.get('data') or {}).get('items') or []
        for it in items:
            name = str(it.get('name') or '')
            if needle.lower() in name.lower():
                return {'ok': True, 'verdict': 'VERIFIED', 'polls': polls,
                        'value': name,
                        'waited_ms': round((time.perf_counter() - t0) * 1000, 1)}
        current_names = frozenset(str(it.get('name') or '') for it in items)
        if current_names and current_names == seen_names:
            break
        seen_names = current_names
        if scroll < max_scrolls:
            hd.focus_window(match=match, hwnd=hwnd)
            time.sleep(0.1)
            hd.key(0x22, match=match, hwnd=hwnd)
            time.sleep(interval)
    return {'ok': False, 'verdict': 'TIMEOUT', 'polls': polls,
            'value': None,
            'waited_ms': round((time.perf_counter() - t0) * 1000, 1)}


def cmd_task_notepad_file_dialog(a) -> int:
    hd = HiddenDesktop(auto_spawn=True, timeout=60)
    t0 = time.perf_counter()

    hwnd = _ensure_notepad(hd, a.match)
    before = read_state(hd, tree_match=a.match, include_tree=True,
                        include_cdp=False, tree_hwnd=hwnd)
    receipts = []

    rec, _ = do_act(hd, "invoke", via="uia", match=a.match, aid=a.aid,
                    hwnd=hwnd)
    receipts.append(rec)
    menu_wait = wait_text(hd, a.match, needle=a.item,
                          timeout=a.timeout, interval=a.interval,
                          include_cdp=False, tree_hwnd=hwnd)
    rec, _ = do_act(hd, "invoke", via="uia", match=a.match,
                    name=a.item, hwnd=hwnd)
    receipts.append(rec)
    dialog = None
    deadline = time.perf_counter() + a.timeout
    polls = 0
    while time.perf_counter() < deadline:
        polls += 1
        dialog = _window_named(hd, a.dialog_match, exclude_hwnd=hwnd)
        if dialog:
            break
        time.sleep(a.interval)

    dialog_state = None
    controls = {"filename_edit": False, "action_buttons": False}
    if dialog:
        dialog_state = read_state(hd, tree_match=a.dialog_match,
                                  include_tree=True, include_cdp=False,
                                  tree_hwnd=int(dialog.get("hwnd") or 0))
        comp = compact_state(dialog_state, max_elements=300)
        for el in comp.get("elements", []):
            role, name = el.get("role"), str(el.get("name") or "")
            if role == "Edit" and "РРјСЏ С„Р°Р№Р»Р°" in name:
                controls["filename_edit"] = True
            if role == "Button" and name in ("РЎРѕС…СЂР°РЅРёС‚СЊ", "РћС‚РєСЂС‹С‚СЊ", "РћС‚РјРµРЅР°"):
                controls["action_buttons"] = True

    cleanup = None
    closed = False
    if dialog:
        dialog_hwnd = int(dialog.get("hwnd") or 0)
        cleanup = hd.close(hwnd=dialog_hwnd)
        deadline = time.perf_counter() + a.timeout
        while time.perf_counter() < deadline:
            if _window_named(hd, a.dialog_match,
                             exclude_hwnd=hwnd) is None:
                closed = True
                break
            time.sleep(a.interval)

    acts_ok = all(r.get("ok") for r in receipts)
    controls_ok = all(controls.values())
    verified = bool(acts_ok and menu_wait.get("verdict") == "VERIFIED"
                    and dialog and controls_ok and closed)
    if verified:
        verdict = "PASS"
    elif acts_ok:
        verdict = "FAIL"
    else:
        verdict = "UNKNOWN"

    out = {
        "schema": TASK_SCHEMA,
        "task": "notepad-file-dialog via ScreenState v0 menu->dialog->cancel",
        "match": a.match, "aid": a.aid, "dialog_match": a.dialog_match,
        "verdict": verdict,
        "total_ms": round((time.perf_counter() - t0) * 1000, 1),
        "hwnd": hwnd, "dialog": dialog, "dialog_polls": polls,
        "controls": controls,
        "states": {"before": before, "dialog": dialog_state},
        "receipts": receipts,
        "menu_wait": menu_wait,
        "cleanup": cleanup,
    }
    dest = Path(a.out) if a.out else ROOT / "lab" / "demo" / "live_desktop_notepad_savedialog_result.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1),
                    encoding="utf-8")
    print(json.dumps({"verdict": verdict, "total_ms": out["total_ms"],
                      "dialog": (dialog or {}).get("name"),
                      "controls": controls, "out": str(dest)},
                     ensure_ascii=False))
    return 0 if verdict == "PASS" else 1


def cmd_task_notepad_open_file(a) -> int:
    hd = HiddenDesktop(auto_spawn=True, timeout=60)
    t0 = time.perf_counter()
    target = Path(a.file) if a.file else ROOT / "lab" / "demo" / "live_open_target.txt"
    target.parent.mkdir(parents=True, exist_ok=True)
    marker = a.marker or f"open-{uuid.uuid4().hex[:8]}"
    target.write_text(marker + "\n", encoding="utf-8")
    path_str = str(target)

    hwnd = _ensure_notepad(hd, a.match)
    before = read_state(hd, tree_match=a.match, include_tree=True,
                        include_cdp=False, tree_hwnd=hwnd)
    receipts = []

    rec, _ = do_act(hd, "invoke", via="uia", match=a.match, aid=a.aid,
                    hwnd=hwnd)
    receipts.append(rec)
    menu_wait = wait_text(hd, a.match, needle=a.item,
                          timeout=a.timeout, interval=a.interval,
                          include_cdp=False, tree_hwnd=hwnd)
    rec, _ = do_act(hd, "invoke", via="uia", match=a.match,
                    name=a.item, hwnd=hwnd)
    receipts.append(rec)
    dialog = None
    deadline = time.perf_counter() + a.timeout
    polls = 0
    while time.perf_counter() < deadline:
        polls += 1
        dialog = _window_named(hd, a.dialog_match, exclude_hwnd=hwnd)
        if dialog:
            break
        time.sleep(a.interval)

    dialog_state = None
    filename_aid = None
    if dialog:
        dialog_hwnd = int(dialog.get("hwnd") or 0)
        dialog_state = read_state(hd, tree_match=a.dialog_match,
                                  include_tree=True, include_cdp=False,
                                  tree_hwnd=dialog_hwnd)
        comp = compact_state(dialog_state, max_elements=300)
        filename_el = None
        open_candidates = []
        for el in comp.get("elements", []):
            role, name, aid = el.get("role"), str(el.get("name") or ""), el.get("aid")
            if filename_el is None and role == "Edit" and "РРјСЏ С„Р°Р№Р»Р°" in name:
                filename_el = el
            if role == "Button" and name == "РћС‚РєСЂС‹С‚СЊ" and el.get("rect"):
                open_candidates.append(el)
        open_el = next((e for e in open_candidates if e.get("aid") == "1"), None)
        if open_el is None and open_candidates:
            open_el = max(open_candidates,
                          key=lambda e: ((e["rect"][2] - e["rect"][0]) *
                                         (e["rect"][3] - e["rect"][1])))

        def _center(el):
            r = el.get("rect") or [0, 0, 0, 0]
            return ((r[0] + r[2]) / 2.0, (r[1] + r[3]) / 2.0)

        if filename_el:
            filename_aid = filename_el.get("aid") or "xy"
            fx, fy = _center(filename_el)
            rec, _ = do_act(hd, "setvalue", via="uia", match=a.dialog_match,
                            x=fx, y=fy, text=path_str, hwnd=dialog_hwnd)
            receipts.append(rec)
            time.sleep(0.5)
        if open_el:
            ox, oy = _center(open_el)
            rec, _ = do_act(hd, "invoke", via="uia", match=a.dialog_match,
                            x=ox, y=oy, hwnd=dialog_hwnd)
            receipts.append(rec)

    title_hit = None
    dialog_closed = False
    deadline = time.perf_counter() + a.timeout
    while time.perf_counter() < deadline:
        if dialog and _window_named(hd, a.dialog_match,
                                    exclude_hwnd=hwnd) is None:
            dialog_closed = True
        r = hd.windows()
        ws = ((r.get("data") or {}).get("windows") or []) if r.get("ok") else []
        title_hit = next((w for w in ws
                          if target.name in str(w.get("name") or "")), None)
        if title_hit and (not dialog or dialog_closed):
            break
        time.sleep(a.interval)

    acts_ok = all(r.get("ok") for r in receipts if r)
    verified = bool(acts_ok and menu_wait.get("verdict") == "VERIFIED"
                    and dialog and filename_aid and title_hit and dialog_closed)
    if verified:
        verdict = "PASS"
    elif acts_ok:
        verdict = "FAIL"
    else:
        verdict = "UNKNOWN"

    out = {
        "schema": TASK_SCHEMA,
        "task": "notepad-open-file via ScreenState v0 dialog->open->title verify",
        "match": a.match, "item": a.item, "dialog_match": a.dialog_match,
        "target": path_str, "marker": marker, "filename_aid": filename_aid,
        "verdict": verdict,
        "total_ms": round((time.perf_counter() - t0) * 1000, 1),
        "hwnd": hwnd, "dialog": dialog, "dialog_polls": polls,
        "title_hit": title_hit, "dialog_closed": dialog_closed,
        "states": {"before": before, "dialog": dialog_state},
        "receipts": receipts,
        "menu_wait": menu_wait,
    }
    dest = Path(a.out) if a.out else ROOT / "lab" / "demo" / "live_desktop_notepad_openfile_result.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1),
                    encoding="utf-8")
    print(json.dumps({"verdict": verdict, "total_ms": out["total_ms"],
                      "target": target.name, "title": (title_hit or {}).get("name"),
                      "dialog_closed": dialog_closed, "out": str(dest)},
                     ensure_ascii=False))
    return 0 if verdict == "PASS" else 1


def cmd_task_notepad_save_file(a) -> int:
    hd = HiddenDesktop(auto_spawn=True, timeout=60)
    t0 = time.perf_counter()
    t_epoch = time.time()
    target = Path(a.file) if a.file else ROOT / "lab" / "demo" / f"live_save_{uuid.uuid4().hex[:8]}.txt"
    target.parent.mkdir(parents=True, exist_ok=True)
    marker = a.marker or f"save-{uuid.uuid4().hex[:8]}"
    path_str = str(target)
    target_existed = target.exists()

    hwnd = _ensure_notepad(hd, a.match)
    before = read_state(hd, tree_match=a.match, include_tree=True,
                        include_cdp=False, tree_hwnd=hwnd)
    receipts = []

    rec, _ = do_act(hd, "setvalue", via="uia", match=a.match,
                    name=a.editor, hwnd=hwnd, text=marker)
    receipts.append(rec)
    rec, _ = do_act(hd, "invoke", via="uia", match=a.match, aid=a.aid,
                    hwnd=hwnd)
    receipts.append(rec)
    menu_wait = wait_text(hd, a.match, needle=a.item,
                          timeout=a.timeout, interval=a.interval,
                          include_cdp=False, tree_hwnd=hwnd)
    rec, _ = do_act(hd, "invoke", via="uia", match=a.match,
                    name=a.item, hwnd=hwnd)
    receipts.append(rec)

    dialog = None
    deadline = time.perf_counter() + a.timeout
    polls = 0
    while time.perf_counter() < deadline:
        polls += 1
        dialog = _window_named(hd, a.dialog_match, exclude_hwnd=hwnd)
        if dialog:
            break
        time.sleep(a.interval)

    dialog_state = None
    filename_aid = None
    save_aid = None
    filename_el = None
    save_el = None
    dialog_controls = {"filename_edit": False, "save_button": False}
    if dialog:
        dialog_hwnd = int(dialog.get("hwnd") or 0)
        dialog_state = read_state(hd, tree_match=a.dialog_match,
                                  include_tree=True, include_cdp=False,
                                  tree_hwnd=dialog_hwnd)
        comp = compact_state(dialog_state, max_elements=300)
        save_candidates = []
        for el in comp.get("elements", []):
            role, name = el.get("role"), str(el.get("name") or "")
            if filename_el is None and role == "Edit" and "РРјСЏ С„Р°Р№Р»Р°" in name:
                filename_el = el
            if role == "Button" and name == "РЎРѕС…СЂР°РЅРёС‚СЊ" and el.get("rect"):
                save_candidates.append(el)
        save_el = next((e for e in save_candidates if e.get("aid") == "1"), None)
        if save_el is None and save_candidates:
            save_el = max(save_candidates,
                          key=lambda e: ((e["rect"][2] - e["rect"][0]) *
                                         (e["rect"][3] - e["rect"][1])))
        dialog_controls = {"filename_edit": bool(filename_el),
                           "save_button": bool(save_el)}

        def _center(el):
            r = el.get("rect") or [0, 0, 0, 0]
            return ((r[0] + r[2]) / 2.0, (r[1] + r[3]) / 2.0)

        if filename_el:
            filename_aid = filename_el.get("aid") or "xy"
            fx, fy = _center(filename_el)
            rec, _ = do_act(hd, "setvalue", via="uia", match=a.dialog_match,
                            x=fx, y=fy, text="", hwnd=dialog_hwnd)
            receipts.append(rec)
            rec, _ = do_act(hd, "focus", via="uia", match=a.dialog_match,
                            x=fx, y=fy, hwnd=dialog_hwnd)
            receipts.append(rec)
            if filename_aid != "xy":
                rec, _ = do_act(hd, "type", via="uia", match=a.dialog_match,
                                aid=filename_aid, text=path_str,
                                hwnd=dialog_hwnd, cps=200)
            else:
                rec, _ = do_act(hd, "setvalue", via="uia", match=a.dialog_match,
                                x=fx, y=fy, text=path_str, hwnd=dialog_hwnd)
            receipts.append(rec)
            time.sleep(0.35)
        if save_el:
            save_aid = save_el.get("aid") or "xy"
            sx, sy = _center(save_el)
            child_hwnd = dialog_hwnd
            ch = hd.children(hwnd=dialog_hwnd)
            for c in ((ch.get("data") or {}).get("children") or []):
                cr = c.get("rect") or []
                if (c.get("cls") == "Button" and len(cr) == 4 and
                        cr[0] <= sx <= cr[2] and cr[1] <= sy <= cr[3]):
                    child_hwnd = int(c.get("hwnd") or dialog_hwnd)
                    break
            rec, _ = do_act(hd, "focus_window", via="uia",
                            match=a.dialog_match, hwnd=dialog_hwnd)
            receipts.append(rec)
            rec, _ = do_act(hd, "click", via="uia", match=a.dialog_match,
                            x=sx, y=sy, hwnd=child_hwnd)
            receipts.append(rec)

    title_hit = None
    dialog_closed = False
    file_ok = False
    file_text_hit = False
    file_size = None
    deadline = time.perf_counter() + a.timeout
    while time.perf_counter() < deadline:
        if dialog and _window_named(hd, a.dialog_match,
                                    exclude_hwnd=hwnd) is None:
            dialog_closed = True
        r = hd.windows()
        ws = ((r.get("data") or {}).get("windows") or []) if r.get("ok") else []
        title_hit = next((w for w in ws
                          if target.name in str(w.get("name") or "")), None)
        try:
            if target.exists():
                file_size = target.stat().st_size
                text = target.read_text(encoding="utf-8", errors="replace")
                file_text_hit = marker in text
                file_ok = bool(file_text_hit and
                               (not target_existed or
                                target.stat().st_mtime >= t_epoch))
        except Exception:
            file_ok = False
            file_text_hit = False
        if title_hit and dialog_closed and file_ok:
            break
        time.sleep(a.interval)

    acts_ok = all(r.get("ok") for r in receipts if r)
    verified = bool(acts_ok and menu_wait.get("verdict") == "VERIFIED"
                    and dialog and dialog_controls["filename_edit"]
                    and dialog_controls["save_button"] and dialog_closed
                    and title_hit and file_ok)
    if verified:
        verdict = "PASS"
    elif acts_ok:
        verdict = "FAIL"
    else:
        verdict = "UNKNOWN"

    out = {
        "schema": TASK_SCHEMA,
        "task": "notepad-save-file via ScreenState v0 setvalue->dialog->save->file verify",
        "match": a.match, "aid": a.aid, "dialog_match": a.dialog_match,
        "target": path_str, "marker": marker, "target_existed": target_existed,
        "filename_aid": filename_aid, "save_aid": save_aid,
        "dialog_controls": dialog_controls,
        "verdict": verdict,
        "total_ms": round((time.perf_counter() - t0) * 1000, 1),
        "hwnd": hwnd, "dialog": dialog, "dialog_polls": polls,
        "title_hit": title_hit, "dialog_closed": dialog_closed,
        "file_ok": file_ok, "file_text_hit": file_text_hit,
        "file_size": file_size,
        "states": {"before": before, "dialog": dialog_state},
        "receipts": receipts,
        "menu_wait": menu_wait,
    }
    dest = Path(a.out) if a.out else ROOT / "lab" / "demo" / "live_desktop_notepad_savefile_result.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1),
                    encoding="utf-8")
    # cleanup: СѓР±СЂР°С‚СЊ Р°РІС‚Рѕ-СЃРѕР·РґР°РЅРЅС‹Р№ live_save_*.txt (HANDOFF В§145: С„Р°Р№Р»С‹
    # РЅРµ РґРѕР»Р¶РЅС‹ РЅР°РєР°РїР»РёРІР°С‚СЊСЃСЏ; suite РїРµСЂРµСЃРѕР·РґР°С‘С‚ РёС… РєР°Р¶РґС‹Р№ РїСЂРѕРіРѕРЅ).
    # РџРѕР»СЊР·РѕРІР°С‚РµР»СЊСЃРєРёР№ --file РЅРµ С‚СЂРѕРіР°РµРј.
    if target.name.startswith("live_save_") and not target_existed:
        try:
            if target.exists():
                target.unlink()
        except OSError:
            pass
    print(json.dumps({"verdict": verdict, "total_ms": out["total_ms"],
                      "target": target.name, "title": (title_hit or {}).get("name"),
                      "file_ok": file_ok, "dialog_closed": dialog_closed,
                      "out": str(dest)}, ensure_ascii=False))
    return 0 if verdict == "PASS" else 1


def cmd_task_explorer_open_folder(a) -> int:
    hd = HiddenDesktop(auto_spawn=True, timeout=60)
    t0 = time.perf_counter()
    folder = Path(a.folder) if a.folder else ROOT / "lab" / "demo"
    item = a.item or "agent.py"
    receipts = []

    r = hd.launch("explorer.exe", [str(folder)])
    receipts.append(_receipt("launch", "uia",
                             {"exe": "explorer.exe", "args": [str(folder)]}, r))

    window = None
    deadline = time.perf_counter() + a.timeout
    polls = 0
    while time.perf_counter() < deadline:
        polls += 1
        window = _window_named(hd, a.match)
        if window:
            break
        time.sleep(a.interval)

    hwnd = int((window or {}).get("hwnd") or 0)
    folder_state = None
    item_wait = None
    if window:
        folder_state = read_state(hd, tree_match=a.match, include_tree=True,
                                  include_cdp=False, tree_hwnd=hwnd)
        item_wait = _find_item_scrolled(hd, a.match, hwnd, item,
                                       max_scrolls=12, interval=0.4)

    cleanup = None
    closed = False
    if window:
        cleanup = hd.close(hwnd=hwnd)
        deadline = time.perf_counter() + a.timeout
        while time.perf_counter() < deadline:
            if not _window_alive(hd, hwnd):
                closed = True
                break
            time.sleep(a.interval)

    acts_ok = all(r.get("ok") for r in receipts if r)
    verified = bool(acts_ok and window and item_wait
                    and item_wait.get("verdict") == "VERIFIED" and closed)
    if verified:
        verdict = "PASS"
    elif acts_ok:
        verdict = "FAIL"
    else:
        verdict = "UNKNOWN"

    out = {
        "schema": TASK_SCHEMA,
        "task": "explorer-open-folder via ScreenState v0 launch->window->item->close",
        "folder": str(folder), "item": item, "match": a.match,
        "verdict": verdict,
        "total_ms": round((time.perf_counter() - t0) * 1000, 1),
        "hwnd": hwnd, "window": window, "window_polls": polls,
        "item_wait": item_wait, "closed": closed,
        "states": {"folder": folder_state},
        "receipts": receipts,
        "cleanup": cleanup,
    }
    dest = Path(a.out) if a.out else ROOT / "lab" / "demo" / "live_desktop_explorer_openfolder_result.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1),
                    encoding="utf-8")
    print(json.dumps({"verdict": verdict, "total_ms": out["total_ms"],
                      "folder": folder.name, "item": item,
                      "title": (window or {}).get("name"),
                      "closed": closed, "out": str(dest)},
                     ensure_ascii=False))
    return 0 if verdict == "PASS" else 1


def _run_retry(fn, a, attempts: int = 3) -> int:
    """РџРѕРІС‚РѕСЂ РґР»СЏ flaky Explorer clipboard/ribbon-Р·Р°РґР°С‡ (copy/delete/rename/
    move): РµСЃР»Рё РїРµСЂРІС‹Р№ РїСЂРѕРіРѕРЅ РЅРµ PASS (UNKNOWN/FAIL РёР·-Р·Р° clipboard/ribbon/
    focus), РїРѕРІС‚РѕСЂРёС‚СЊ. РљР°Р¶РґР°СЏ РїРѕРїС‹С‚РєР° СЃР°РјРѕР·Р°РІРµСЂС€Р°РµС‚СЃСЏ (Р·Р°РєСЂС‹РІР°РµС‚ РѕРєРЅРѕ,
    СѓРґР°Р»СЏРµС‚ СЃРѕР·РґР°РЅРЅС‹Рµ С„Р°Р№Р»С‹), С‚Р°Рє С‡С‚Рѕ РїРѕРІС‚РѕСЂ РЅР°С‡РёРЅР°РµС‚СЃСЏ СЃ С‡РёСЃС‚РѕРіРѕ СЃРѕСЃС‚РѕСЏРЅРёСЏ
    (HANDOFF В§7 step 2 / r32 copyfile flake, r39 copyfile+deletefile UNKNOWN)."""
    last = 1
    for i in range(attempts):
        last = fn(a)
        if last == 0:
            return 0
        if i < attempts - 1:
            time.sleep(1.0)
    return last


def cmd_task_explorer_copy_file(a) -> int:
    hd = HiddenDesktop(auto_spawn=True, timeout=60)
    t0 = time.perf_counter()
    folder = Path(a.folder) if a.folder else ROOT / "lab" / "demo"
    item = a.item or "agent.py"
    match = a.match
    receipts = []

    pre = hd.windows()
    pre_windows = ((pre.get("data") or {}).get("windows") or []) if pre.get("ok") else []
    for w in pre_windows:
        if match.lower() in str(w.get("name") or "").lower():
            hd.close(hwnd=int(w.get("hwnd") or 0))
    if pre_windows:
        time.sleep(0.3)

    before_files = {p.name for p in folder.iterdir()} if folder.exists() else set()
    r = hd.launch("explorer.exe", [str(folder)])
    receipts.append(_receipt("launch", "uia",
                             {"exe": "explorer.exe", "args": [str(folder)]}, r))

    window = None
    deadline = time.perf_counter() + a.timeout
    polls = 0
    while time.perf_counter() < deadline:
        polls += 1
        window = _window_named(hd, match)
        if window:
            break
        time.sleep(a.interval)

    hwnd = int((window or {}).get("hwnd") or 0)
    folder_state = None
    item_wait = None
    if window:
        folder_state = read_state(hd, tree_match=match, include_tree=True,
                                  include_cdp=False, tree_hwnd=hwnd)
        item_wait = wait_text(hd, match, needle=item,
                              timeout=a.timeout, interval=a.interval,
                              include_cdp=False, tree_hwnd=hwnd)

    sel = copy_r = paste_r = None
    if window and item_wait and item_wait.get("verdict") == "VERIFIED":
        sel = hd.select(name=item, match=match, hwnd=hwnd)
        receipts.append(_receipt("select", "uia", {"name": item}, sel))
        if sel.get("ok"):
            copy_r = hd.invoke(name="РљРѕРїРёСЂРѕРІР°С‚СЊ", match=match, hwnd=hwnd)
            receipts.append(_receipt("invoke", "uia", {"name": "РљРѕРїРёСЂРѕРІР°С‚СЊ"}, copy_r))
            if copy_r.get("ok"):
                paste_r = hd.invoke(name="Р’СЃС‚Р°РІРёС‚СЊ", match=match, hwnd=hwnd)
                receipts.append(_receipt("invoke", "uia", {"name": "Р’СЃС‚Р°РІРёС‚СЊ"}, paste_r))

    created = []
    file_wait = None
    if paste_r and paste_r.get("ok"):
        deadline = time.perf_counter() + a.timeout
        polls = 0
        while time.perf_counter() < deadline:
            polls += 1
            after_files = {p.name for p in folder.iterdir()} if folder.exists() else set()
            new_files = sorted(after_files - before_files)
            if new_files:
                created = new_files
                file_wait = {"ok": True, "verdict": "VERIFIED", "polls": polls,
                             "waited_ms": round((time.perf_counter() - t0) * 1000, 1),
                             "created": created}
                break
            time.sleep(a.interval)
        if file_wait is None:
            file_wait = {"ok": False, "verdict": "TIMEOUT", "polls": polls,
                         "waited_ms": round((time.perf_counter() - t0) * 1000, 1)}

    cleanup = None
    closed = False
    if window:
        cleanup = hd.close(hwnd=hwnd)
        deadline = time.perf_counter() + a.timeout
        while time.perf_counter() < deadline:
            if not _window_alive(hd, hwnd):
                closed = True
                break
            time.sleep(a.interval)

    removed = []
    for name in created:
        try:
            (folder / name).unlink()
            removed.append(name)
        except OSError:
            pass

    acts_ok = all(r.get("ok") for r in receipts if r)
    hard_fail = any(str(r.get("verdict") or "").upper() == "FAILED" for r in receipts)
    verified = bool(acts_ok and window and item_wait
                    and item_wait.get("verdict") == "VERIFIED" and created and closed)
    if verified:
        verdict = "PASS"
    elif hard_fail or acts_ok:
        verdict = "FAIL"
    else:
        verdict = "UNKNOWN"

    out = {
        "schema": TASK_SCHEMA,
        "task": "explorer-copy-file via ScreenState v0 select->copy->paste->fs verify",
        "folder": str(folder), "item": item, "match": match,
        "created": created, "removed": removed,
        "verdict": verdict,
        "total_ms": round((time.perf_counter() - t0) * 1000, 1),
        "hwnd": hwnd, "window": window, "window_polls": polls,
        "item_wait": item_wait, "file_wait": file_wait, "closed": closed,
        "states": {"folder": folder_state},
        "receipts": receipts,
        "cleanup": cleanup,
    }
    dest = Path(a.out) if a.out else ROOT / "lab" / "demo" / "live_desktop_explorer_copyfile_result.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1),
                    encoding="utf-8")
    print(json.dumps({"verdict": verdict, "total_ms": out["total_ms"],
                      "folder": folder.name, "item": item,
                      "created": created, "removed": removed,
                      "closed": closed, "out": str(dest)}, ensure_ascii=False))
    return 0 if verdict == "PASS" else 1


def cmd_task_explorer_delete_file(a) -> int:
    hd = HiddenDesktop(auto_spawn=True, timeout=60)
    t0 = time.perf_counter()
    folder = Path(a.folder) if a.folder else ROOT / "lab" / "demo"
    item = a.item or f"aaa_live_delete_{uuid.uuid4().hex[:8]}.txt"
    item = Path(item).name
    match = a.match
    receipts = []

    pre = hd.windows()
    pre_windows = ((pre.get("data") or {}).get("windows") or []) if pre.get("ok") else []
    for w in pre_windows:
        if match.lower() in str(w.get("name") or "").lower():
            hd.close(hwnd=int(w.get("hwnd") or 0))
    if pre_windows:
        time.sleep(0.3)

    folder.mkdir(parents=True, exist_ok=True)
    path = folder / item
    path.write_text("live delete test\n", encoding="utf-8")
    r = hd.launch("explorer.exe", [str(folder)])
    receipts.append(_receipt("launch", "uia",
                             {"exe": "explorer.exe", "args": [str(folder)]}, r))

    window = None
    deadline = time.perf_counter() + a.timeout
    polls = 0
    while time.perf_counter() < deadline:
        polls += 1
        window = _window_named(hd, match)
        if window:
            break
        time.sleep(a.interval)

    hwnd = int((window or {}).get("hwnd") or 0)
    if window:
        rf = hd.key(vk=0x74, match=match, hwnd=hwnd)  # F5 refresh
        receipts.append(_receipt("refresh", "uia", {"vk": "F5"}, rf))
        item_wait = wait_text(hd, match, needle=item,
                              timeout=a.timeout, interval=a.interval,
                              include_cdp=False, tree_hwnd=hwnd)

    deleted_wait = None
    if window and item_wait and item_wait.get("verdict") == "VERIFIED":
        sel = hd.select(name=item, match=match, hwnd=hwnd)
        receipts.append(_receipt("select", "uia", {"name": item}, sel))
        if sel.get("ok"):
            dele = hd.invoke(name="РЈРґР°Р»РёС‚СЊ", match=match, hwnd=hwnd)
            receipts.append(_receipt("invoke", "uia", {"name": "РЈРґР°Р»РёС‚СЊ"}, dele))
            if dele.get("ok"):
                deadline = time.perf_counter() + a.timeout
                polls = 0
                while time.perf_counter() < deadline:
                    polls += 1
                    if not path.exists():
                        deleted_wait = {"ok": True, "verdict": "VERIFIED",
                                        "polls": polls,
                                        "waited_ms": round((time.perf_counter() - t0) * 1000, 1)}
                        break
                    time.sleep(a.interval)
                if deleted_wait is None:
                    deleted_wait = {"ok": False, "verdict": "TIMEOUT",
                                    "polls": polls,
                                    "waited_ms": round((time.perf_counter() - t0) * 1000, 1)}

    closed = False
    if window:
        hd.close(hwnd=hwnd)
        deadline = time.perf_counter() + a.timeout
        while time.perf_counter() < deadline:
            if not _window_alive(hd, hwnd):
                closed = True
                break
            time.sleep(a.interval)

    acts_ok = all(r.get("ok") for r in receipts if r)
    hard_fail = any(str(r.get("verdict") or "").upper() == "FAILED" for r in receipts)
    verified = bool(acts_ok and window and item_wait
                    and item_wait.get("verdict") == "VERIFIED"
                    and deleted_wait and deleted_wait.get("verdict") == "VERIFIED"
                    and closed)
    if verified:
        verdict = "PASS"
    elif hard_fail or acts_ok:
        verdict = "FAIL"
    else:
        verdict = "UNKNOWN"

    out = {
        "schema": TASK_SCHEMA,
        "task": "explorer-delete-file via ScreenState v0 select->context delete->fs verify",
        "folder": str(folder), "item": item, "match": match,
        "deleted": bool(deleted_wait and deleted_wait.get("verdict") == "VERIFIED"),
        "verdict": verdict,
        "total_ms": round((time.perf_counter() - t0) * 1000, 1),
        "hwnd": hwnd, "window": window, "window_polls": polls,
        "item_wait": item_wait, "file_wait": deleted_wait, "closed": closed,
        "receipts": receipts,
    }
    dest = Path(a.out) if a.out else ROOT / "lab" / "demo" / "live_desktop_explorer_deletefile_result.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1),
                    encoding="utf-8")
    print(json.dumps({"verdict": verdict, "total_ms": out["total_ms"],
                      "folder": folder.name, "item": item,
                      "deleted": out["deleted"], "closed": closed,
                      "out": str(dest)}, ensure_ascii=False))
    return 0 if verdict == "PASS" else 1


def cmd_task_explorer_new_tab(a) -> int:
    hd = HiddenDesktop(auto_spawn=True, timeout=60)
    t0 = time.perf_counter()
    folder = Path(a.folder) if a.folder else ROOT / "lab" / "demo"
    match = a.match or "РїСЂРѕРІРѕРґРЅРёРє"
    receipts = []

    deadline = time.perf_counter() + a.timeout
    while time.perf_counter() < deadline:
        ws = ((hd.windows().get("data") or {}).get("windows") or [])
        hits = [w for w in ws
                if match.lower() in str(w.get("name") or "").lower()]
        if not hits:
            break
        for w in hits:
            hd.close(hwnd=int(w.get("hwnd") or 0))
        time.sleep(a.interval)

    r = hd.launch("explorer.exe", [str(folder)])
    receipts.append(_receipt("launch", "uia",
                             {"exe": "explorer.exe", "args": [str(folder)]}, r))

    window = None
    deadline = time.perf_counter() + a.timeout
    polls = 0
    while time.perf_counter() < deadline:
        polls += 1
        window = _window_named(hd, match)
        if window:
            break
        time.sleep(a.interval)

    hwnd = int((window or {}).get("hwnd") or 0)
    before = None
    rec = None
    wait = None
    after = None
    tab_count = lambda st: sum(
        1 for el in ((st or {}).get("elements") or [])
        if el.get("role") == "TabItem" and not el.get("aid"))
    if window:
        before = read_state(hd, tree_match=match, include_tree=True,
                            include_cdp=False, tree_hwnd=hwnd)
        before_tabs = tab_count(before)
        rec, _raw = do_act(hd, "invoke", via="uia", match=match,
                           aid="AddButton", hwnd=hwnd)
        if rec:
            receipts.append(rec)
        wait = wait_revision(hd, match, since=before.get("revision"),
                             timeout=a.timeout, interval=a.interval,
                             include_cdp=False, tree_hwnd=hwnd)
        after = read_state(hd, tree_match=match, include_tree=True,
                           include_cdp=False, tree_hwnd=hwnd)
        after_tabs = tab_count(after)
    else:
        before_tabs = after_tabs = 0

    cleanup_steps = []
    closed = False
    if window:
        cleanup_steps.append(hd.close(hwnd=hwnd))
        t_close = time.perf_counter()
        deadline = t_close + a.timeout
        clicked = False
        while time.perf_counter() < deadline:
            ws = ((hd.windows().get("data") or {}).get("windows") or [])
            if not any(int(w.get("hwnd") or 0) == hwnd for w in ws):
                closed = True
                break
            if not clicked and time.perf_counter() - t_close > 1.5:
                clicked = True
                st = after or read_state(hd, tree_match=match, include_tree=True,
                                         include_cdp=False, tree_hwnd=hwnd)
                el = next((e for e in (st.get("elements") or [])
                           if e.get("role") == "Button" and e.get("name") == "Р—Р°РєСЂС‹С‚СЊ"
                           and e.get("rect") and int(e["rect"][1]) < 60), None)
                if el:
                    cx = (int(el["rect"][0]) + int(el["rect"][2])) / 2
                    cy = (int(el["rect"][1]) + int(el["rect"][3])) / 2
                    cleanup_steps.append(hd.click(cx, cy, hwnd=hwnd))
            time.sleep(a.interval)

    acts_ok = all(r.get("ok") for r in receipts if r)
    grew = bool(after_tabs > before_tabs)
    verified = bool(acts_ok and window and grew and closed
                    and wait and wait.get("verdict") == "VERIFIED")
    if verified:
        verdict = "PASS"
    elif acts_ok:
        verdict = "FAIL"
    else:
        verdict = "UNKNOWN"

    out = {
        "schema": TASK_SCHEMA,
        "task": "explorer-new-tab via ScreenState v0 launch->AddButton->TabItem verify",
        "folder": str(folder), "match": match,
        "tab_items": {"before": before_tabs, "after": after_tabs},
        "verdict": verdict,
        "total_ms": round((time.perf_counter() - t0) * 1000, 1),
        "hwnd": hwnd, "window": window, "window_polls": polls,
        "closed": closed, "wait": wait,
        "states": {"before": before, "after": after},
        "receipts": receipts,
        "cleanup": cleanup_steps,
    }
    dest = Path(a.out) if a.out else ROOT / "lab" / "demo" / "live_desktop_explorer_newtab_result.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1),
                    encoding="utf-8")
    print(json.dumps({"verdict": verdict, "total_ms": out["total_ms"],
                      "tab_items": out["tab_items"], "closed": closed,
                      "out": str(dest)}, ensure_ascii=False))
    return 0 if verdict == "PASS" else 1


def cmd_task_explorer_rename_file(a) -> int:
    hd = HiddenDesktop(auto_spawn=True, timeout=60)
    t0 = time.perf_counter()
    folder = Path(a.folder) if a.folder else ROOT / "lab" / "demo"
    token = uuid.uuid4().hex[:8]
    item = a.item or f"aaa_live_rename_{token}.txt"
    item = Path(item).name
    new_name = a.new_name or f"aaa_live_renamed_{token}.txt"
    new_name = Path(new_name).name
    match = a.match
    receipts = []

    pre = hd.windows()
    pre_windows = ((pre.get("data") or {}).get("windows") or []) if pre.get("ok") else []
    pre_hwns = {int(w.get("hwnd") or 0) for w in pre_windows}
    for w in pre_windows:
        if match.lower() in str(w.get("name") or "").lower():
            hd.close(hwnd=int(w.get("hwnd") or 0))
    if pre_windows:
        time.sleep(0.3)

    folder.mkdir(parents=True, exist_ok=True)
    path = folder / item
    new_path = folder / new_name
    path.write_text("live rename test\n", encoding="utf-8")
    if new_path.exists():
        try:
            new_path.unlink()
        except OSError:
            pass

    r = hd.launch("explorer.exe", [str(folder)])
    receipts.append(_receipt("launch", "uia",
                             {"exe": "explorer.exe", "args": [str(folder)]}, r))

    window = None
    deadline = time.perf_counter() + a.timeout
    polls = 0
    while time.perf_counter() < deadline:
        polls += 1
        window = _window_new_named(hd, match, pre_hwns, a.timeout, a.interval)
        if window:
            break
        time.sleep(a.interval)

    hwnd = int((window or {}).get("hwnd") or 0)
    if window:
        rf = hd.key(vk=0x74, match=match, hwnd=hwnd)
        receipts.append(_receipt("refresh", "uia", {"vk": "F5"}, rf))
        item_wait = wait_text(hd, match, needle=item,
                              timeout=a.timeout, interval=a.interval,
                              include_cdp=False, tree_hwnd=hwnd)
    else:
        item_wait = None

    renamed = False
    set_r = None
    if window and item_wait and item_wait.get("verdict") == "VERIFIED":
        sel = hd.select(name=item, match=match, hwnd=hwnd)
        receipts.append(_receipt("select", "uia", {"name": item}, sel))
        if sel.get("ok"):
            ren = hd.invoke(name="РџРµСЂРµРёРјРµРЅРѕРІР°С‚СЊ", match=match, hwnd=hwnd)
            receipts.append(_receipt("invoke", "uia",
                                     {"name": "РџРµСЂРµРёРјРµРЅРѕРІР°С‚СЊ"}, ren))
            if ren.get("ok"):
                set_r = hd.setvalue(text=new_name, name=item, match=match,
                                    hwnd=hwnd)
                receipts.append(_receipt("setvalue", "uia",
                                         {"name": item, "text": new_name}, set_r))
                if set_r and set_r.get("ok"):
                    deadline = time.perf_counter() + a.timeout
                    polls = 0
                    while time.perf_counter() < deadline:
                        polls += 1
                        if (not path.exists()) and new_path.exists():
                            renamed = True
                            break
                        time.sleep(a.interval)

    closed = False
    if window:
        hd.close(hwnd=hwnd)
        deadline = time.perf_counter() + a.timeout
        while time.perf_counter() < deadline:
            if not _window_alive(hd, hwnd):
                closed = True
                break
            time.sleep(a.interval)

    for p in (path, new_path):
        try:
            if p.exists():
                p.unlink()
        except OSError:
            pass

    acts_ok = all(r.get("ok") for r in receipts if r)
    hard_fail = any(str(r.get("verdict") or "").upper() == "FAILED"
                    for r in receipts)
    verified = bool(acts_ok and window and item_wait
                    and item_wait.get("verdict") == "VERIFIED"
                    and renamed and closed)
    if verified:
        verdict = "PASS"
    elif hard_fail or acts_ok:
        verdict = "FAIL"
    else:
        verdict = "UNKNOWN"

    out = {
        "schema": TASK_SCHEMA,
        "task": "explorer-rename-file via ScreenState v0 select->rename->setvalue->fs verify",
        "folder": str(folder), "item": item, "new_name": new_name, "match": match,
        "renamed": renamed, "verdict": verdict,
        "total_ms": round((time.perf_counter() - t0) * 1000, 1),
        "hwnd": hwnd, "window": window, "window_polls": polls,
        "item_wait": item_wait, "setvalue": set_r, "closed": closed,
        "receipts": receipts,
    }
    dest = Path(a.out) if a.out else ROOT / "lab" / "demo" / "live_desktop_explorer_renamefile_result.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1),
                    encoding="utf-8")
    print(json.dumps({"verdict": verdict, "total_ms": out["total_ms"],
                      "item": item, "new_name": new_name, "renamed": renamed,
                      "closed": closed, "out": str(dest)}, ensure_ascii=False))
    return 0 if verdict == "PASS" else 1


def cmd_task_explorer_move_file(a) -> int:
    hd = HiddenDesktop(auto_spawn=True, timeout=60)
    t0 = time.perf_counter()
    root = Path(a.folder) if a.folder else ROOT / "lab" / "demo"
    token = uuid.uuid4().hex[:8]
    item = a.item or f"aaa_move_{token}.txt"
    item = Path(item).name
    dest_dir = Path(a.dest_folder) if a.dest_folder else root / f"move_{token}"
    dest_path = dest_dir / item
    match = a.match
    receipts = []

    pre = hd.windows()
    pre_windows = ((pre.get("data") or {}).get("windows") or []) if pre.get("ok") else []
    pre_hwns = {int(w.get("hwnd") or 0) for w in pre_windows}
    for w in pre_windows:
        if match.lower() in str(w.get("name") or "").lower():
            hd.close(hwnd=int(w.get("hwnd") or 0))
    if pre_windows:
        time.sleep(0.3)

    root.mkdir(parents=True, exist_ok=True)
    dest_dir.mkdir(parents=True, exist_ok=True)
    src = root / item
    src.write_text("live move test\n", encoding="utf-8")
    if dest_path.exists():
        try:
            dest_path.unlink()
        except OSError:
            pass

    r = hd.launch("explorer.exe", [str(root)])
    receipts.append(_receipt("launch", "uia",
                             {"exe": "explorer.exe", "args": [str(root)]}, r))
    src_window = None
    deadline = time.perf_counter() + a.timeout
    polls = 0
    while time.perf_counter() < deadline:
        polls += 1
        src_window = _window_new_named(hd, match, pre_hwns, a.timeout, a.interval)
        if src_window:
            break
        time.sleep(a.interval)

    src_hwnd = int((src_window or {}).get("hwnd") or 0)
    item_wait = None
    if src_window:
        rf = hd.key(vk=0x74, match=match, hwnd=src_hwnd)
        receipts.append(_receipt("refresh", "uia", {"vk": "F5"}, rf))
        item_wait = wait_text(hd, match, needle=item,
                              timeout=a.timeout, interval=a.interval,
                              include_cdp=False, tree_hwnd=src_hwnd)

    cut_r = None
    dst_window = None
    pasted = None
    if src_window and item_wait and item_wait.get("verdict") == "VERIFIED":
        sel = hd.select(name=item, match=match, hwnd=src_hwnd)
        receipts.append(_receipt("select", "uia", {"name": item}, sel))
        if sel.get("ok"):
            cut_r = hd.invoke(name="Р’С‹СЂРµР·Р°С‚СЊ", match=match, hwnd=src_hwnd)
            receipts.append(_receipt("invoke", "uia",
                                     {"name": "Р’С‹СЂРµР·Р°С‚СЊ"}, cut_r))

    if cut_r and cut_r.get("ok"):
        r2 = hd.launch("explorer.exe", [str(dest_dir)])
        receipts.append(_receipt("launch", "uia",
                                 {"exe": "explorer.exe",
                                  "args": [str(dest_dir)]}, r2))
        dst_window = None
        deadline = time.perf_counter() + a.timeout
        polls = 0
        while time.perf_counter() < deadline:
            polls += 1
            dst_window = _window_new_named(
                hd, dest_dir.name,
                pre_hwns | {int(src_hwnd or 0)}, a.timeout, a.interval)
            if dst_window:
                break
            time.sleep(a.interval)
        dst_hwnd = int((dst_window or {}).get("hwnd") or 0)
        if dst_window:
            vp = hd.invoke(name="Р’СЃС‚Р°РІРёС‚СЊ", match=match, hwnd=dst_hwnd)
            receipts.append(_receipt("invoke", "uia",
                                     {"name": "Р’СЃС‚Р°РІРёС‚СЊ"}, vp))
            if vp and vp.get("ok"):
                deadline = time.perf_counter() + a.timeout
                polls = 0
                while time.perf_counter() < deadline:
                    polls += 1
                    if (not src.exists()) and dest_path.exists():
                        pasted = True
                        break
                    time.sleep(a.interval)

    closed = False
    if src_window:
        hd.close(hwnd=src_hwnd)
        deadline = time.perf_counter() + a.timeout
        while time.perf_counter() < deadline:
            if not _window_alive(hd, src_hwnd):
                closed = True
                break
            time.sleep(a.interval)
    if dst_window:
        hd.close(hwnd=dst_hwnd)
        deadline = time.perf_counter() + a.timeout
        while time.perf_counter() < deadline:
            if not _window_alive(hd, dst_hwnd):
                closed = True
                break
            time.sleep(a.interval)

    try:
        if src.exists():
            src.unlink()
    except OSError:
        pass
    shutil.rmtree(dest_dir, ignore_errors=True)

    acts_ok = all(r.get("ok") for r in receipts if r)
    hard_fail = any(str(r.get("verdict") or "").upper() == "FAILED"
                    for r in receipts)
    verified = bool(acts_ok and src_window and dst_window and item_wait
                    and item_wait.get("verdict") == "VERIFIED"
                    and pasted and closed)
    if verified:
        verdict = "PASS"
    elif hard_fail or acts_ok:
        verdict = "FAIL"
    else:
        verdict = "UNKNOWN"

    out = {
        "schema": TASK_SCHEMA,
        "task": "explorer-move-file via ScreenState v0 select->cut->paste->fs verify",
        "folder": str(root), "item": item, "dest_folder": str(dest_dir),
        "dest_path": str(dest_path), "match": match,
        "moved": pasted, "verdict": verdict,
        "total_ms": round((time.perf_counter() - t0) * 1000, 1),
        "hwnd": src_hwnd, "window": src_window, "window_polls": polls,
        "item_wait": item_wait, "cut": cut_r, "closed": closed,
        "receipts": receipts,
    }
    dest = Path(a.out) if a.out else ROOT / "lab" / "demo" / "live_desktop_explorer_movefile_result.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1),
                    encoding="utf-8")
    print(json.dumps({"verdict": verdict, "total_ms": out["total_ms"],
                      "item": item, "dest_folder": dest_dir.name,
                      "moved": pasted, "closed": closed,
                      "out": str(dest)}, ensure_ascii=False))
    return 0 if verdict == "PASS" else 1


def cmd_task_explorer_open_file(a) -> int:
    hd = HiddenDesktop(auto_spawn=True, timeout=60)
    t0 = time.perf_counter()
    folder = Path(a.folder) if a.folder else ROOT / "lab" / "demo"
    item = a.item or f"aaa_open_{uuid.uuid4().hex[:8]}.txt"
    item = Path(item).name
    match = a.match
    receipts = []

    pre = hd.windows()
    pre_windows = ((pre.get("data") or {}).get("windows") or []) if pre.get("ok") else []
    pre_hwns = {int(w.get("hwnd") or 0) for w in pre_windows}
    for w in pre_windows:
        if match.lower() in str(w.get("name") or "").lower():
            hd.close(hwnd=int(w.get("hwnd") or 0))
    if pre_windows:
        time.sleep(0.3)

    folder.mkdir(parents=True, exist_ok=True)
    path = folder / item
    path.write_text("live open test\n", encoding="utf-8")

    r = hd.launch("explorer.exe", [str(folder)])
    receipts.append(_receipt("launch", "uia",
                             {"exe": "explorer.exe", "args": [str(folder)]}, r))

    window = None
    deadline = time.perf_counter() + a.timeout
    polls = 0
    while time.perf_counter() < deadline:
        polls += 1
        window = _window_new_named(hd, match, pre_hwns, a.timeout, a.interval)
        if window:
            break
        time.sleep(a.interval)

    hwnd = int((window or {}).get("hwnd") or 0)
    opened = False
    notepad_hwnd = None
    item_rect = None
    if window:
        rf = hd.key(vk=0x74, match=match, hwnd=hwnd)
        receipts.append(_receipt("refresh", "uia", {"vk": "F5"}, rf))
        item_wait = wait_text(hd, match, needle=item,
                              timeout=a.timeout, interval=a.interval,
                              include_cdp=False, tree_hwnd=hwnd)

        if item_wait and item_wait.get("verdict") == "VERIFIED":
            sel = hd.select(name=item, match=match, hwnd=hwnd)
            receipts.append(_receipt("select", "uia", {"name": item}, sel))
            fr = hd.find(name=item, match=match, hwnd=hwnd)
            finfo = (fr.get("data") or {})
            rect = finfo.get("rect")
            if rect:
                item_rect = rect
            inv = hd.invoke(name=item, match=match, hwnd=hwnd)
            receipts.append(_receipt("invoke", "uia", {"name": item}, inv))

    deadline = time.perf_counter() + a.timeout
    while time.perf_counter() < deadline:
        r = hd.windows()
        ws = ((r.get("data") or {}).get("windows") or []) if r.get("ok") else []
        hit = next((w for w in ws
                    if item.lower() in str(w.get("name") or "").lower()
                    and "\u0431\u043b\u043e\u043a\u043d\u043e\u0442" in str(w.get("name") or "").lower()), None)
        if hit:
            notepad_hwnd = int(hit.get("hwnd") or 0)
            opened = True
            break
        time.sleep(a.interval)

    closed = False
    if notepad_hwnd:
        hd.close(hwnd=notepad_hwnd)
    if window:
        hd.close(hwnd=hwnd)
        deadline = time.perf_counter() + a.timeout
        while time.perf_counter() < deadline:
            if not _window_alive(hd, hwnd):
                closed = True
                break
            time.sleep(a.interval)

    try:
        if path.exists():
            path.unlink()
    except OSError:
        pass

    acts_ok = all(r.get("ok") for r in receipts if r)
    hard_fail = any(str(r.get("verdict") or "").upper() == "FAILED"
                    for r in receipts)
    verified = bool(acts_ok and window and opened and closed)
    if verified:
        verdict = "PASS"
    elif hard_fail or acts_ok:
        verdict = "FAIL"
    else:
        verdict = "UNKNOWN"

    out = {
        "schema": TASK_SCHEMA,
        "task": "explorer-open-file via ScreenState v0 launch->double-click->notepad verify",
        "folder": str(folder), "item": item, "match": match,
        "opened": opened, "notepad_hwnd": notepad_hwnd, "item_rect": item_rect,
        "verdict": verdict,
        "total_ms": round((time.perf_counter() - t0) * 1000, 1),
        "hwnd": hwnd, "window": window, "window_polls": polls,
        "receipts": receipts,
    }
    dest = Path(a.out) if a.out else ROOT / "lab" / "demo" / "live_desktop_explorer_openfile_result.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1),
                    encoding="utf-8")
    print(json.dumps({"verdict": verdict, "total_ms": out["total_ms"],
                      "item": item, "opened": opened, "out": str(dest)},
                     ensure_ascii=False))
    return 0 if verdict == "PASS" else 1


def cmd_task_act_intent_native(a) -> int:
    hd = HiddenDesktop(auto_spawn=True, timeout=60)
    t0 = time.perf_counter()
    root = Path(a.folder) if a.folder else ROOT / "lab" / "demo"
    match_exact = "\u0411\u043b\u043e\u043a\u043d\u043e\u0442"
    match_notepad = "\u0411\u043b\u043e\u043a\u043d\u043e\u0442"
    receipts = []
    polls = 0
    steps = {}

    text_a = a.text or "act-intent-native-marker"
    text_b = a.text2 or "-appended"

    hwnd = _ensure_notepad(hd, match_notepad)
    if not hwnd:
        verdict = "UNKNOWN"
        out = {
            "schema": TASK_SCHEMA,
            "task": "act-intent-native via ScreenState v0 role/rect setvalue+type->UIA value verify",
            "folder": str(root), "match": match_exact,
            "editor_rect": None, "steps": steps,
            "verdict": verdict, "total_ms": round((time.perf_counter() - t0) * 1000, 1),
            "hwnd": 0, "window": None, "receipts": receipts,
        }
        dest = Path(a.out) if a.out else ROOT / "lab" / "demo" / "live_desktop_act_intent_native_result.json"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps({"verdict": verdict, "total_ms": out["total_ms"], "out": str(dest)}, ensure_ascii=False))
        return 1

    editor = None
    deadline = time.perf_counter() + a.timeout
    while time.perf_counter() < deadline:
        polls += 1
        tree = hd.tree(match=match_notepad, hwnd=hwnd)
        items = (tree.get("data") or {}).get("items") or []
        editor = next((e for e in items if e.get("ct") == 50030), None)
        if editor:
            break
        time.sleep(a.interval)

    x = y = None
    if editor and editor.get("rect"):
        x = (int(editor["rect"][0]) + int(editor["rect"][2])) / 2.0
        y = (int(editor["rect"][1]) + int(editor["rect"][3])) / 2.0

    def _read_value():
        fr = hd.find(name=editor.get("name"), match=match_notepad, hwnd=hwnd)
        data = fr.get("data") or {}
        return str(data.get("value") or "")

    # Step 1: setvalue -> replace content
    set_ok = False
    verified_set = None
    if editor and x is not None and y is not None:
        res = resolve_act("setvalue", "", value=text_a, via="uia",
                          match=match_notepad, role="Document", x=x, y=y)
        rec, raw = do_act(hd, res["op"], via=res["via"], match=match_notepad,
                          hwnd=hwnd, **res["fields"])
        receipts.append(rec)
        set_ok = bool(raw.get("ok"))
        steps["setvalue"] = {"ok": set_ok, "via": res.get("via"), "op": res.get("op")}
        if set_ok:
            dline = time.perf_counter() + a.timeout
            while time.perf_counter() < dline:
                polls += 1
                val = _read_value()
                if text_a in val:
                    verified_set = {"ok": True, "verdict": "VERIFIED",
                                    "polls": polls, "value": val,
                                    "waited_ms": round((time.perf_counter() - t0) * 1000, 1)}
                    break
                time.sleep(a.interval)

    # Step 2: type -> append content
    type_ok = False
    verified_type = None
    if set_ok and editor and x is not None and y is not None:
        res = resolve_act("type", "", value=text_b, via="uia",
                          match=match_notepad, role="Document", x=x, y=y)
        rec, raw = do_act(hd, res["op"], via=res["via"], match=match_notepad,
                          hwnd=hwnd, **res["fields"])
        receipts.append(rec)
        type_ok = bool(raw.get("ok"))
        steps["type"] = {"ok": type_ok, "via": res.get("via"), "op": res.get("op")}
        if type_ok:
            dline = time.perf_counter() + a.timeout
            while time.perf_counter() < dline:
                polls += 1
                val = _read_value()
                if text_a in val and text_b in val:
                    verified_type = {"ok": True, "verdict": "VERIFIED",
                                     "polls": polls, "value": val,
                                     "waited_ms": round((time.perf_counter() - t0) * 1000, 1)}
                    break
                time.sleep(a.interval)

    acts_ok = all(r.get("ok") for r in receipts if r)
    hard_fail = any(str(r.get("verdict") or "").upper() == "FAILED"
                    for r in receipts)
    verified = bool(acts_ok and set_ok and verified_set and type_ok and verified_type)
    if verified:
        verdict = "PASS"
    elif hard_fail or acts_ok:
        verdict = "FAIL"
    else:
        verdict = "UNKNOWN"

    out = {
        "schema": TASK_SCHEMA,
        "task": "act-intent-native via ScreenState v0 role/rect setvalue+type->UIA value verify",
        "folder": str(root), "match": match_exact,
        "editor_rect": editor.get("rect") if editor else None,
        "text_a": text_a, "text_b": text_b,
        "set_ok": set_ok, "type_ok": type_ok,
        "verified_set": verified_set, "verified_type": verified_type,
        "steps": steps,
        "verdict": verdict,
        "total_ms": round((time.perf_counter() - t0) * 1000, 1),
        "hwnd": hwnd, "receipts": receipts,
    }
    dest = Path(a.out) if a.out else ROOT / "lab" / "demo" / "live_desktop_act_intent_native_result.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"verdict": verdict, "total_ms": out["total_ms"],
                      "set_ok": set_ok, "type_ok": type_ok, "out": str(dest)}, ensure_ascii=False))
    return 0 if verdict == "PASS" else 1



def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("read")
    p.add_argument("--tree-match")
    p.add_argument("--no-tree", action="store_true")
    p.add_argument("--no-cdp", action="store_true")
    p.add_argument("--compact", action="store_true")
    p.add_argument("--max-elements", type=int, default=80)
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("act")
    p.add_argument("op")
    p.add_argument("--via", choices=["uia", "cdp"])
    p.add_argument("--match")
    p.add_argument("--aid"); p.add_argument("--name")
    p.add_argument("--sel"); p.add_argument("--expr")
    p.add_argument("--value"); p.add_argument("--text")
    p.add_argument("--url")
    p.add_argument("--x", type=float); p.add_argument("--y", type=float)
    p.add_argument("--hwnd", type=int)
    p.add_argument("--enter", action="store_true")
    p.add_argument("--cps", type=float)
    p.add_argument("--direction", default="down")
    p.add_argument("--amount", type=int, default=3)
    p.add_argument("--out")
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("wait")
    p.add_argument("--expr", required=True)
    p.add_argument("--contains")
    p.add_argument("--match")
    p.add_argument("--timeout", type=float, default=5.0)
    p.add_argument("--interval", type=float, default=0.1)
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("task-webapp-create-user")
    p.add_argument("--user")
    p.add_argument("--email")
    p.add_argument("--match", default="webapp")
    p.add_argument("--uia-match", default="Acme")
    p.add_argument("--timeout", type=float, default=5.0)
    p.add_argument("--interval", type=float, default=0.1)
    p.add_argument("--out", type=Path)
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("task-webapp-create-user-uia")
    p.add_argument("--user")
    p.add_argument("--email")
    p.add_argument("--match", default="webapp")
    p.add_argument("--uia-match", default="Acme Portal")
    p.add_argument("--timeout", type=float, default=5.0)
    p.add_argument("--interval", type=float, default=0.1)
    p.add_argument("--out", type=Path)
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("task-notepad-setvalue")
    p.add_argument("--text", default="hello-from-live-desktop")
    p.add_argument("--match", default="Р‘Р»РѕРєРЅРѕС‚")
    p.add_argument("--name", default="Р РµРґР°РєС‚РѕСЂ С‚РµРєСЃС‚Р°")
    p.add_argument("--timeout", type=float, default=5.0)
    p.add_argument("--interval", type=float, default=0.2)
    p.add_argument("--out", type=Path)
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("task-notepad-new-tab")
    p.add_argument("--match", default="Р‘Р»РѕРєРЅРѕС‚")
    p.add_argument("--aid", default="AddButton")
    p.add_argument("--timeout", type=float, default=5.0)
    p.add_argument("--interval", type=float, default=0.2)
    p.add_argument("--out", type=Path)
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("task-webapp-new-tab")
    p.add_argument("--timeout", type=float, default=5.0)
    p.add_argument("--interval", type=float, default=0.2)
    p.add_argument("--out", type=Path)
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("task-notepad-save-dialog")
    p.add_argument("--match", default="Р‘Р»РѕРєРЅРѕС‚")
    p.add_argument("--aid", default="File")
    p.add_argument("--item", default="РЎРѕС…СЂР°РЅРёС‚СЊ РєР°Рє")
    p.add_argument("--dialog-match", default="РЎРѕС…СЂР°РЅРёС‚СЊ РєР°Рє")
    p.add_argument("--timeout", type=float, default=5.0)
    p.add_argument("--interval", type=float, default=0.2)
    p.add_argument("--out", type=Path)
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("task-notepad-open-dialog")
    p.add_argument("--match", default="Р‘Р»РѕРєРЅРѕС‚")
    p.add_argument("--aid", default="File")
    p.add_argument("--item", default="РћС‚РєСЂС‹С‚СЊ")
    p.add_argument("--dialog-match", default="РћС‚РєСЂС‹С‚СЊ")
    p.add_argument("--timeout", type=float, default=5.0)
    p.add_argument("--interval", type=float, default=0.2)
    p.add_argument("--out", type=Path)
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("task-notepad-open-file")
    p.add_argument("--file")
    p.add_argument("--marker")
    p.add_argument("--match", default="Р‘Р»РѕРєРЅРѕС‚")
    p.add_argument("--aid", default="File")
    p.add_argument("--item", default="РћС‚РєСЂС‹С‚СЊ")
    p.add_argument("--dialog-match", default="РћС‚РєСЂС‹С‚СЊ")
    p.add_argument("--timeout", type=float, default=8.0)
    p.add_argument("--interval", type=float, default=0.2)
    p.add_argument("--out", type=Path)
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("task-notepad-save-file")
    p.add_argument("--file")
    p.add_argument("--marker")
    p.add_argument("--match", default="Р‘Р»РѕРєРЅРѕС‚")
    p.add_argument("--aid", default="File")
    p.add_argument("--item", default="РЎРѕС…СЂР°РЅРёС‚СЊ РєР°Рє")
    p.add_argument("--dialog-match", default="РЎРѕС…СЂР°РЅРёС‚СЊ РєР°Рє")
    p.add_argument("--editor", default="Р РµРґР°РєС‚РѕСЂ С‚РµРєСЃС‚Р°")
    p.add_argument("--timeout", type=float, default=8.0)
    p.add_argument("--interval", type=float, default=0.2)
    p.add_argument("--out", type=Path)
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("task-explorer-open-folder")
    p.add_argument("--folder")
    p.add_argument("--item", default="agent.py")
    p.add_argument("--match", default="demo вЂ” РїСЂРѕРІРѕРґРЅРёРє")
    p.add_argument("--timeout", type=float, default=8.0)
    p.add_argument("--interval", type=float, default=0.2)
    p.add_argument("--out", type=Path)
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("task-explorer-copy-file")
    p.add_argument("--folder")
    p.add_argument("--item", default="agent.py")
    p.add_argument("--match", default="demo вЂ” РїСЂРѕРІРѕРґРЅРёРє")
    p.add_argument("--timeout", type=float, default=10.0)
    p.add_argument("--interval", type=float, default=0.2)
    p.add_argument("--out", type=Path)
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("task-explorer-delete-file")
    p.add_argument("--folder")
    p.add_argument("--item", default=None)
    p.add_argument("--match", default="demo вЂ” РїСЂРѕРІРѕРґРЅРёРє")
    p.add_argument("--timeout", type=float, default=10.0)
    p.add_argument("--interval", type=float, default=0.2)
    p.add_argument("--out", type=Path)
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("task-explorer-rename-file")
    p.add_argument("--folder")
    p.add_argument("--item")
    p.add_argument("--new-name")
    p.add_argument("--match", default="РїСЂРѕРІРѕРґРЅРёРє")
    p.add_argument("--timeout", type=float, default=30.0)
    p.add_argument("--interval", type=float, default=0.5)
    p.add_argument("--out")

    p = sub.add_parser("task-explorer-move-file")
    p.add_argument("--folder")
    p.add_argument("--dest-folder")
    p.add_argument("--item")
    p.add_argument("--match", default="\u043f\u0440\u043e\u0432\u043e\u0434\u043d\u0438\u043a")
    p.add_argument("--timeout", type=float, default=30.0)
    p.add_argument("--interval", type=float, default=0.5)
    p.add_argument("--out")

    p = sub.add_parser("task-explorer-open-file")
    p.add_argument("--folder")
    p.add_argument("--item")
    p.add_argument("--match", default="\u043f\u0440\u043e\u0432\u043e\u0434\u043d\u0438\u043a")
    p.add_argument("--timeout", type=float, default=15.0)
    p.add_argument("--interval", type=float, default=0.5)
    p.add_argument("--out")

    p = sub.add_parser("task-act-intent-native")
    p.add_argument("--folder")
    p.add_argument("--text", default="act-intent-native-marker")
    p.add_argument("--text2", default="-appended")
    p.add_argument("--timeout", type=float, default=20.0)
    p.add_argument("--interval", type=float, default=0.5)
    p.add_argument("--out")

    p = sub.add_parser("task-explorer-new-tab")
    p.add_argument("--folder")
    p.add_argument("--match", default="РїСЂРѕРІРѕРґРЅРёРє")
    p.add_argument("--timeout", type=float, default=10.0)
    p.add_argument("--interval", type=float, default=0.2)
    p.add_argument("--out", type=Path)
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("task-window-focus")
    p.add_argument("--match", default="Р‘Р»РѕРєРЅРѕС‚")
    p.add_argument("--other", default="РўР°Р±Р»РёС†Р° СЃРёРјРІРѕР»РѕРІ")
    p.add_argument("--out", type=Path)
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("wait-revision")
    p.add_argument("--tree-match", required=True)
    p.add_argument("--since", required=True)
    p.add_argument("--timeout", type=float, default=5.0)
    p.add_argument("--interval", type=float, default=0.2)
    p.add_argument("--no-cdp", action="store_true")
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("bench-read")
    p.add_argument("--tree-match", required=True)
    p.add_argument("--runs", type=int, default=10)
    p.add_argument("--no-cdp", action="store_true")
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("act-intent")
    p.add_argument("intent")
    p.add_argument("target", nargs="?")
    p.add_argument("--value")
    p.add_argument("--via", choices=["auto", "cdp", "uia"], default="auto")
    p.add_argument("--match", default="webapp")
    p.add_argument("--uia-match", default="Acme Portal")
    p.add_argument("--role")
    p.add_argument("--x", type=float)
    p.add_argument("--y", type=float)
    p.add_argument("--json", action="store_true")

    a = ap.parse_args(argv)
    hd = HiddenDesktop(auto_spawn=True, timeout=60)

    if a.cmd == "read":
        st = read_state(hd, tree_match=a.tree_match,
                        include_tree=not a.no_tree, include_cdp=not a.no_cdp)
        if a.compact:
            print(json.dumps(compact_state(st, max_elements=a.max_elements),
                             ensure_ascii=False))
        elif a.json:
            print(json.dumps(st, ensure_ascii=False))
        else:
            print(json.dumps({"revision": st["revision"],
                              "windows": len(st["windows"]),
                              "elements": len(st["elements"]),
                              "read_ms": st["read_ms"],
                              "cdp_pages": len((st["cdp"] or {}).get("pages", []))},
                             ensure_ascii=False))
        return 0

    if a.cmd == "act":
        fields = _drop_none({
            "aid": a.aid, "name": a.name, "sel": a.sel, "expr": a.expr,
            "value": a.value, "text": a.text, "url": a.url,
            "x": a.x, "y": a.y, "hwnd": a.hwnd, "enter": a.enter,
            "cps": a.cps, "out": a.out,
            "direction": getattr(a, "direction", None),
            "amount": getattr(a, "amount", None)})
        rec, raw = do_act(hd, a.op, via=a.via, match=a.match, **fields)
        print(json.dumps(rec if a.json else
                         {"verdict": rec["verdict"], "ok": rec["ok"],
                          "ms": rec["dispatched_ms"],
                          "error": rec["response"].get("error")},
                         ensure_ascii=False))
        return 0 if raw.get("ok") else 2

    if a.cmd == "act-intent":
        res = resolve_act(a.intent, a.target, value=a.value, via=a.via,
                          match=a.match, role=a.role, x=a.x, y=a.y)
        if not res.get("ok"):
            print(json.dumps({"ok": False, "verdict": "UNKNOWN",
                              "error": res.get("error")}, ensure_ascii=False))
            return 2
        act_match = a.uia_match if res.get("via") == "uia" else a.match
        rec, raw = do_act(hd, res["op"], via=res["via"], match=act_match,
                          **res["fields"])
        rec["route"] = {"intent": a.intent, "target": a.target,
                        "resolved": {"op": res["op"], "via": res["via"]}}
        print(json.dumps(rec, ensure_ascii=False))
        return 0 if raw.get("ok") else 2

    if a.cmd == "wait":
        w = wait_expr(hd, a.expr, contains=a.contains, match=a.match,
                      timeout=a.timeout, interval=a.interval)
        print(json.dumps(w, ensure_ascii=False))
        return 0 if w.get("verdict") == "VERIFIED" else 1

    if a.cmd == "wait-revision":
        w = wait_revision(hd, a.tree_match, a.since, timeout=a.timeout,
                          interval=a.interval, include_cdp=not a.no_cdp)
        print(json.dumps(w, ensure_ascii=False))
        return 0 if w.get("verdict") == "VERIFIED" else 1

    if a.cmd == "bench-read":
        b = bench_read(hd, a.tree_match, runs=a.runs,
                       include_cdp=not a.no_cdp)
        print(json.dumps(b, ensure_ascii=False))
        return 0 if b.get("ok") else 2

    if a.cmd == "task-webapp-create-user":
        return cmd_task_webapp_create_user(a)
    if a.cmd == "task-webapp-create-user-uia":
        return cmd_task_webapp_create_user_uia(a)
    if a.cmd == "task-notepad-setvalue":
        return cmd_task_notepad_setvalue(a)
    if a.cmd == "task-notepad-new-tab":
        return cmd_task_notepad_new_tab(a)
    if a.cmd == "task-window-focus":
        return cmd_task_window_focus_cycle(a)
    if a.cmd == "task-webapp-new-tab":
        return cmd_task_webapp_new_tab(a)
    if a.cmd in ("task-notepad-save-dialog", "task-notepad-open-dialog"):
        return cmd_task_notepad_file_dialog(a)
    if a.cmd == "task-notepad-open-file":
        return cmd_task_notepad_open_file(a)
    if a.cmd == "task-notepad-save-file":
        return cmd_task_notepad_save_file(a)
    if a.cmd == "task-explorer-open-folder":
        return cmd_task_explorer_open_folder(a)
    if a.cmd == "task-explorer-copy-file":
        return _run_retry(cmd_task_explorer_copy_file, a)
    if a.cmd == "task-explorer-delete-file":
        return _run_retry(cmd_task_explorer_delete_file, a)
    if a.cmd == "task-explorer-rename-file":
        return _run_retry(cmd_task_explorer_rename_file, a)
    if a.cmd == "task-explorer-move-file":
        return _run_retry(cmd_task_explorer_move_file, a)
    if a.cmd == "task-explorer-open-file":
        return cmd_task_explorer_open_file(a)
    if a.cmd == "task-act-intent-native":
        return cmd_task_act_intent_native(a)
    if a.cmd == "task-explorer-new-tab":
        return cmd_task_explorer_new_tab(a)
    return 2


if __name__ == "__main__":
    sys.exit(main())


if __name__ == "__main__":
    main()
