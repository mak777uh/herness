"""UIA control_type / patterns -> типизированные возможности (capabilities).
ID control types — из UIAutomationClient.h; ПРОВЕРИТЬ на хосте в R0.3 (лейн av_win_smoke).
Эффекты в R0 — апрорные predicted (support=0). Ledger (R2.2) повысит их до observed."""
from __future__ import annotations
import hashlib

CONTROL_TYPES = {
    50000: "button", 50002: "checkbox", 50003: "combobox", 50004: "text_field",
    50005: "hyperlink", 50006: "image", 50007: "list_item", 50008: "list",
    50009: "menu", 50010: "menubar", 50011: "menu_item", 50012: "progress",
    50013: "radio", 50014: "scrollbar", 50015: "slider", 50016: "spinner",
    50017: "statusbar", 50018: "tab", 50019: "tab_item", 50020: "text",
    50021: "toolbar", 50022: "tooltip", 50023: "tree", 50024: "tree_item",
    50025: "custom", 50026: "group", 50027: "thumb", 50028: "datagrid",
    50029: "data_item", 50030: "document", 50031: "split_button", 50032: "window",
    50033: "pane", 50034: "header", 50035: "header_item", 50036: "table",
    50037: "titlebar", 50038: "separator",
}

# verb: (effect_kind, effect_fields, verify_predicate, risk, authority, cost_ms)
_VERB = {
    "invoke":     ("invoked",            ["state", "children"], "node_exists",        "action",   "owner", 60),
    "toggle":     ("checked_changed",    ["state.checked"],     "checked_equals",     "write",    "owner", 40),
    "expand":     ("expanded_changed",   ["state.expanded"],    "expanded_equals",    "write",    "owner", 50),
    "collapse":   ("expanded_changed",   ["state.expanded"],    "expanded_equals",    "write",    "owner", 50),
    "set_text":   ("value_changed",      ["value"],             "value_equals",       "write",    "owner", 40),
    "set_value":  ("value_changed",      ["value"],             "value_equals",       "write",    "owner", 40),
    "select":     ("selection_changed",  ["state.selected"],    "selection_contains", "write",    "owner", 40),
    "scroll":     ("viewport_changed",   ["children"],          "node_exists",        "navigate", "owner", 60),
    "read_text":  ("none",               [],                    "node_exists",        "read",     "any",   15),
}


def kind_of(control_type: int) -> str:
    return CONTROL_TYPES.get(int(control_type or 0), "custom")


def _cid(eid: str, verb: str) -> str:
    return "c_" + hashlib.sha256((eid + "|" + verb).encode("utf-8")).hexdigest()[:8]


def _mk(eid: str, verb: str, enabled: bool) -> dict:
    ek, fields, pred, risk, auth, cost = _VERB[verb]
    args = {"type": "string"} if verb in ("set_text",) else (
        {"type": "number"} if verb == "set_value" else (
            {"type": "boolean"} if verb in ("toggle", "expand", "collapse") else {"type": "null"}))
    return {
        "cid": _cid(eid, verb), "eid": eid, "verb": verb,
        "pre": {"enabled": bool(enabled)},
        "args_schema": args,
        "effect": {"kind": ek, "target": eid, "fields": fields},
        "effect_ev": "predicted", "effect_conf": 0.5, "support": 0,
        "verify": {"predicate": pred, "args_ref": "$arg", "timeout_ms": 300},
        "authority": auth, "risk": risk, "cost_ms_est": cost,
        "status": "not_executable_in_R0",
    }


def capabilities_for(eid: str, control_type: int, patterns: list[str], enabled: bool) -> list[dict]:
    p = set(patterns or [])
    verbs: list[str] = []
    if "InvokePattern" in p:
        verbs.append("invoke")
    if "TogglePattern" in p:
        verbs.append("toggle")
    if "ExpandCollapsePattern" in p:
        verbs += ["expand", "collapse"]
    if "ValuePattern" in p:
        verbs.append("set_text")
    if "RangeValuePattern" in p:
        verbs.append("set_value")
    if "SelectionItemPattern" in p:
        verbs.append("select")
    if "ScrollPattern" in p:
        verbs.append("scroll")
    if "TextPattern" in p:
        verbs.append("read_text")
    return [_mk(eid, v, enabled) for v in verbs]
