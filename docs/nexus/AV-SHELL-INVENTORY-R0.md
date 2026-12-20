# AV-SHELL-INVENTORY-R0 — navigation map of the AV-SHELL R0 toolchain (T-660)

**Status: docs-only consolidation. Nothing here is a new measurement.** Every number below is copied
from a committed result file or lead-verified log cited next to it; where evidence is absent the row
says so. All live runs used **our own disposable Tk windows only** — no foreign application, foreign
window, or real desktop content was captured, clicked, or saved. This doc does not replace the
per-task docs; it indexes them.

Reading order for the story: `AV-SHELL-R0-SYNTHESIS.md` (Russian, owner-facing summary) →
`AV-SHELL-EVAL-R0.md` (what is proven vs hypothesised) → this file → the per-task doc.

## 1. Tool table

| tool | schema | what it proves | key measured numbers (evidence) | honest limits |
|---|---|---|---|---|
| `tools/av_shell_capture.py` | none (T-614/T-616 validation seam) | Own-window change sensor via **PrintWindow polling** (not DXGI/WGC): tile diff → conservative ROI → OCR only on changed regions → JSONL delta. Green diff ≠ semantic verification. | Initial full-window OCR ~940 ms; unchanged frames ~20–39 ms, no OCR (T-614-evidence/final-tk). Small-button OCR weak — raw OCR text preserved verbatim, never mapped to widget semantics. | PARTIAL scope: own Tk + prepared own WinForms only; OCR on small text fragmentary; no actions, no foreign pixels. Doc: `AV-SHELL-CAPTURE-R0.md`. |
| `tools/av_shell_pilot.py` | `agentview.shell-pilot.v1` | T-627: first closed read-loop on own Tk 520×160 — programmatic label change → diff → ROI OCR → event → agent projection. No clicks. | Capture mean **9.86 ms**, tile diff **8.85 ms** over same 14 frames; first changed text seen at **frame 9**; cold OCR **1719.19 ms**; warm repeats 0.25–0.5 s from earlier runs (T-627-evidence/run3/pilot-report.json). | One window, one label; OCR dominates; no action path. `tile_rects` negative-coordinate quirk fixed T-639. Doc: `AV-SHELL-PILOT-R0.md`. |
| `tools/av_screen_terminal.py` | `agentview.screen-terminal.v1` | T-620: offline text projection of event JSONL → canonical screen / delta (`~add`/`~set`/`~del`) / `replay_delta`. Not a tmux/ANSI emulator, no capture, no OCR. | Compactness measured on synthetic states; replay correctness is the contract under test. | Strict parser: a view envelope with banner fails `replay_delta` ("invalid terminal header") — defect carried into T-647/T-649. Doc: `AV-SCREEN-TERMINAL-R0.md` (RU). |
| `tools/av_oracle_exam.py` | `agentview.oracle-exam.v1` | T-621: deterministic synthetic oracle — planted mutations (text_changed, appeared, gone, moved, resized, disabled/enabled, shift_1px, color_only) + decoy stream (clock, caret, spinner) that must NOT be reported. Perceivers scored against ground truth. | Pure stdlib, synthetic only; used to grade attention/sequence perceivers. | Synthetic scenes only — says nothing about real pixels. Doc: `AV-ORACLE-EXAM-R0.md`. |
| `tools/av_shell_action.py` | `agentview.shell-action.v1` | T-631 + T-638: guarded real OS click (SetCursorPos+SendInput; host SM_SWAPBUTTON=1 → RIGHTDOWN/RIGHTUP) on own Tk Save → fresh capture → OCR → CONFIRMED/UNKNOWN/MISMATCH. T-638 added injectable `PilotAdapters`/`ActionContract`/`ActionBudget`/`run_action_loop`; T-641 added opt-in `HARNESS_AV_ACTION_LOOP=1` gate (fails closed without Tk/DXGI). | Action dispatch **37.157 ms**; activation click 38.859 ms; action→first changed frame **377.37 ms**; warm ROI OCR **180.52 ms**; verdict CONFIRMED (T-631-evidence/run/action-report.json). Tests: 16/16 (T-631), adapters 11/11+6/6+16/16 (T-638). | Real live adapters through `run_action_loop` NOT implemented (T-641 PARTIAL — opt-in child fails closed typed UNKNOWN); own window/geometry only; status `Saved` proven by Tk widget state, not OCR. Doc: `AV-SHELL-ACTION-R0.md`. |
| `tools/av_shell_task.py` | `agentview.shell-task.v1` | T-635: multi-element persistent state on own Tk 560×220 — stable eids across frames (IoU≥0.30, centre shift≤0.60·h, height ratio≤1.5, text sim≥0.25 or IoU≥0.5), appeared/changed/moved/gone events, guarded click→verify loop. | Initial scan **1551.11 ms** (3 band OCRs 403/458/398 ms); activation ~42 ms; dispatch **48.276 ms**; first changed frame **216.63 ms**; warm after-OCR **506.67 ms**; unchanged frames ~0.01 ms; el-1 kept SAME eid through `moved`+`changed`, gone 0 (T-635-evidence/run/task-report.json). Tests 17/17. | Small buttons OCR fragmentary ("Save Clear", "T Auto-export") → click geometry, not OCR-found target; one window; eids are per-run, not durable identity. Doc: `AV-SHELL-TASK-R0.md`. |
| `tools/av_shell_attention.py` | none | T-633/T-636/T-643: attention policy for own two-window experiment — `changed_tiles` global vs ROI-only vs tight-mask routing, `target_score` normalisation (T-643: both sides `_vocab_key`, punctuation no longer breaks dictionary match). | T-636 live: ROI-only diff p50 **1.3169 ms**/p95 1.7854 vs global p50 **28.4832**/p95 66.9122; native fresh OCR 16 calls p50 **282.78 ms**/p95 357.99, raw exact 16/16; ROI-only missed **0** target changes; tight mask routed 16 + 0 background but 1016 unknown-cell occurrences (T-636-evidence/attention-live.json). | PARTIAL: sparse static mask → unknown-cell flood; no broad classifier; timings from one own fixture pair. Doc: `AV-SHELL-ATTENTION-R0.md`, tests `test_t636_attention_policy` + `test_av_shell_attention_r0`. |
| `tools/av_shell_v1.py` | `agentview.shell-v1.v1` | T-646 + T-651: unified own-window CLI — DXGI capture of own rect only (policy B) → tile diff → changed-ROI OCR → persistent eids → terminal screen/delta → `--brief`/`--json`/`--watch-seconds` → guarded click via `run_action_loop` → CONFIRMED. T-651: OCR warm-up before timing + `events.agent.jsonl` (exactly {rev,op,eid,text,rect}). | Warm run (T-651, supersedes cold-ish): warmup OCR **156.46 ms**; initial scan **671.34 ms**; dispatch **37.306 ms**; action→first changed **821.94 ms**; changed-frame latency **204.01 ms**; warm ROI OCR **187.82 ms**; total after action **2640.19 ms** incl 1 s watch; unchanged frames ~11 ms (T-646-evidence/run + report.json, T-651 evidence). Tests 13/13 + hardening 10/10. | Own single window; geometry-based click point; OCR fragmentary on small controls; timings vary run to run; no runtime wiring beyond CLI. Doc: `AV-SHELL-V1-R0.md`. |
| `tools/av_shell_view.py` | none (consumes `agentview.shell-v1.v1` evidence) | T-647 + T-649 + T-662: agent-facing view over saved T-635 revisions — `see` (screen snapshot at rev), `brief` (<500 B compact state), `delta`. | Works on real retained evidence: see r2 **325 B** (256 B body), brief r2 **113 B ≈ 29 est. tokens** (T-647-evidence). Delta `~set el-1` replays green: CLI `delta 1 2` rc0 (T-662-evidence). | **see/brief/delta green offline (T-662)**: 36/36 tests OK (21 view incl. 6 new T-662 regression + 15 terminal); history: T-647 4/14, T-649 6/15. Strict `av_screen_terminal` unchanged — it still rejects the banner itself. Remaining PARTIAL scope: offline projection only, no live agent/runtime proof. Docs: `AV-AGENT-VIEW-R0.md`, `AGENT-VIEW-R0.md`. |
| `tools/av_shell_sequence.py` | none | T-648: bounded own-window multi-step sequence (Idle→Step1..3→Done) with deterministic planner, one click per observation token, UNKNOWN → fresh re-observe, no blind retry, no action after DONE. | 9 DXGI+OCR reads (Idle,Idle,Step1,Step1,Step2,Step3,Step3,Done,Done); 4 own-Tk command attempts (2 busy→UNKNOWN, 1 accepted, 1 busy); median grab **3.955 ms**, OCR **168.151 ms**, grab→OCR **176.928 ms**, full round incl settle median **341.926 ms** (n small) (T-648-evidence). | **PARTIAL**: busy/disabled simulated by own handlers + gray paint, not real OS disable; no real successful Finish handler; large-label OCR only, buttons by geometry; final driver exited 2 on a wrong optional assertion (raw shows Done=SUCCESS/no-click both times). Doc: `AV-SHELL-SEQUENCE-R0.md`. |
| `tools/av_shell_smoke.py` | smoke-results.json (own format) | T-653: read-only offline runner — 7 fixed unittest modules + saved-evidence contract checks, nonzero rc on red. | Seven modules **98 tests OK(rc=0)** individually (13+10+17+16+11+15+16); smoke table itself **5/15 rc1**; helper tests 6 OK/2 FAIL/2 ERROR — defects in the *verifier packaging*, not the modules (T-653-evidence/smoke-results.json, smoke-table.txt). | **PARTIAL, known-broken**: parser treated `OK(skipped=0)` as FAILED; expected T-635 frame template 0..4 vs real 1..5; T-636/mutation negatives misaligned. Fix in flight under **T-661** (claimed, no result.json yet). Doc: `AV-SHELL-SMOKE-R0.md`. |
| `tools/av_click_text.py` | `agentview.click-text.v1` | T-654: click-by-OCR-text — DXGI own-rect capture → band OCR with TSV word boxes → find requested text → guarded SendInput at OCR bbox centre → fresh capture → verdict CONFIRMED only if expected new text appears. | Save ×3 CONFIRMED (bbox [34,66,36,13], anchor [52,72], dispatch 36.53/47.34/38.86 ms, first changed 195.78/206.68/203.70 ms); Clear CONFIRMED (dispatch 35.16 ms, first changed 194.32 ms); Delete → OCR miss → refused, **0 clicks**, UNKNOWN. 4/4 addressed clicks, 1/1 absent refused. Per-call OCR ~190–265 ms (T-654-evidence/run_*/report.json). Tests 11/11. | Own Tk plain-text Save/Clear/title only; bands are known layout (WHERE from layout, WHICH from text); no screen-wide arbitrary search; run_save3 frames 3–4 a foreign window overlapped → band OCR read foreign text (verdict from frame 1 still correct — documented); DWM/SM_SWAPBUTTON quirks. Doc: `AV-SHELL-CLICKTEXT-R0.md`. |
| `tools/av_occlusion.py` | `agentview.occlusion-probe.v1` | T-656: two own Tk windows (target + decoy) — measures DXGI-region capture vs per-hwnd PrintWindow under overlap; WindowFromPoint ownership; `occlusion_policy` → `printwindow_clip`. | Intersection 42000 px², visible_fraction **0.651**; DXGI grab mean **2.56 ms** vs PrintWindow mean **66.97 ms** (~10–25× slower); DXGI title OCR bled decoy text ("Invoice export pO"), PrintWindow exact "Invoice export" all 3 frames, decoy absent; no-overlap control DXGI clean 211.75 ms (T-656-evidence/run/occlusion-report.json). Tests 7/7 ×2. | Own two Tk windows only; PrintWindow **may return black on foreign/other-toolkit windows** — not a general guarantee; grid-sampled visible_fraction approximate; WindowFromPoint point-level; DWM quirk T-627. Doc: `AV-SHELL-OCCLUSION-R0.md`. |
| `tools/av_click_text_v2.py` | `agentview.click-text-occl.v1` | T-657: wires T-656 policy into T-654 loop + **anchor-ownership guard** — WindowFromPoint at OCR anchor must resolve (via GetAncestor GA_ROOT) to target top-level, re-checked after activation; else REFUSE, 0 clicks. Capture plan: vis==1.0 → DXGI; occluded → PrintWindow of TkChild client for state/verdict OCR, DXGI only for tile-diff (`dxgi_fallback` flag honest). | 4 live runs own Tk + own decoy: run-save-decoy CONFIRMED 1 click (first change ~198 ms); run-save-nodecoy CONFIRMED ~188 ms; run-clear-decoy UNKNOWN refused `anchor-occluded`, hits=0; run-clear-nodecoy UNKNOWN no-observed-change. Occluder scan ~300–374 ms; PW 36–44 ms; dispatch 31–38 ms; after-OCR ~150–160 ms (T-657-evidence/run-*/report.json). Tests 17 pure ×2 + regression 35 OK. | Own two Tk windows only; transparent+layered overlays could still paint (anchor WFP guards the click anyway); PW may be black on foreign → fallback flag; rects-only foreign data; DWM T-627. Doc: `AV-SHELL-OCCLUSION-WIRE-R0.md`. |
| `tools/av_ocr_topo.py` | `agentview.ocr-topo.v1` | T-652: Tesseract config sweep on own Tk 560×220 subregion crops (title/save/clear/checkbutton) — 17 configs (rgb/gray/thr128/up2x/up3x × psm6/7/11) × 5 frames, warm-up before timing. | title "Invoice export", Save, Clear: **5/5 exact on all 17 configs**; checkbutton caption fragmentary (motivated T-655/658). Evidence: `lab/tasks/T-652-evidence/run/ocr-topo-report.json` + `ocr-topo-table.md`. Tests 11/11. | PARTIAL: own fixture fonts/render only; config ranking is fixture-bound; no arbitrary-text claim. Doc: `AV-OCR-TOPO-R0.md` (+ T-658 checkbox section). |
| `tools/av_checkbox_policy.py` | none (pure stdlib; consumed by T-659) | T-655→T-658: checkbox caption post-processing + ON/OFF state policy. `LABEL='Auto-export'`; caption crop must start **≥22 px after check_x** (geometry-bound, not config-bound); state via calibrated ink-count in `STATE_INDICATOR_BOX` (0 dark→OFF, ≥8→ON, 1–7→ON only with measured anti-aliased signature, else UNKNOWN); `LEAD_TOKENS` incl. true/false. | Caption OCR **exact 15/15** at ≥22 px offset any preprocessing; 16–20 px needs up2x; offset 0 unrecoverable. Ink-count ON/OFF **10/10** vs mean-luma rejected (ON luma 151 → would misclassify OFF) (T-658-evidence/unittest logs; T-655-evidence measured-checkbox.json). Tests `test_av_checkbox_r0.py` 10/10 ×2. | Calibrated to this fixture's off-white Tk checkbox only; check graphics ≠ universal T/F; UNKNOWN is an expected verdict. Six sibling `tools/av_checkbox_*.py` probe modules remain **untracked WIP, not referenced** by any result. |
| `tools/av_click_state.py` | `agentview.click-state.v1` | T-659 (**in-flight, claimed — no result.json**): extends v2 to a *stateful* control — Checkbutton `Auto-export`; verdict CONFIRMED iff ink state **flips** ON↔OFF (both recognised) AND caption still matches. Geometry measured live: checkbutton 110×31 at window (20,100); ON-vs-OFF diff bbox → `INDICATOR_BOX=(28,112,35,120)`, 56 samples OFF=0/ON=21 dark px; `CAPTION_RECT=[42,102,86,27]`; click local (75,115). | One committed live run so far (`lab/tasks/T-659-evidence/run-flip-off-on/report.json`): caption OCR returned garbage `"Rugornres"` → honest **refused, UNKNOWN, click_sent=false, 0 clicks**; occlusion scan clean (vis 1.0, plan all-dxgi). Tests file `tests/test_av_click_state.py` exists. | Not yet a PASS; caption OCR on this crop currently unreliable in the live path (the T-658 policy is pure/offline — wiring gap visible in the evidence). Doc: none yet. |
| `tools/av_canvas_probe.py` (+ `av_canvas_audit.py`, `av_canvas_clean_audit.py`, `av_canvas_recheck.py`, `av_canvas_values_audit.py`) | none | T-650: headless-browser canvas/CSS text as an OCR source — own `data:` page, Edge `--headless=new --screenshot`, Tesseract psm6 on the PNG; PIL reference. | Edge Canvas 38 px: 5/5 exact "Export Saved Invoice 2026" CER 0, OCR p50 **~184 ms**, fresh launch/profile p50 **~1009 ms**; CSS: 5/5 exact, OCR p50 **~321 ms**, launch **~1575 ms**; PIL single **365.21 ms**; PNGs 1040×420 independently re-OCR'd, sha256 audited (T-650-evidence/measured/results.json). Tests 6 OK. | **PARTIAL**: only Edge produced final primary runs — Chrome hit own fixture FileExistsError (warmup filename collision) before launch, so **no Chrome proof**; no headed/live DOM, no UIA, no external pages; no speed ranking. Doc: `AV-CANVAS-BROWSER-R0.md`. |

