# T-285 — E-0212 live dev on existing B1/B5 (bounded 4 asks; stop conditions triggered)

**Verdict: PASS (bounded review executed; dev/post-hoc only; no rollout/M1/held-out claim).** Exactly 4 `/ask` were executed on the temp stand 8792/8797 with single-flight lock (`20261217-173453`), max caps respected and no retries. E-0212 stop conditions were met: **3/4 rows FAIL/error (`ответ модели обрезан`, finish_reason=length)** and **both parent slot validations invalid**; **0/2 accepted** (base and host slots). No prompt/default/E-0208/sealed/loopmod/accept/gates changes; active PID 7124/GUI untouched.

## Execution

- Input: T-172 parent tasks B1/B5, decomposed via current T-279 `decompose_task(..., slot_contract=True)` (saved `plans.json`/`questions-b1-b5-slots.json`); prompt suffix `b1-slots-prompt-v1`; assignments part1 working-1..5, part2 undeclared-1..5; source snapshot hashes in `sources-snapshot.json`.
- Temp runner: `C:\\111\\herness-lab\\e2e-headless.ps1 -QuestionsPath ... -Suite rough -OutDir lab/tasks/T-285-evidence/raw-dev -TimeoutSec 180`; temp root 8792/8797, lock free before; exactly 4 rows in result, one run per row; no retries. Active 8791 was not used.
- All four rows were already executed in the single batch when the first FAIL was observed; after analysis no further asks/retries were made (no run-to-pass). Preserve all rows.

| question | verdict/kind | calls | seconds | raw answer / slot parse |
|---|---:|---:|---:|---|
| b1-part-1-slots | FAIL/error | 4 | 19.6 | `остановлен: ответ модели обрезан (попыток 5)`; `no_slot_json` |
| b1-part-2-slots | PASS/ok | 4 | 21.2 | 2211-char answer with valid JSON; 5 slots (`undeclared-1..5`), no working slots |
| b5-part-1-slots | FAIL/error | 10 | 43.3 | `остановлен: ответ модели обрезан (попыток 11)`; `no_slot_json` |
| b5-part-2-slots | FAIL/error | 12 | 45.6 | `остановлен: ответ модели обрезан (попыток 13)`; `no_slot_json` |

Failure-mode evidence: row1 journal `step/error обрезано по лимиту токенов (finish_reason=length)` after read attempts; row3 same after 10 calls; row4 same after 12 calls. Row2 `step/error провайдер не сообщил расход…` is the existing non-retry telemetry caveat; row2 PASS only.

## Validator outcomes (T-279 `synthesize_from_answers` -> T-266 `b1-slots-v1`)

| parent | base verdict | host-slot verdict | calls / cap | seconds / cap | slots filled | unfilled | errors |
|---|---:|---:|---:|---:|---:|---:|---|
| B1 | PARTIAL | PARTIAL | 8 / 48 | 40.8 / 300 | 5 | 5 | `group_count working:0`; missing working-1..5 |
| B5 | FAIL | FAIL | 22 / 48 | 88.9 / 300 | 0 | 10 | group_count 0/0; missing all 10; `no_slots` |

- **Total 30 calls** (≤48 total/per-parent caps); both parents under 300 s; calls/seconds by row are in `dev-analysis.json`.
- **0/2 host-valid** and **0/2 base-accepted**; old T-172 baseline was also 0/2 accepted. No improvement claim.
- `semantic_review_required=true`, `semantic_verdict=null`, `verdict_scope=host_slots_only`; no independent/blind manual semantic review was performed (and no host-valid parent to accept). B1-part-2's visible answer/slots are not counted as a parent acceptance.
- Stop conditions hit: FAIL/error/truncated (3 rows), missing/invalid slots (2 parents), no full 5+5. Per E-0212 rule: stop/reject, preserve rows, no retries/rerun; this is not held-out, not rollout, not M1 acceptance. No prompt/default changes made.

## Evidence

`REPORT.md`, dev-analysis.json and dev-analysis.txt, `dev-analysis-run.txt`, `raw-dev/20261217-173453/*` (result, telemetry, streams, journals, warm logs, console), `plans.json`, `questions-b1-b5-slots.json`, `sources-snapshot.json`, `prepare_e0212.py`, `analyze_dev.py`, `e2e-console.txt`, `scope-check.txt`. E-0212 registry updated with this bounded dev result (prereg sealed file unchanged).
