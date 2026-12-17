# UI-VISUAL-20261217T1838Z — T-300 / BUG-027 fix verification

**Result: FIXED_VERIFIED.** BUG-027 / VF-299-1 plus-menu viewport clipping fixed with minimal `plus_menu_placement` geometry: explicit top-left anchor above composer button, x/y clamp to `ctx.content_rect()` margins, and dynamic ScrollArea max-height. All plus-menu rows/features preserved.

**Fresh temp-home screenshots (no /ask, no active/keys):** 1280x720, 1536x864 and narrow 960x720 under lab/reports/UI-VISUAL-20261217T1838Z/screens (3 images), index.json, capture-manifest in lab/tasks/T-300-evidence. UI exe sha256 `b8a5cb3b78bd921064794bf9c2b261926c3dff2bf51c299d7bbacf6318e6095c`.

**Tests:** t300 plus-menu regression 2/2 (viewport placement/clamping for 1280x720/960x720/1536x864 + action registry feature preservation); full UI lib 146/146 + bin 6/6 pass. T-299 VF-299-1 was marked fixed in its report. VF-299-2 Details remains unconfirmed/possible; VF-299-3..7 remain notes; not changed.

**Notes:** no active GUI/root/keys/LLM/ask; temp fixture synthetic. Menu content remains scrollable when taller than viewport (all rows preserved); only outer panel is clamped/visible within viewport.