Adjacent but outside this lineage (listed so they are not mistaken for shell tools):
`av_dxgi_*` (T-624/T-629 capture backend probes), `av_display_hw_*` (display inventory),
`av_uia_*`/`av_shell_uia_merge.py` (`AV-SHELL-UIA-ADAPTER-R0.md` — offline UIA adapter, not a live
tree demo), `av_attention_*`/`av_event_*` (R3 attention/event-model line), `av_terminal_llm_*`
(T-628 LLM eval), `av_glyph_*` (T-618/T-625 glyph atlas — negative Tk-template result),
`av_ocr_*` non-topo probes (T-594–T-612 OCR environment line).

## 2. Lineage / dependency map

```
T-614 av_shell_capture (PrintWindow sensor)          T-620 av_screen_terminal   T-621 av_oracle_exam
        │                                                     │                        │
T-627 av_shell_pilot ── T-631 av_shell_action ── T-635 av_shell_task ── T-636 attention policy
        │              (T-638 adapters, T-641 opt-in gate)         │                  (av_shell_attention, T-643)
        │                                                          ▼
        │                                          T-646 av_shell_v1 (CLI: capture→diff→OCR→eid→view→click→verdict)
        │                                                   │  T-647/T-649/T-662 av_shell_view (see/brief/delta green offline; no live agent)
        │                                                   │  T-651 hardening (warmup, events.agent.jsonl)
        │                                                   │  T-648 av_shell_sequence (PARTIAL: guarded multi-step)
        │                                                   ▼
        │                                          T-652 av_ocr_topo (17 Tesseract configs)
        │                                                   │
        │                                          T-655 stale ──► T-658 av_checkbox_policy (caption ≥22px, ink-count)
        │
        └── T-654 av_click_text (OCR-found click point) ──► T-656 av_occlusion (capture/ownership policy)
                                                              │
                                        T-657 av_click_text_v2 (policy + anchor-ownership guard)
                                                              │
                                        T-659 av_click_state (state-flip verdict on Checkbutton) — IN FLIGHT, claimed

T-653 av_shell_smoke (offline regression runner) — PARTIAL, verifier defects ──► T-661 SMOKE-FIX — IN FLIGHT, claimed
T-650 av_canvas_probe (headless-browser OCR source, PARTIAL — Edge only)
```

