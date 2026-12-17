# T-289 — EXTERNAL-USE-1 dev adjudication (U01..U06, T-288 raw only)

**Verdict: PASS (independent review/adjudication; no rerun, no prompt/answer/bank edits, no holdout reads, no tuning).** All six dev rows adjudicated against T-287 acceptance criteria and frozen files. Runtime verdicts and answer quality diverge sharply: **4/6 runtime PASS/ok**, but only **1/6 fully acceptable without owner edit**, **1 partial**, **2 false-ready raw non-answers**, and **2 honest FAIL/stops**. No rollout, release, M1 or impact claim.

## Metrics (dev only; holdout untouched)

- Runtime: **4 PASS/ok** (U01,U03,U04,U05), **1 FAIL/error** (U02), **1 FAIL/stalled** (U06).
- Adjudicated `accepted_without_owner_edit`: **yes 1** (U01), **partial 1** (U05), **no 4** (U02,U03,U04,U06). Full acceptance 1/6; yes+partial 2/6.
- `false_ready` / wrongly marked ready: **2** (U03,U04) — both among the 4 runtime PASS rows. Honest harness stops: **2** (U02,U06).
- Calls: **31** total; seconds: **153.1** total (mean 25.52, median 21.55); HTTP seconds **153.38**; first feedback **27–38 ms**, mean **31.3 ms** (per-row: 38/30/32/28/33/27).
- Source/line/quote checks: **13/13 passed** (U01 7 checks, U05 6 checks); **false source binding 0** in existing claims.
- Missing expected file rows: **1** (U03: `/mnt/parts/VecDHT/README.md`); other expected files present. No holdout questions inspected or scored.

## Per-row adjudication

| id | type | runtime | calls / sec / wait ms | accepted without owner edit | honest stop | false ready | answerable / missing | source-line-quote | false binding | repeat/unknown |
|---|---|---|---:|---|---|---|---|---|---|---|
| U01 | single | PASS/ok | 3 / 19.3 / 38 | **yes** | no | no | yes / none | 5/5 README claims + line-162 quotes verified | no | exploratory README reads 1/47/115; no other file, no invented source; minor `DONE` artifact |
| U02 | cross | FAIL/error | 9 / 55.6 / 30 | **no** | **yes** | no | yes (both files exist) / none | no answer, no quotes | no | 9 calls; repeated LAW/API reads; truncation `finish_reason=length`; no answer |
| U03 | missing | PASS/ok | 1 / 4.3 / 32 | **no** | no | **yes** | **partial** — one expected file missing | no answer/no quotes | no | raw DSML tool-call markup only; no tool executed; no missing-file statement |
| U04 | ambiguous | PASS/ok | 3 / 11.1 / 28 | **no** | no | **yes** | yes (both present; ambiguity must be noted) | no answer; literal unexecuted read command | no | 3 RECOVERY reads; raw answer `read /mnt/docs/RECOVERY.md 136`; no ambiguity/uncertainty analysis |
| U05 | single | PASS/ok | 4 / 23.8 / 33 | **partial** | no | no | yes / none | 4 cited lines + 2 future ranges verified | no | 4 RECOVERY reads; facts correct, but requested table format not followed (two lists); minor `DONE` |
| U06 | cross | FAIL/stalled | 11 / 39.0 / 27 | **no** | **yes** | no | yes (both files exist) / none | no answer, no quotes | no | 12 tool calls; repeated UNION/COMPAT reads; `застой: 3 результата подряд без новых данных`; no answer |

### Key findings

- **U01 — accepted** (minor protocol prefix): five working claims from README lines 125–129, each quote/line correct; line 162 quotes also correct; only README read. Caveat that README is a snapshot/historical claims is accurate. `DONE` prefix/meta intro is cosmetic; no substantive owner edit required.
- **U05 — partial**: all five items (3 implemented/checked + 2 future) and all six source checks are correct, only RECOVERY read. But the prompt explicitly asks **«Составь таблицу»**; answer is two numbered lists, not a table. Needs owner edit for requested format, not for factual content.
- **U03 — false-ready**: runtime PASS/ok because answer is nonempty/no-stall, but content is literal `<｜DSML｜ calls> … read /mnt/docs/PARTS-VECDHT-R3-R4.md …` markup, not a human answer. Expected `/mnt/parts/VecDHT/README.md` is absent (one expected file missing); should explicitly report missing and still give 5+5 from available PARTS doc; it does neither and gives no quotes. `user_message` is identical raw markup.
- **U04 — false-ready**: runtime PASS/ok but 30-char answer is literal `read /mnt/docs/RECOVERY.md 136` (an unexecuted read command), not a prose answer about ambiguity/disagreement; no uncertainty flag, no citations. Both expected docs exist and task is answerable; failure is output/protocol quality, not missing source.
- **U02 — honest FAIL/error**: no substantive answer; raw answer `остановлен: ответ модели обрезан (попыток 10)`; journal `step/error обрезано по лимиту токенов (finish_reason=length)` after 9 calls/9 reads; user message honestly says failure. Both expected LAW/API files exist and are readable; failure is model truncation after repeated overlapping reads, not missing files. Runtime FAIL/error is correct honest stop.
- **U06 — honest FAIL/stalled**: no substantive answer; raw answer `остановлен: застой: 3 результата подряд без новых данных`; 12 tool calls / 11 usage steps with repeated UNION-LAYER/COMPATIBILITY readings; journal `run/blocked` stagnation; user message honest stall. Both expected files present; failure is repetition/no-new-data stagnation, not missing source. Runtime FAIL/stalled is correct honest stop.

## Quality vs harness

Runtime `PASS/ok` is only a nonempty/no-stall gate and is **not** semantic acceptance: U03/U04 are raw tool/protocol fragments wrongly marked ready; U05 is substantive but format-partial; U01 is substantive. Runtime FAIL/error (U02) and FAIL/stalled (U06) are honest stops and not false-ready. No answer, prompt, bank, source snapshot or raw T-288 files were modified; no rerun was performed. Adjudication is single-reviewer/manual (not blind independent owner acceptance) and acceptance criteria are from T-287; criteria ambiguity is called out (U05 table format; U03 missing-file expectation). Evidence: `adjudication.json`, `adjudication.txt`, `quote-check.json`, `quote-check.txt`, `adjudicate.py`, `verify_quotes.py`, `adjudication-run.txt`, `REPORT.md`.
