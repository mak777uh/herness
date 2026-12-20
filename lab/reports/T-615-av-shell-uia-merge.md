# T-615 AV-SHELL-UIA-ADAPTER — optional UIA enrichment for screen-shell (PASS)

**Verdict: PASS (pure stdlib adapter + CLI demo on synthetic pixels + retained T-604 UIA artifact).**
`tools/av_shell_uia_merge.py`: merges a pixel/OCR element list (`events.jsonl`/pixels JSON/list) with an
optional UIA tree (`agentview.uia-tree.v1`; raw T-604 probe JSON accepted via `tools/av_uia_tree.py`).
Named non-Window UIA nodes are matched to pixel elements by IoU ≥ threshold (default 0.5); a match
attaches `uia{name, role, automation_id, patterns, …}` + `uia_source_layer:"uia"` + `uia_match_iou`,
prefers the UIA name over noisy OCR text while keeping the original in `ocr_text` and recording the
difference in `conflicts[]`; unmatched nodes are added as elements with `source:"uia"` and UIA bounds;
pixel-only elements are kept; Window/unnamed/no-bounds nodes are skipped.  One-to-one highest-IoU
matching, canonical eid order, inputs deep-copied — deterministic and order-independent.  No UIA →
passthrough (`uia_enabled:false`, `source_layer:"pixel"`).  CLI: `--uia`, `--events`/`--pixels`/`--synthetic`,
`--threshold`, `--out <dir>` → merged.json + merged.md.  No capture/input/network; pixel core is
UIA-independent; app-agnostic.

Measured (`lab/tasks/T-615-evidence/`): `--synthetic --uia T-604 uia-native-findings.json` rc0, stats
{matched 3, added 0, conflicts 3, skipped_windows 1}: OCR "Export saved. Inv0ice 2O26." → "Export saved.
Invoice 2026." (aid 542379366), "Sove" → "Save" (413139116), "typed-vаlue" → "typed-value" (72362858);
px-title (window) and px-unmatched ("watermark", pixel) untouched.  Tests: tests/test_av_shell_uia_merge.py
13 methods OK x2 (unittest.log, unittest-run2.log in evidence).  Docs: docs/nexus/AV-SHELL-UIA-ADAPTER-R0.md.

Limitations: geometry-only matching (no text similarity); threshold trade-off precision/recall; UIA
patterns usually empty on this host (named Panes); synthetic pixels are a demo, not real OCR output.