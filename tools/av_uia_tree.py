"""T-604 AV-UIA-WIN32 — pure stdlib parser: managed .NET UIA probe JSON → agent-view-like nodes.

Input is the JSON printed by ``tools/av_uia_native_probe.ps1`` (schema ``agentview.uia-native-probe.v1``):
``{ok, state:"READY", source_layer:"uia", nodes[{index, parent_index, depth, role, control_type, name,
automation_id, class_name, enabled, offscreen, keyboard_focusable, bounds[x,y,w,h], patterns[{kind,
available, is_read_only?}], value?, source_layer}] ...}``.  The parser validates shape, normalises the
nodes into the agent-view-like form ``{id, role, name, automation_id, bounds, enabled, patterns,
source_layer:"uia", ...}`` and derives a compact summary (named controls found: label/button/textbox,
total counts, warnings).  It never invents text or actions; missing fields become None/[] and are
reported in ``warnings``.  No I/O beyond reading the given JSON text; no network; no runtime wiring.
"""
from __future__ import annotations

import json
from typing import Any

SCHEMA_IN = "agentview.uia-native-probe.v1"
SCHEMA_OUT = "agentview.uia-tree.v1"
SOURCE_LAYER = "uia"
KINDS = ("Button", "Edit", "Text", "Pane", "Window", "Document", "CheckBox", "ComboBox", "ListItem", "MenuItem", "TabItem", "Image", "Custom")

# UIA control-type names that the probe can report (short form "Button" etc.).  Map to agent-view-style roles.
ROLE_MAP = {
    "Button": "button", "CheckBox": "checkbox", "RadioButton": "radio", "Edit": "edit", "Document": "document",
    "Text": "text", "Static": "text", "Label": "text", "Pane": "pane", "Window": "window", "Dialog": "window",
    "ComboBox": "combobox", "ListItem": "listitem", "List": "list", "MenuItem": "menuitem", "MenuBar": "menu",
    "Menu": "menu", "TabItem": "tab", "Tab": "tab", "TabControl": "tablist", "Image": "image", "Hyperlink": "link",
    "Group": "group", "ToolBar": "toolbar", "TreeItem": "treeitem", "Tree": "tree", "Table": "table",
    "DataItem": "dataitem", "Header": "header", "HeaderItem": "header", "ScrollBar": "scrollbar",
    "Slider": "slider", "ProgressBar": "progressbar", "Spinner": "spinner", "SplitButton": "button", "Custom": "custom",
}


def agent_role(role: str | None, control_type: str | None = None) -> str:
    """Map a UIA ControlType name to an agent-view role (lowercase); unknown -> 'custom' or lowercased raw."""
    for cand in (role, control_type):
        if not cand:
            continue
        s = str(cand)
        if s.startswith("ControlType."):
            s = s.split(".", 1)[1]
        if s in ROLE_MAP:
            return ROLE_MAP[s]
        low = s.lower()
        if low in ROLE_MAP.values():
            return low
        return low or "custom"
    return "custom"


def _rect(bounds: Any) -> list[int] | None:
    if isinstance(bounds, (list, tuple)) and len(bounds) == 4 and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in bounds):
        return [int(round(v)) for v in bounds]
    return None


def _patterns(pat: Any) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    if not isinstance(pat, list):
        return out
    for p in pat:
        if isinstance(p, str):
            out.append({"kind": p})
        elif isinstance(p, dict) and p.get("kind"):
            item = {"kind": str(p["kind"])}
            if "available" in p:
                item["available"] = bool(p["available"])
            if "is_read_only" in p:
                item["is_read_only"] = bool(p["is_read_only"])
            out.append(item)
    return out