Hard dependencies actually imported: `av_click_text_v2` reuses `av_occlusion` (scan/visible_fraction/
WindowFromPoint/clip) + `av_click_text` band-OCR/parse/find/guard skeleton; `av_click_state` reuses
`av_click_text_v2` plan + `av_checkbox_policy` state/caption; `av_shell_v1` reuses `av_shell_capture`
tile/diff, `av_shell_task.update_state/same_element`, `av_screen_terminal` render, `av_shell_action`
`run_action_loop`. `av_shell_smoke` imports nothing — it shells out to `unittest` on fixed module names
and re-validates saved evidence JSON.

## 3. Open gaps (as of this writing)

1. **Smoke runner defects (T-653 → T-661).** `tools/av_shell_smoke.py` is not a green console: its own
   unittest-output parser treats `OK (skipped=0)` as FAILED; it expects the T-635 frame template
   `0..4` while the real artifact is `1..5`; T-636/mutation negative checks are misaligned. The seven
   underlying modules are green (98 tests). **T-661 is claimed, not finished** — no result.json.
2. **Foreign-window capture — first measurement done (T-663 PASS).**
   `docs/nexus/AV-SHELL-FOREIGN-CAPTURE-R0.md` + `tools/av_foreign_probe.py` measured all three
   capture paths against a real foreign WinUI window (own spawned notepad.exe, 3 runs/path):
   PrintWindow(PW_RENDERFULLCONTENT) OCR-exact 11/11 incl. under verified occlusion (~0.3–0.9 s);
   PW_CLIENTONLY exact 9/9 with a constant 18.2% black band; DXGI ~30–100× faster but returns the
   *composited topmost* surface, not the target (foreign pixels captured 3/3 when unraised;
   probe text lost under occlusion 2/2 where PW stayed exact). Limits: ONE foreign toolkit
   (notepad/WinUI); GPU/Electron/Qt untested; Store-Notepad re-parenting noted. The
   `printwindow_clip` policy branch is now measured-supported for this class — not a general
   guarantee. DXGI's occlusion gate (`visible_fraction`/`WindowFromPoint`) proved necessary live:
   z-order on this desktop is unstable.
