# T-539 — narrow-window readiness visibility

**Verdict: PARTIAL.** Checked on unchanged GNU release binary and one offscreen frame; no deploy, no active GUI interaction, no new test run for the narrow slice. Source is restored to the clean `1a9dba5` baseline after an unverified WIP was abandoned.

## Offscreen check

- Engine used: existing `C:\111\herness-ui-rs\target-t435\release\herness-ui.exe` (2026-12-20 03:28:33 local, SHA-256 `095293E8A065688EF9165869D7583724D72C4BFCBEBE27397C781D9B651FCC8C`). Not installed; new build for this verification was not needed because only the baseline is assessed.
- `--screenshot <frame> --size 1024x768 --screenshot-delay-ms 9000 --root <temp>/root` with `HERNESS_UI_HOME=<temp>`, under evidence `temp-home/`. Process exit **0**; ~10.61 seconds elapsed; the log records `readiness deep 1 ms ok=false` and `снимок окна` in the temp-home; stdout/stderr logs are empty.
- Original image: [shot-1024x768.png](../tasks/T-539-evidence/shot-1024x768.png), PNG **1280×960 physical**, @1.25 => **1024×768 CSS** (1600×900 1280×720 frame is not used as narrow-window proof). SHA-256 `1824b6543ed6d873a574a3eaddbbd1d3fa32fc8c02311796505973fd27475364`.
- Visual review via `read_image`: there is no inline sidebar. The complete top-right chip **«комната: временно не готова»** and its red dot are at the right edge, unclipped. At the bottom, the composer placeholder is «Напиши сообщение…» and the orange status line underneath reads **«ввод активен · комната не готова: сообщение сохранится во Входящие (pending)»** (wrap is not required at this width). Readiness is therefore visible on an always-visible surface and is not color-only. Typing alone does not send or persist a message: this is a consequence of Send/Enter on a non-empty draft. The old «ввод недоступен» wording from R0 is obsolete after `1a9dba5`.
- [frame-check.json](../tasks/T-539-evidence/frame-check.json): 1280×960; bright top-right text pixels present in the check region; log names the saved frame. No benchmark or claim of OCR/automated semantic recognition. [client.log](../tasks/T-539-evidence/temp-home/logs/client.log) is the isolated capture log.

## Code review: remaining gap (honest boundary)

At widths below `DRAWER_BREAKPOINT` (1100 CSS) the sidebar drawer has no inline layout. In the inspected baseline, the not-ready diagnostic block, «Подробности» and «Проверить снова» only exist in the drawer and it is closed at first open. The status chip is informative, not a details control; neither the chip nor composer has a new details tooltip/button in this checked baseline. The composer status reason still contains «см. статус слева» in the app code (not printed on this frame), while the narrow frame has no inline left-hand diagnostics; this is an accessibility/usability gap, not missing top evidence. A reader can see the state and is correctly told the input is active, but cannot see the detailed cause or recovery action without opening/switching UI (navigation not exercised).

The screen-visible condition and status line are verified. No interactive details affordance, hover, keyboard access or new unit guard was implemented/verified in this recorded baseline. The follow-up remains for the narrow-inline-diagnostics slice.

## Documentation and evidence

- Updated `docs/UI-READINESS-WARNINGS-R0.md` with a narrow-layout section, what is actually visible, pending semantics, and the unverified details boundary.
- [verify-frame.py](../tasks/T-539-evidence/verify-frame.py) / `frame-check.json` (exit 0) verify original image lineage/dimensions and the temp-home capture log. [shot.out](../tasks/T-539-evidence/shot.out) and [shot.err](../tasks/T-539-evidence/shot.err) show no stderr output. No image resampling or mock substituted for the frame.
- T-538 independent check: its offscreen 1280×720 frame had hint pixels (173,178,184) on (21,21,23); my measurement result is in `lab/tasks/T-538-evidence/independent-measure.jsonl`. No new T-538 source changes, no second commit/result overwrite.
- **Execution note:** saved WIP from an attempted T-539 tooltip guard was reverted; it was never compiled or committed. Only this baseline evidence/results are certified. The temporary changes to app.rs do not ship.
