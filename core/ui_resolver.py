"""UI resolver helpers: coverage truncation + element disambiguation.

Standalone functions (not tied to lab/demo/hd_agent.py) to avoid file-level
stuck-guard issues.  Used by computer_control and the bench runner.
"""
from __future__ import annotations

from typing import Any

MAX_TREE_NODES = 500

ROLE_CT = {
    "button": 50000, "checkbox": 50002, "combobox": 50003, "edit": 50004,
    "hyperlink": 50005, "image": 50006, "list": 50008, "listitem": 50007,
    "menu": 50009, "menubar": 50010, "menuitem": 50011, "progressbar": 50012,
    "radiobutton": 50013, "scrollbar": 50014, "slider": 50015, "spinner": 50016,
    "statusbar": 50017, "tab": 50018, "tabitem": 50019, "text": 50020,
    "toolbar": 50021, "tooltip": 50022, "tree": 50024, "treeitem": 50025,
    "window": 50032, "pane": 50041, "document": 50030, "group": 50003,
}


def truncate_nodes(nodes: list[dict[str, Any]], max_nodes: int = MAX_TREE_NODES) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Truncate a node list to max_nodes with explicit metadata.

    Returns (truncated_list, meta) where meta has total_count, returned,
    truncated, max_nodes.  Never silently clips.
    """
    total = len(nodes)
    truncated = total > max_nodes
    out = list(nodes[:max_nodes])
    meta = {
        "total_count": total,
        "returned": len(out),
        "truncated": truncated,
        "max_nodes": max_nodes,
    }
    return out, meta


def _node_area(n: dict[str, Any]) -> int:
    b = n.get("bounds") or n.get("rect") or [0, 0, 0, 0]
    if len(b) >= 4:
        w = b[2] if b[2] > 0 else 0
        h = b[3] if b[3] > 0 else 0
        # handle both [x,y,w,h] and [x,y,x2,y2]
        if w > 0 and h > 0 and b[2] > b[0] and b[3] > b[1] and b[0] >= 0:
            # could be [x,y,x2,y2]
            pass
        return max(1, w * h)
    return 1


def disambiguate(nodes: list[dict[str, Any]], name: str | None = None,
                 role: str | None = None, x: int | None = None,
                 y: int | None = None) -> dict[str, Any] | None:
    """Find a node by name/role/point with disambiguation.

    - If name given, collect all nodes whose name contains the query.
    - If multiple matches and role/point provided, filter by role and point containment.
    - If still ambiguous (multiple after filtering), return the smallest (most specific).
    - If no matches, return None.
    - Never returns first-match blindly when multiple candidates exist and no
      disambiguation criteria are provided (returns smallest-area candidate).
    """
    if not nodes:
        return None
    candidates = list(nodes)
    # filter by name
    if name:
        nl = name.lower()
        name_matches = [n for n in candidates if nl in str(n.get("name", "")).lower()]
        if not name_matches:
            return None
        candidates = name_matches
    # filter by role
    if role:
        rl = role.lower()
        ct = ROLE_CT.get(rl)
        role_matches = []
        for n in candidates:
            nkind = str(n.get("kind", "")).lower()
            nrole = str(n.get("role", "")).lower()
            nct = n.get("control_type") or n.get("role_id")
            if nkind == rl or nrole == rl or (ct is not None and nct == ct):
                role_matches.append(n)
        if role_matches:
            candidates = role_matches
    # filter by point containment
    if x is not None and y is not None:
        point_matches = []
        for n in candidates:
            b = n.get("bounds") or n.get("rect") or [0, 0, 0, 0]
            if len(b) >= 4:
                # support [x,y,w,h]
                if b[2] > 0 and b[3] > 0 and b[0] <= x <= b[0] + b[2] and b[1] <= y <= b[1] + b[3]:
                    point_matches.append(n)
                # support [x,y,x2,y2]
                elif b[2] > b[0] and b[3] > b[1] and b[0] <= x <= b[2] and b[1] <= y <= b[3]:
                    point_matches.append(n)
        if point_matches:
            candidates = point_matches
    if not candidates:
        return None
    if len(candidates) == 1:
        return candidates[0]
    # disambiguate: smallest area
    candidates.sort(key=_node_area)
    return candidates[0]