def parse_findings(doc: Any) -> dict[str, Any]:
    """Validate and normalise a probe document.  Returns an agent-view-like tree:
    {schema, source_layer:"uia", ok, state, degraded:false, nodes:[{id,index,parent_id,role,control_type,
    name,automation_id,class_name,bounds,enabled,enabled_known,offscreen,keyboard_focusable,patterns,value,
    source_layer}], counts, named_nodes:[...], warnings:[...], window, timings, method, error}.
    When the probe reported UIA unavailable/failed the result keeps ok=False/state and empty nodes (typed,
    no exception for a well-formed failure document).  A non-dict/missing schema raises ValueError.
    """
    if not isinstance(doc, dict):
        raise ValueError("probe document must be a JSON object")
    if doc.get("schema") != SCHEMA_IN:
        raise ValueError(f"unexpected schema {doc.get('schema')!r}; expected {SCHEMA_IN!r}")
    warnings: list[str] = []
    raw_nodes = doc.get("nodes")
    if not isinstance(raw_nodes, list):
        if raw_nodes is not None:
            warnings.append("nodes field is not a list")
        raw_nodes = []
    nodes: list[dict[str, Any]] = []
    id_by_index: dict[int, str] = {}
    for pos, n in enumerate(raw_nodes):
        if not isinstance(n, dict):
            warnings.append(f"node[{pos}] is not an object; skipped")
            continue
        idx = n.get("index", pos)
        if not isinstance(idx, int) or isinstance(idx, bool):
            idx = pos
        nid = f"uia-{idx}"
        id_by_index[idx] = nid
        bounds = _rect(n.get("bounds"))
        if bounds is None:
            warnings.append(f"node {nid}: missing/invalid bounds")
        ct = n.get("control_type") or ""
        role_raw = n.get("role") or ct
        patterns = _patterns(n.get("patterns"))
        enabled = n.get("enabled")
        node = {
            "id": nid,
            "index": idx,
            "parent_index": n.get("parent_index"),
            "parent_id": None,
            "depth": n.get("depth") if isinstance(n.get("depth"), int) else 0,
            "role": agent_role(role_raw),
            "role_raw": str(role_raw),
            "control_type": str(ct),
            "name": str(n.get("name") or ""),
            "automation_id": str(n.get("automation_id") or ""),
            "class_name": str(n.get("class_name") or ""),
            "bounds": bounds,
            "enabled": enabled if isinstance(enabled, bool) else None,
            "enabled_known": isinstance(enabled, bool),
            "offscreen": n.get("offscreen") if isinstance(n.get("offscreen"), bool) else None,
            "keyboard_focusable": n.get("keyboard_focusable") if isinstance(n.get("keyboard_focusable"), bool) else None,
            "patterns": patterns,
            "pattern_kinds": [p["kind"] for p in patterns],
            "source_layer": SOURCE_LAYER,
        }
        if "value" in n and n["value"] is not None:
            node["value"] = n["value"]
        nodes.append(node)
    # link parents by index
    by_idx = {n["index"]: n for n in nodes}
    for n in nodes:
        pi = n.get("parent_index")
        if pi is None:
            n["parent_id"] = None
        elif pi in id_by_index:
            n["parent_id"] = id_by_index[pi]
        else:
            n["parent_id"] = None
            warnings.append(f"node {n['id']}: parent_index {pi!r} not found")
    named = [n for n in nodes if n["name"]]
    by_role = _count_roles(nodes)
    return {
        "schema": SCHEMA_OUT,
        "source_layer": SOURCE_LAYER,
        "degraded": False,
        "ok": bool(doc.get("ok")),
        "state": str(doc.get("state") or ("READY" if doc.get("ok") else "UNKNOWN")),
        "method": doc.get("method"),
        "window": doc.get("window") if isinstance(doc.get("window"), dict) else {},
        "timings": doc.get("timings") if isinstance(doc.get("timings"), dict) else {},
        "read_only": bool(doc.get("read_only", True)),
        "nodes": nodes,
        "named_nodes": named,
        "counts": {"total": len(nodes), "named": len(named), "by_role": by_role},
        "warnings": warnings,
        "error": doc.get("error"),
    }


def _count_roles(nodes: list[dict[str, Any]]) -> dict[str, int]:
    out: dict[str, int] = {}
    for n in nodes:
        out[n["role"]] = out.get(n["role"], 0) + 1
    return out


def find_named(tree: dict[str, Any], text: str, *, exact: bool = False) -> list[dict[str, Any]]:
    """Nodes whose Name equals (case-insensitive) or contains ``text``."""
    want = str(text).strip().lower()
    out = []
    for n in tree.get("nodes", []):
        nm = str(n.get("name", "")).lower()
        if (nm == want) if exact else (want in nm):
            out.append(n)
    return out


def has_named(tree: dict[str, Any], text: str) -> bool:
    return bool(find_named(tree, text, exact=True))


def control_has_pattern(node: dict[str, Any], kind: str) -> bool:
    return any(str(p.get("kind", "")).lower() == kind.lower() for p in node.get("patterns", []))


def summary(tree: dict[str, Any]) -> dict[str, Any]:
    """Compact summary for reports/evidence: state, counts, named names, whether usual controls present."""
    names = [n["name"] for n in tree.get("named_nodes", [])]
    return {"schema": tree.get("schema"), "source_layer": tree.get("source_layer"), "ok": tree.get("ok"), "state": tree.get("state"),
            "total": tree.get("counts", {}).get("total", 0), "named": tree.get("counts", {}).get("named", 0),
            "by_role": tree.get("counts", {}).get("by_role", {}), "names": names, "warnings": tree.get("warnings", [])}


def load(path: str) -> dict[str, Any]:
    """Read a probe JSON file from disk and parse it."""
    with open(path, encoding="utf-8-sig") as fh:
        return parse_findings(json.load(fh))


def load_text(text: str) -> dict[str, Any]:
    return parse_findings(json.loads(text))


def dumps(tree: dict[str, Any]) -> str:
    return json.dumps(tree, ensure_ascii=False, indent=1)


if __name__ == "__main__":  # pragma: no cover - manual helper
    import sys
    if len(sys.argv) >= 2:
        print(dumps(summary(load(sys.argv[1]))))
    else:
        print("usage: python -m tools.av_uia_tree findings.json")
