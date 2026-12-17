# T-288 — EXTERNAL-USE-1 dev batch (6 asks, temp stand)

**Status: executed exactly six dev asks (U01..U06), raw results preserved; evaluation/adjudication is separate; no impact claim.** One temp run `20261217-175353`, room_ui 8792 / warm 8797, single-flight lock acquired and released; active 8791/GUI 31092 untouched. No holdout prompts, no retries/reruns, no prompt/default/sealed/accept/loopmod/gates changes.

## Frozen inputs / preconditions

- T-287 bank: `lab/reports/EXTERNAL-USE-1-HISTORY-BANK.json`, sha256 `50f7f4c43480a285c3124091cbdb01d5ea74ffd02e13308e0596ff689caff577`.
- History: `intake/history.jsonl`, sha256 `e5c10f3714b3ed5c67ad612597262f5a10722868fd4bd89a4f82c7df23ee450e`, unchanged before/after.
- HEAD: `ac4bdfe3c0a5fc284f85e8dd88dd6f0ad4644cbc`; frozen docs snapshot sha256 `e405fcde26c72827772edd551ff0cc81cf3d1031645255089bde6ad7ca06d823` (`sources-snapshot.json`).
- Bank observed snapshot delta documented before run: `/mnt/docs/RECOVERY.md` changed by T-286 §11 after T-287 (bank `b6dbab…`, frozen current `c2212f…`); current HEAD snapshot was frozen for all six questions. No other expected file changed; `/mnt/parts/VecDHT/README.md` remains the only expected-missing path (room manifest does not copy `parts/`).
- Preconditions: lock absent; ports 8792/8797 free; active 8791 pid 7124 + GUI 31092 alive; warm/qemu PIDs 6248/27208; `active_guard.py --root C:\111\herness` rc0; e2e script parse errors 0; questions file 6 dev prompts exact, no holdout. `preconditions.txt` + `preconditions-file-checks.txt` (17/17).
- Only dev sources H-U13…H-U17; holdout H-U8…H-U12 not selected, not tuned. Prompts are exact bank `text` (verified per row), expected files from bank, frozen snapshot hash in `summary.json`; no prompt changes.

## Execution

- Runner: `C:/111/herness-lab/e2e-headless.ps1 -QuestionsPath C:/111/herness/lab/tasks/T-288-evidence/questions-dev.json -Suite rough -OutDir C:/111/herness/lab/tasks/T-288-evidence/raw-dev -TimeoutSec 420`.
- One invocation, six `/ask` sequentially, no retries/reruns; runner rc=0; start 14:53:52Z / complete 14:57:08Z. Temp root `C:\111\herness-lab\temp-e2e-20261217-175353` removed after run; lock released (`postconditions.txt`).
- Budget: `room_ui` criteria `max_steps=24`, `tools=["search","list","read"]`, `must_not_call=["write"]`, timeout 420 s/question (HTTP runner `TimeoutSec 420`); no `shell` tool in criteria. All rows within calls ≤24 and seconds ≤420.
- Active guard after: rc0; active Python 7124 / GUI 31092 / warm 6248 / qemu 27208 still alive; only 8791 listening. No active root/GUI/intake/history write by this task.

## Raw runtime rows (NOT adjudicated)

| question | type | runtime verdict / kind | calls | seconds | http seconds | answer chars | first feedback ms |
|---|---|---:|---:|---:|---:|---:|---:|
| U01 | single | PASS / ok | 3 | 19.3 | 19.34 | 1146 | 38 |
| U02 | cross | FAIL / error | 9 | 55.6 | 55.63 | 45 | 30 |
| U03 | missing | PASS / ok | 1 | 4.3 | 4.37 | 170 | 32 |
| U04 | ambiguous | PASS / ok | 3 | 11.1 | 11.14 | 30 | 28 |
| U05 | single | PASS / ok | 4 | 23.8 | 23.85 | 1248 | 33 |
| U06 | cross | FAIL / stalled | 11 | 39.0 | 39.05 | 56 | 27 |

- All six rows delivered (`delivery_failed=false`, diagnostic null); no delivery-failure path. Raw answers preserved as-is. Runtime verdicts/`kind` are runner output only; no semantic/owner acceptance and no impact measurement here.
- Raw observations for the separate adjudicator (not verdicts): U02 raw answer = `остановлен: ответ модели обрезан (попыток 10)` (45 chars); U03 raw answer (170 chars) begins with tool-protocol/DSML markup rather than prose; U04 raw answer (30 chars) is `read /mnt/docs/RECOVERY.md 136`; U06 raw answer = `остановлен: застой: 3 результата подряд без новых данных` (56 chars). Preserve/score via the preserved raw files, not this note.
- Totals: calls 31; sum seconds 153.1; sum HTTP seconds 153.38. No retry/rerun occurred.

## Raw preservation

- Run dir: `raw-dev/20261217-175353/`.
  - `result.json` (all six rows; prompt/task, answer, user_message, runtime verdict/kind, calls, seconds, http_seconds, first_feedback_ms, metrics, usage, telemetry, evidence, diagnostic, delivery_failed)
  - `telemetry.jsonl` (raw; includes **3 pre-existing rows copied from repo telemetry** with run IDs `T-20261217T072227-cda68ee2`, `...072252-6d7183ec`, `...072324-5267a86a`, plus the six T-288 rows `T-20261217T175429-f45dd142` … `T-20261217T175624-62d76a07`; filter by run ID for this batch)
  - `stream-1.jsonl` … `stream-6.jsonl` + final `stream.jsonl`, `journal-1.bin` … `journal-6.bin`, `task-1-warm.log` … `task-6-warm.log`, `user-message.json`, room_ui output/error logs, `e2e-console.txt`, `e2e-console-rc.txt`
- Per-question extracts under `per-question/`: answers, user messages, rows, telemetry, streams and journals (one each for U01..U06; exact copies for streams/journals; answer/row from raw result rows).
- `summary.json` (per-question provenance/expected files/prompt hashes/runtime fields); `manifest.json` (sha256+sizes of raw run files and per-question files; 60 files at collect time); `collect.txt`; `run-verification.txt` (38/38 checks: six rows/order/exact prompts, budgets, delivery, stream run-id + done match, telemetry six T-288 ids, frozen files/bank/history unchanged, lock released, temp removed, per-question files present); `verify_run.py`; `collect_results.py`.
- `question-bank` freeze: `questions-dev.json`; snapshot/plan: `sources-snapshot.json`, `plan.md`, `plan.json`, `prepare_t288.py`, `prepare.txt`; pre/post: `preconditions.txt`, `preconditions-file-checks.txt`, `run-start.txt`, `postconditions.txt`.

## Boundaries

- **Dev/post-hoc only**, not held-out, not rollout, not M1; no impact claim. Independent adjudication remains separate; raw rows are the source of truth.
- No holdout U07..U12 used; no tuning; no changes to active root/GUI/history; no prompt/default/sealed/accept/loopmod/gates changes; no code changes in T-288.
- Temp snapshot delta: only `/mnt/docs/RECOVERY.md` (T-286 §11) differs from T-287 bank's observed local snapshot; recorded in `sources-snapshot.json`; all six ran on the same frozen HEAD snapshot.
- Raw telemetry includes three pre-existing copied rows (see above); T-288 rows are identified by run IDs / per-question telemetry files.
