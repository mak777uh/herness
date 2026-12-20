#!/usr/bin/env python
"""T-615 AV-SHELL-UIA-ADAPTER — optional pure-stdlib enrichment of a pixel/OCR screen-shell state
with a managed-.NET UIA tree (agentview.uia-tree.v1 from tools/av_uia_tree.py).

The pixel core (OCR/vision elements) never depends on UIA: with no UIA document the state is
returned unchanged (passthrough).  When a UIA tree is supplied, for every named, non-Window UIA
node the adapter computes the IoU between the UIA bounds and every pixel element rect; the best
pixel element with IoU >= threshold (default 0.5, acceptable band 0.3..0.5) is *enriched* in place:
  * ``uia = {name, role, automation_id, patterns}`` is attached and ``uia_source_layer = "uia"``;
  * when the UIA name is non-empty and differs from the pixel/OCR text, ``text`` is replaced by
    the UIA name (UIA name preferred over noisy OCR) and the original OCR text is kept in
    ``ocr_text`` for audit; every such difference is appended to ``conflicts``;
  * no pixel element is ever dropped.
UIA nodes with no matching pixel element are ADDED as new elements (source "uia", bounds =
UIA bounds); ``Window`` nodes are skipped; unnamed nodes are skipped (not useful as elements).
Matching is one-to-one (a pixel element is enriched by at most one UIA node; the highest IoU wins,
ties -> lowest uia index).  Deterministic: order of inputs does not change the result.

CLI (demo, offline only — no capture, no input, no network):
  python -B tools/av_shell_uia_merge.py --uia <uia-findings.json> [--events <events.jsonl>]
      [--pixels <pixels.json>] [--threshold 0.5] [--out <dir>]
  Writes merged.json (+ merged.md) to --out and prints the JSON; without a UIA file it just
  passes the pixels through.  --synthetic uses a built-in synthetic pixel set (demo).
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SCHEMA = "agentview.shell-uia-merged.v1"
DEFAULT_THRESHOLD = 0.5
MIN_THRESHOLD, MAX_THRESHOLD = 0.0, 1.0


# ----------------------------------------------------------------------------- geometry / helpers
def _rect4(r: Any) -> list[float] | None:
    if isinstance(r, (list, tuple)) and len(r) == 4 and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in r):
        return [float(v) for v in r]
    return None


def _as_elem(x: Any, idx: int) -> dict[str, Any] | None:
    """Normalise one pixel/OCR element dict into {eid, rect_px, text, source} (keeps extra fields)."""
    if not isinstance(x, dict):
        return None
    rect = _rect4(x.get("rect_px")) or _rect4(x.get("rect")) or _rect4(x.get("bounds"))
    if rect is None:
        return None
    out = dict(x)
    out["rect_px"] = rect
    out["eid"] = str(x.get("eid") or x.get("id") or f"px-{idx}")
    out["text"] = str(x.get("text") if x.get("text") is not None else (x.get("name") or ""))
    out["source"] = str(x.get("source") or "ocr" if x.get("text") else x.get("source") or "pixel")
    if x.get("ocr_text") is not None and "ocr_text" not in out:
        out["ocr_text"] = x["ocr_text"]
    return out


def load_pixels(events_path: str | None = None, pixels_path: str | None = None, pixels: list[dict] | None = None) -> list[dict[str, Any]]:
    """Input pixels from an explicit list, a JSON list file, or an events.jsonl (lines with a pixel
    element object; entries whose "type"/"kind" marks a non-element event are tolerated only if they
    carry rect_px/bounds)."""
    raw: list[Any] = []
    if pixels is not None:
        raw = list(pixels)
    if pixels_path:
        data = json.loads(Path(pixels_path).read_text(encoding="utf-8-sig"))
        if isinstance(data, dict):
            data = data.get("elements") or data.get("pixels") or data.get("items") or []
        raw += list(data)
    if events_path:
        for line in Path(events_path).read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(obj, dict):
                # event rows may wrap the element under "element"/"pixel"/"data"
                for key in ("element", "pixel", "data", "payload"):
                    if isinstance(obj.get(key), dict) and _rect4(obj[key].get("rect_px") or obj[key].get("rect") or obj[key].get("bounds")):
                        raw.append(obj[key])
                        break
                else:
                    if _rect4(obj.get("rect_px") or obj.get("rect") or obj.get("bounds")):
                        raw.append(obj)
    out: list[dict[str, Any]] = []
    for i, x in enumerate(raw):
        e = _as_elem(x, i)
        if e is not None:
            out.append(e)
    # stable unique ids: duplicates get a suffix to keep every element
    seen: dict[str, int] = {}
    for e in out:
        eid = e["eid"]
        seen[eid] = seen.get(eid, 0) + 1
        if seen[eid] > 1:
            e["eid"] = f"{eid}#{seen[eid]}"
    return out


def iou(a: list[float], b: list[float]) -> float:
    """Intersection-over-union of two [x,y,w,h] rectangles (0.0 for empty/disjoint)."""
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    if aw <= 0 or ah <= 0 or bw <= 0 or bh <= 0:
        return 0.0
    ix = max(ax, bx)
    iy = max(ay, by)
    ix2 = min(ax + aw, bx + bw)
    iy2 = min(ay + ah, by + bh)
    iw = max(0.0, ix2 - ix)
    ih = max(0.0, iy2 - iy)
    inter = iw * ih
    if inter <= 0:
        return 0.0
    union = aw * ah + bw * bh - inter
    return round(inter / union, 6) if union > 0 else 0.0


def _uia_nodes(uia_tree: Any) -> list[dict[str, Any]]:
    if uia_tree is None:
        return []
    if isinstance(uia_tree, str):
        uia_tree = json.loads(uia_tree)
    if isinstance(uia_tree, dict) and uia_tree.get("schema") == "agentview.uia-tree.v1" and isinstance(uia_tree.get("nodes"), list):
        return list(uia_tree["nodes"])
    # accept a raw probe document through the shared parser
    from tools import av_uia_tree
    tree = av_uia_tree.parse_findings(uia_tree)
    return list(tree.get("nodes", []))


def merge(pixels: list[dict[str, Any]], uia_tree: Any = None, *, threshold: float = DEFAULT_THRESHOLD) -> dict[str, Any]:
    """Merge a pixel/OCR element list with an optional UIA tree.  Returns the merged state:
    {schema, source_layer:"pixel+uia"|"ocr"|"pixel" (pixel core), uia_enabled: bool, threshold,
     elements:[...], stats:{matched, added, conflicts, skipped_windows, skipped_unnamed, candidates},
     conflicts:[...], skipped:[...]}.  Pure: does not mutate the inputs."""
    if not (MIN_THRESHOLD <= float(threshold) <= MAX_THRESHOLD):
        raise ValueError("threshold must be in [0, 1]")
    threshold = float(threshold)
    els = [copy.deepcopy(e) for e in pixels]
    els.sort(key=lambda e: str(e.get("eid", "")))
    for i, e in enumerate(els):
        if e.get("eid") is None:
            e["eid"] = f"px-{i}"
        e.setdefault("rect_px", _rect4(e.get("rect")) or _rect4(e.get("bounds")) or [0, 0, 0, 0])
        e.setdefault("text", "")
        e.setdefault("source", "ocr" if e.get("text") else "pixel")
    nodes = _uia_nodes(uia_tree)
    stats = {"matched": 0, "added": 0, "conflicts": 0, "skipped_windows": 0, "skipped_unnamed": 0, "candidates": 0}
    conflicts: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    used_uia: set[str] = set()
    used_px: set[str] = set()
    if not nodes:
        return {"schema": SCHEMA, "source_layer": "pixel", "uia_enabled": False, "threshold": threshold, "elements": els,
                "stats": stats, "conflicts": conflicts, "skipped": skipped}
    # candidates: named, non-Window UIA nodes with bounds
    cand: list[tuple[float, str, dict[str, Any], dict[str, Any]]] = []
    for n in nodes:
        role_raw = str(n.get("role_raw") or n.get("role") or "")
        role = str(n.get("role") or "").lower()
        name = str(n.get("name") or "").strip()
        if role_raw.lower() == "window" or role == "window" or str(n.get("control_type", "")).lower().endswith(".window"):
            stats["skipped_windows"] += 1
            skipped.append({"uia_id": n.get("id"), "reason": "window"})
            continue
        if not name:
            stats["skipped_unnamed"] += 1
            skipped.append({"uia_id": n.get("id"), "reason": "unnamed"})
            continue
        b = _rect4(n.get("bounds"))
        if b is None:
            stats["skipped_unnamed"] += 0
            skipped.append({"uia_id": n.get("id"), "reason": "no_bounds"})
            continue
        for e in els:
            sc = iou(e["rect_px"], b)
            if sc > 0:
                cand.append((sc, str(n.get("id", "")), n, e))
    stats["candidates"] = len(cand)
    # deterministic one-to-one matching: highest IoU first, then uia id, then pixel eid (input order
    # of pixels never matters: results are independent of the order of both inputs)
    cand.sort(key=lambda c: (-c[0], c[1], str(c[3]["eid"])))
    for sc, nid, n, e in cand:
        if sc < threshold:
            continue
        if nid in used_uia or str(e["eid"]) in used_px:
            continue
        used_uia.add(nid); used_px.add(str(e["eid"]))
        uia_name = str(n.get("name") or "")
        uia_role = str(n.get("role") or "")
        uia_aid = str(n.get("automation_id") or "")
        pats = [dict(p) if isinstance(p, dict) else {"kind": str(p)} for p in (n.get("patterns") or [])]
        e["uia"] = {"name": uia_name, "role": uia_role, "automation_id": uia_aid, "patterns": pats,
                    "role_raw": str(n.get("role_raw") or ""), "control_type": str(n.get("control_type") or ""),
                    "class_name": str(n.get("class_name") or ""), "bounds": _rect4(n.get("bounds")),
                    "match_iou": sc, "uia_id": nid}
        e["uia_source_layer"] = "uia"
        e["uia_match_iou"] = sc
        if uia_name:
            old_text = str(e.get("text") or "")
            if old_text != uia_name:
                # conflict: keep the original OCR text for audit, prefer the UIA name
                if "ocr_text" not in e:
                    e["ocr_text"] = old_text
                e["text"] = uia_name
                conflicts.append({"eid": str(e["eid"]), "ocr_text": old_text, "uia_name": uia_name,
                                  "uia_id": nid, "iou": sc})
                stats["conflicts"] += 1
        stats["matched"] += 1
    # add unmatched candidate nodes as new UIA elements (never drop anything)
    for n in nodes:
        nid = str(n.get("id", ""))
        if nid in used_uia:
            continue
        role_raw = str(n.get("role_raw") or n.get("role") or "")
        role = str(n.get("role") or "").lower()
        name = str(n.get("name") or "").strip()
        b = _rect4(n.get("bounds"))
        if role_raw.lower() == "window" or role == "window" or b is None or not name:
            continue
        pats = [dict(p) if isinstance(p, dict) else {"kind": str(p)} for p in (n.get("patterns") or [])]
        new_el = {
            "eid": f"uia-{nid}", "rect_px": b, "text": name, "ocr_text": None, "source": "uia",
            "uia": {"name": name, "role": str(n.get("role") or ""), "automation_id": str(n.get("automation_id") or ""),
                    "patterns": pats, "role_raw": role_raw, "control_type": str(n.get("control_type") or ""),
                    "class_name": str(n.get("class_name") or ""), "bounds": b, "match_iou": None, "uia_id": nid},
            "uia_source_layer": "uia", "uia_match_iou": None,
        }
        els.append(new_el)
        used_uia.add(nid)
        stats["added"] += 1
    return {"schema": SCHEMA, "source_layer": "pixel+uia", "uia_enabled": True, "threshold": threshold,
            "elements": els, "stats": stats, "conflicts": conflicts, "skipped": skipped}


def to_markdown(merged: dict[str, Any]) -> str:
    """Human-readable merged table (for reports/demo): one row per element."""
    lines = ["# Merged screen-shell state (pixels/OCR + optional UIA enrichment)", "",
             f"- source_layer: `{merged.get('source_layer')}` · uia_enabled: `{merged.get('uia_enabled')}` · threshold: `{merged.get('threshold')}`",
             f"- stats: `{json.dumps(merged.get('stats', {}), ensure_ascii=False, sort_keys=True)}`", "",
             "| eid | source | text | ocr_text (audit) | rect_px | uia role | uia name | automation_id | patterns | IoU |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for e in merged.get("elements", []):
        u = e.get("uia") or {}
        lines.append("| {} | {} | {} | {} | {} | {} | {} | {} | {} | {} |".format(
            e.get("eid", ""), e.get("source", ""), str(e.get("text", "")).replace("|", "\\|"), str(e.get("ocr_text", "") if e.get("ocr_text") is not None else "").replace("|", "\\|"),
            json.dumps(e.get("rect_px"), ensure_ascii=False), u.get("role", ""), u.get("name", ""), u.get("automation_id", ""),
            ",".join(str(p.get("kind", p)) if isinstance(p, dict) else str(p) for p in (u.get("patterns") or [])),
            "" if e.get("uia_match_iou") is None else e.get("uia_match_iou")))
    if merged.get("conflicts"):
        lines += ["", "## Conflicts (UIA name preferred; original OCR text kept in ocr_text)", ""]
        for c in merged["conflicts"]:
            lines.append(f"- {c['eid']} (IoU {c['iou']}): OCR `{c['ocr_text']}` → UIA `{c['uia_name']}`")
    if merged.get("skipped"):
        lines += ["", "## Skipped UIA nodes", ""]
        for s in merged["skipped"]:
            lines.append(f"- {s.get('uia_id')}: {s.get('reason')}")
    return "\n".join(lines) + "\n"


def synthetic_demo() -> dict[str, Any]:
    """Built-in synthetic pixel/OCR set for the offline CLI demo (deliberately noisy OCR)."""
    pixels = [
        {"eid": "px-title", "rect_px": [60, 60, 520, 30], "text": "AV UIA native probe", "source": "ocr"},
        {"eid": "px-label", "rect_px": [88, 115, 235, 31], "text": "Export saved. Inv0ice 2O26.", "source": "ocr"},
        {"eid": "px-button", "rect_px": [88, 161, 120, 34], "text": "Sove", "source": "ocr"},
        {"eid": "px-value", "rect_px": [88, 211, 240, 20], "text": "typed-vаlue", "source": "ocr"},
        {"eid": "px-unmatched", "rect_px": [400, 400, 60, 20], "text": "watermark", "source": "pixel"},
    ]
    return {"pixels": pixels}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="AV-SHELL-UIA-ADAPTER: optional UIA enrichment of pixel/OCR shell elements (pure stdlib)")
    ap.add_argument("--uia", default=None, help="UIA document JSON (agentview.uia-tree.v1 or probe JSON)")
    ap.add_argument("--pixels", default=None, help="JSON list of pixel elements (or {elements:[...]})")
    ap.add_argument("--events", default=None, help="events.jsonl whose lines carry pixel elements")
    ap.add_argument("--synthetic", action="store_true", help="use the built-in synthetic pixel set (demo)")
    ap.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
    ap.add_argument("--out", default=None, help="directory for merged.json and merged.md (fresh temp dir if omitted, printed only)")
    a = ap.parse_args(argv)
    if a.synthetic or (not a.pixels and not a.events):
        pixels = synthetic_demo()["pixels"]
    else:
        pixels = load_pixels(a.events, a.pixels)
    uia = None
    if a.uia:
        uia = json.loads(Path(a.uia).read_text(encoding="utf-8-sig"))
    merged = merge(pixels, uia, threshold=a.threshold)
    if a.out:
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / "merged.json").write_text(json.dumps(merged, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        (out / "merged.md").write_text(to_markdown(merged), encoding="utf-8", newline="\n")
    print(json.dumps(merged, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