3. **No runtime wiring into a persistent agent loop.** `av_shell_v1` is a per-invocation CLI;
   `run_action_loop` exists but the opt-in live bridge (`HARNESS_AV_ACTION_LOOP=1`, T-641) fails
   closed — real live adapters through it are not implemented. Nothing runs unattended.
4. **DWM quirk (T-627).** Documented composition/DWM behaviour on this host affects capture timing
   and is carried as a caveat in T-631/T-656/T-657; not root-caused.
5. **OCR remains the bottleneck and the fragile point.** Warm per-changed-frame path is
   ~200 ms OCR + ~200 ms frame latency on this fixture; cold scans are 650–1550 ms; small-button and
   checkbox-caption OCR is geometry-bound (T-652/T-658) and just failed live in T-659's first run.
   SM_SWAPBUTTON=1 host quirk requires RIGHT-button SendInput flags.
6. ~~**`av_shell_view` delta replay contract still red**~~ **RESOLVED T-662**: `see`/`brief`/`delta`
   work on real T-635 evidence — CLI `delta 1 2` rc0, 36/36 tests OK. Root cause was viewer-side:
   `expected_rev` was checked against the INPUT body header instead of the RESULT revision, and
   there was no rewind guard. Fixed in `av_shell_view.replay_delta` only;
   `av_screen_terminal` strict parser unchanged and still rejects the banner itself.
