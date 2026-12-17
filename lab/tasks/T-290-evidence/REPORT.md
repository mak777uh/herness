# T-290 — BUG-024 P0: raw protocol/tool fragments marked PASS/ok → host finalization FAIL

**Verdict: PASS (bounded host-finalization fix + exact T-288 regression fixtures; no rerun, no prompt/bank/answer changes, no active/sealed file changed).** T-288 U03/U04 runtime rows are now classified as **FAIL/error** at host answer finalization instead of PASS/ok; valid U01/U05 remain PASS/ok.

## RED (before fix; `repro_red.py`, `red-current.json`)

- Exact T-288 raw rows: **U03 PASS/ok** (literal DSML tool-call markup containing `read /mnt/docs/PARTS-VECDHT-R3-R4.md`; 1 call/4.3s) and **U04 PASS/ok** (`read /mnt/docs/RECOVERY.md 136`; 3 calls/11.1s).
- `accept.check` with the T-288 `rough` criteria returned **True** for U03/U04 (and U01/U05); `user_message.human_message(PASS)` returned `ok` and the raw fragment for both.
- Root cause:
  1. **Loopmod plain-final path:** `/ask` sets `HS_DIRECT_PLAIN=1` (`core-rs/src/main.rs`); `loopmod` accepts any nonempty plain reply that does not start `TOOL `/`BLOCKED` as `run/end` (stripping `DONE`), including after tool calls. No protocol/tool-fragment classification before recording completion.
  2. **Host acceptance completion path:** `accept.py` returns `unknown-cost` when provider cost is missing (both U03/U04 journals have this step/error) before checking direct/anchored completion; `completion_done()` only requires a nonempty `run/end` not starting `шаги кончились`/`остановлен`. Thus `require_status=done` passes via the D-54 unknown-cost completion path even for raw fragments; `allow_direct` would also accept U03's no-tool raw fragment.
  3. **Host display finalization:** `room_ui.run_task` mapped `PASS` + nonempty raw answer to `kind=ok` and `user_message` returned the raw fragment without a final-answer classifier.
- This is consistent with T-289 adjudication: U03/U04 were false-ready; U01/U05 valid.

## Fix (minimal, host finalization)

- New bin/answer_finalization.py:
  - `protocol_fragment_problem(answer)` — narrow whole-answer classifier: raw DSML tool-call markup (fullwidth or ASCII markers), a single unexecuted tool command line (`read `/`list `/`search ` + argument), or a pure tool/protocol transcript. It skips honest stop strings (`остановлен...`, `ждёт человека`, `шаги кончились`, `делать нечего`); ordinary prose mentioning a path/tool word and bare integer answers remain valid (no T-264 strict-count regression).
  - `finalize_verdict(answer, verdict, verdict_reason)` — if protocol fragment: downgrades `PASS` to `FAIL` and attaches `PROTOCOL_FRAGMENT`/`finalization` reason; leaves raw answer and journal untouched. `UNKNOWN` stays UNKNOWN.
- `bin/room_ui.py`: after reading raw answer and before `human_message`/`done`/history, calls `finalize_verdict`; `ui.ask.finish` emit moved after finalization so outcome reflects the downgraded verdict. Raw answer is preserved; verdict/kind in returned row and done/history become **FAIL/error**.
- `bin/user_message.py`: for a classified protocol fragment returns a generic human error (`kind=error`) instead of echoing DSML/command markup; raw answer remains in row/journal/answer fixture.
- **Sealed/pinned files deliberately untouched:** `core-rs/src/loopmod.rs` and `bin/accept.py` are byte-identical to HEAD (W03/E-0207 and accept canonical pins intact; test_contracts 91/91). The core loopmod/accept paths remain the root-cause locus; this bounded fix intercepts their false PASS at host answer finalization. A sealed successor PREREG would be required to change the sealed core path itself; not done here (no bypass).
- Exact raw snippets copied byte-for-byte from T-288 into tests/fixtures/t290_u01.txt, `t290_u03.txt`, `t290_u04.txt`, `t290_u05.txt` (hash matches); tests tests/t290_protocol_fragment_cases.py **12/12**.

## GREEN (after fix; `repro_green.py`, `green-current.json`)

| row | before | after host finalization |
|---|---|---|
| U01 | PASS/ok | PASS/ok (unchanged) |
| U02 | FAIL/error | FAIL/error (unchanged) |
| U03 | PASS/ok | **FAIL/error — PROTOCOL_FRAGMENT** |
| U04 | PASS/ok | **FAIL/error — PROTOCOL_FRAGMENT** |
| U05 | PASS/ok | PASS/ok (unchanged) |
| U06 | FAIL/stalled | FAIL/stalled (unchanged) |

- T-290 regression: **12/12**; `test_accept.py` **41/41**; `test_contracts.py` **91/91**; `recovery_cases.py` **32/32**; py_compile rc0; D-68 test in `test_journal_usage.py` passed after allowing honest `BLOCKED` text (CI fix follow-up). No rerun of T-288, no prompt/bank/answer edits, no registry/prereg/active changes. Residual: direct `accept.check` on legacy raw journals still returns PASS in isolation because sealed `bin/accept.py` was not changed; the `/ask` host finalization guard is authoritative for runtime rows/done/history/display. This is **not** a full core-loopmod fix; sealed successor prereg remains for that.

Evidence: `REPORT.md`, red-current.json/.txt, green-current.json/.txt, `repro_red.py`, `repro_green.py`, `t290-tests.txt`, `test-accept.txt`, `test-contracts.txt`, `recovery-tests.txt`, fixtures above, `code.diff`, `summary.json`.
