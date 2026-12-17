#!/usr/bin/env python3
"""T-300: write UI-VISUAL fix-verification report and update T-299 finding/UI-REVIEW notes."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = ROOT / "lab" / "tasks" / "T-300-evidence"
REP = ROOT / "lab" / "reports"
STAMP = (EV / "stamp.txt").read_text(encoding="utf-8").strip()
OUT = REP / f"UI-VISUAL-{STAMP}"
cap = json.loads((EV / "capture-manifest.json").read_text(encoding="utf-8"))

report = {
    "id": f"UI-VISUAL-{STAMP}", "kind": "UI-VISUAL-FIX-VERIFY", "task": "T-300", "bug": "BUG-027",
    "at": cap["captured_at_utc"], "ui_parent_commit": "b7cb9fe9",
    "ui_exe_sha256": cap["ui_exe_sha256"], "result": "FIXED_VERIFIED",
    "scope": "Re-capture of BUG-027/VF-299-1 plus-menu after minimal T-300 placement fix; fresh temp-home only; no /ask; no active/keys.",
    "fix": {
        "summary": "plus_menu_placement(anchor, screen, outer_width, max_scroll_height, margin, frame_extra): explicit LEFT_TOP placement above composer button, x/y clamp to viewport and dynamic ScrollArea max_height; all plus-menu rows/features kept (files, image, Goal, Continuous, round limit, commands, model/effort/vision).",
        "code": "herness-ui/src/app.rs: plus_menu_placement + plus_menu_ui uses fixed top-left pos and clamped ScrollArea max_height",
        "tests": "app::t300_plus_menu_tests::{t300_plus_menu_placement_keeps_outer_rect_inside_viewport,t300_plus_menu_keeps_all_features_in_registry}: 2/2 pass",
    },
    "screenshots": [
        {"name": s["name"], "file": s["file"], "width": s["width"], "height": s["height"],
         "sha256": s["sha256"], "bytes": s["bytes"], "exit": s["exit"]}
        for s in cap["screens"]
    ],
    "verified": [
        "plus-menu outer panel fully inside viewport at 1280x720, 1536x864 and narrow 960x720",
        "menu opens above composer button, all lower rows remain inside scroll area (no viewport clipping)",
        "all plus-menu features remain in action registry/menu source; no feature removed",
        "full UI tests: lib 146/146 + bin 6/6 pass; t300 regression 2/2",
    ],
    "unchanged_findings": [
        "VF-299-2 Details click remains unconfirmed/possible (not changed; no extra click cycles in T-300)",
        "VF-299-3..7 remain notes/unverified from T-299; not changed by T-300",
    ],
    "limits": [
        "Synthetic temp-home fixture; no active data/keys; bridge health read-only localhost; no /ask/LLM.",
        "Menu content taller than viewport remains scrollable by design; screenshot shows top portion + panel bottom within viewport; scrolling menu content not visually exercised in T-300.",
        "No active GUI/root changes; temp fixture removed after capture.",
    ],
}
(REP / f"UI-VISUAL-{STAMP}.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
summary = f"""# UI-VISUAL-{STAMP} — T-300 / BUG-027 fix verification

**Result: FIXED_VERIFIED.** BUG-027 / VF-299-1 plus-menu viewport clipping fixed with minimal `plus_menu_placement` geometry: explicit top-left anchor above composer button, x/y clamp to `ctx.content_rect()` margins, and dynamic ScrollArea max-height. All plus-menu rows/features preserved.

**Fresh temp-home screenshots (no /ask, no active/keys):** 1280x720, 1536x864 and narrow 960x720 under lab/reports/UI-VISUAL-{STAMP}/screens (3 images), index.json, capture-manifest in lab/tasks/T-300-evidence. UI exe sha256 `{cap['ui_exe_sha256']}`.

**Tests:** t300 plus-menu regression 2/2 (viewport placement/clamping for 1280x720/960x720/1536x864 + action registry feature preservation); full UI lib 146/146 + bin 6/6 pass. T-299 VF-299-1 was marked fixed in its report. VF-299-2 Details remains unconfirmed/possible; VF-299-3..7 remain notes; not changed.

**Notes:** no active GUI/root/keys/LLM/ask; temp fixture synthetic. Menu content remains scrollable when taller than viewport (all rows preserved); only outer panel is clamped/visible within viewport.
"""
(REP / f"UI-VISUAL-{STAMP}-summary.md").write_text(summary, encoding="utf-8")
(OUT / "README.md").write_text(summary, encoding="utf-8")
(EV / "REPORT.md").write_text(summary, encoding="utf-8")

# Mark the original T-299 finding as fixed with pointer to T-300 evidence.
old = REP / "UI-VISUAL-20261217T1739Z.json"
data = json.loads(old.read_text(encoding="utf-8"))
changed = False
for f in data.get("findings", []):
    if f.get("id") == "VF-299-1":
        f["status"] = "FIXED (T-300 / BUG-027)"
        f["resolution"] = f"T-300: plus_menu_placement clamp/open-up; fresh verification UI-VISUAL-{STAMP}.json + screenshots 1280x720/1536x864/960x720; t300 tests 2/2."
        changed = True
data["t300_resolution"] = f"VF-299-1 FIXED; verification UI-VISUAL-{STAMP}.json; BUG-027 CLOSED"
if changed:
    old.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
old_sum = REP / "UI-VISUAL-20261217T1739Z-summary.md"
txt = old_sum.read_text(encoding="utf-8")
if "T-300 / BUG-027" not in txt:
    txt += f"\n\n**Update T-300 / BUG-027:** VF-299-1 (plus-menu clipping) FIXED_VERIFIED — see UI-VISUAL-{STAMP}.json and UI-VISUAL-{STAMP}/screens (1280x720/1536x864/960x720); rebuild/test evidence lab/tasks/T-300-evidence. VF-299-2 remains unconfirmed; VF-299-3..7 notes.\n"
    old_sum.write_text(txt, encoding="utf-8")

print(json.dumps({"stamp": STAMP, "report": str(REP / f"UI-VISUAL-{STAMP}.json"),
                  "screens": len(cap["screens"]), "vf_fixed": changed}, ensure_ascii=False))