7. **In-flight tasks with evidence but no verdict:** T-659 (one live run, refused honestly) and
   T-661 (claimed, no evidence dir yet). Six `tools/av_checkbox_*.py` sibling probes are untracked
   WIP not referenced by any result.
8. **Evaluation honesty:** `AV-SHELL-EVAL-R0.md` (T-640) records that no comparative
   screenshot-CUA vs UIA/AgentView vs terminal experiment exists; superiority claims are hypotheses.
   T-650 proves headless Edge rendering is OCR-legible, not that it is fast or general.

## 4. Cheap repro (offline, no GUI)

```
# from repo root; all are pure-stdlib unittest modules (system python OK for most)
python -B -m unittest tests.test_av_shell_task tests.test_av_shell_v1 tests.test_av_shell_v1_hardening \
    tests.test_av_shell_action tests.test_av_shell_action_injectable tests.test_av_shell_action_optin \
    tests.test_av_shell_action_contract tests.test_av_shell_pilot_contract tests.test_t636_attention_policy \
    tests.test_av_shell_attention_r0 tests.test_av_screen_terminal tests.test_av_oracle_exam \
    tests.test_av_occlusion tests.test_av_click_text tests.test_av_click_text_v2 tests.test_av_click_state \
    tests.test_av_checkbox_r0 tests.test_av_ocr_topo tests.test_av_shell_sequence_r0 tests.test_av_shell_sequence_state \
    tests.test_av_shell_view tests.test_av_shell_smoke tests.test_av_canvas_r0
```

The regression runner `python -B tools/av_shell_smoke.py` executes a fixed offline subset --
its `MODULES` tuple in `tools/av_shell_smoke.py` (13 modules as of T-666:
test_av_shell_v1, test_av_shell_v1_hardening, test_av_shell_task, test_av_shell_action,
test_t636_attention_policy, test_av_screen_terminal, test_av_oracle_exam,
test_av_click_state, test_av_click_text_v2, test_av_checkbox_r0, test_av_ocr_topo,
test_av_shell_sequence_state, test_av_shell_view) -- plus saved-evidence contract checks for
T-631/T-635/T-636/T-646/T-651/T-662/T-663/T-664. `tests.test_av_foreign_probe` does not exist.

Live runs need the T-624 dxcam venv (`%TEMP%\av-dxcam-t624\venv\Scripts\python.exe`) and create only
own Tk windows; e.g. `python -B tools/av_shell_v1.py --dry-run --brief --json` is the pure-offline
demo. Do NOT treat a green unittest run as a live-shell PASS — the modules' own docs carry the limits.
