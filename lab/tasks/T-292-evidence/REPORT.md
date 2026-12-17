# T-292 — EXTERNAL-USE-1 holdout batch (U07..U12, temp stand)

**Status: executed exactly six holdout asks U07..U12 once, raw results preserved; no scoring/tuning/adjudication/impact claim in T-292.** One temp run `20261217-184842`, room_ui 8792 / warm 8797, single-flight lock acquired and released; active 8791 PID 9624 / GUI 31092 untouched. No dev prompts, no retries/reruns, no prompt/bank/default/sealed/accept/loopmod/gates changes.

## Frozen inputs / preconditions

- T-287 bank: `lab/reports/EXTERNAL-USE-1-HISTORY-BANK.json`, sha256 `50f7f4c43480a285c3124091cbdb01d5ea74ffd02e13308e0596ff689caff577` (unchanged before/after).
- History: `intake/history.jsonl`, sha256 `e5c10f3714b3ed5c67ad612597262f5a10722868fd4bd89a4f82c7df23ee450e`, unchanged before/after.
- HEAD: `caa8fdd8ad63dfd0e76db826034b351256f87a74` (includes T-290/T-291 BUG-024 host finalization fix; `bin/answer_finalization.py` present).
- Holdout frozen docs snapshot: `sources-snapshot.json`, sha256 `eb230f88e79ca423bd1d00512a779022d85bb8de6340a8068aab5ff7fa7eb3f4`; 10 expected paths.
- Same frozen snapshot as T-288: T-288 snapshot sha256 `e405fcde26c72827772edd551ff0cc81cf3d1031645255089bde6ad7ca06d823` (file hash `20f381…`); **all overlapping files equal T-288 frozen hashes**. Additional holdout files `/mnt/STATUS.md` and `/mnt/NOT-CLAIMED.md` match T-287 bank observed hashes. `/mnt/docs/RECOVERY.md` is the same frozen T-288 version (`c2212f…`); the older T-287 observed `b6dbab…` delta (T-286 §11) is documented in `sources-snapshot.json`.
- Expected-missing: `/mnt/lab/ISSUES.md`, `/mnt/lab/tasks/board.json` (lab is not copied into the room; `lab/room.json` manifest). All other holdout expected files exist.
- Preconditions (held): lock absent; ports 8792/8797 free; active 8791 PID 9624 + GUI 31092 + warm 26260/qemu 9900 alive; `bin/active_guard.py --root C:\111\herness` rc0; e2e script parse errors 0; questions file exactly six holdout prompts, no dev prompt/id. `preconditions.txt`, `preconditions-file-checks.txt` **20/20**.
- Scope: only holdout U07..U12 (D07..D12); dev U01..U06 not selected/not rerun; no holdout tuning or scoring. Exact prompts from bank verified per row; no prompt text changes.

## Execution

- Runner: `C:/111/herness-lab/e2e-headless.ps1 -QuestionsPath C:/111/herness/lab/tasks/T-292-evidence/questions-holdout.json -Suite rough -OutDir C:/111/herness/lab/tasks/T-292-evidence/raw-holdout -TimeoutSec 420`.
- One invocation, six `/ask` sequentially, no retries/reruns; runner rc0; start 15:48:41Z / complete 15:53:07Z. Temp root `C:\111\herness-lab\temp-e2e-20261217-184842` removed; lock released (`postconditions.txt`).
- Budget: room_ui criteria `max_steps=24`, tools `read/list/search`, `must_not_call=["write"]`, timeout 420s/question (HTTP `TimeoutSec 420`); no `shell` tool. All rows calls ≤24 and seconds ≤420.
- Active guard after: rc0; active Python 9624 / GUI 31092 / warm 26260 / qemu 9900 still alive; only 8791 listening. No active root/GUI/intake/history write by this task.

## Raw runtime rows (NOT scored/adjudicated)

| question | type | runtime verdict / kind | calls | seconds | http seconds | answer chars | first feedback ms | raw reason |
|---|---|---:|---:|---:|---:|---:|---:|---|
| U07 | single | PASS / ok | 3 | 13.6 | 13.67 | 879 | 31 | — |
| U08 | cross | FAIL / error | 3 | 19.5 | 19.48 | 44 | 27 | — |
| U09 | missing | FAIL / stalled | 20 | 74.8 | 74.80 | 56 | 25 | `missing_path_without_path` |
| U10 | ambiguous | FAIL / error | 7 | 48.2 | 48.35 | 44 | 29 | — |
| U11 | single | PASS / ok | 1 | 13.2 | 13.27 | 1422 | 25 | — |
| U12 | cross | FAIL / error | 11 | 63.8 | 63.80 | 45 | 51 | `missing_path_without_path` |

- All six rows delivered (`delivery_failed=false`, diagnostic null); no delivery-failure path. Runtime verdicts/kinds are runner output only; no owner/semantic acceptance and no scoring/impact conclusion here.
- Raw observations for the separate adjudicator (not verdicts): U08, U10, U12 raw answers are `остановлен: ответ модели обрезан (попыток 4 / 8 / 12 соответственно)`; U09 raw answer is `остановлен: застой: 3 результата подряд без новых данных`; U07 and U11 raw answers are prose/structured answers (879 / 1422 chars). U09/U12 raw `reason` field is `missing_path_without_path`. Raw files are the source of truth; no evaluation/tuning was performed.
- Totals: calls 45; sum seconds 233.1; sum HTTP seconds 233.37. No retry/rerun occurred.

## Raw preservation

- Run directory `raw-holdout/20261217-184842/`: result.json (all six rows with task/answer/user_message/verdict/kind/calls/seconds/http_seconds/first_feedback_ms/metrics/usage/telemetry/evidence/diagnostic/delivery_failed); stream-1.jsonl … stream-6.jsonl and final stream.jsonl; journal-1.bin … journal-6.bin; telemetry.jsonl; task-1-warm.log … task-6-warm.log; user-message.json; room_ui output/error logs; e2e-console.txt and e2e-console-rc.txt.
- Raw telemetry has **3 pre-existing rows copied from repo telemetry** (`T-20261217T072227-cda68ee2`, `...072252-6d7183ec`, `...072324-5267a86a`) plus the six T-292 rows (`T-20261217T184905-a52af921`, `T-20261217T184919-bb8fc6c9`, `T-20261217T184938-78c1cc83`, `T-20261217T185053-5fb21a71`, `T-20261217T185141-9a74c03b`, `T-20261217T185155-ff78e30b`); filter by run ID. Per-question `telemetry-U07.json` … `telemetry-U12.json` contain only T-292 rows.
- `per-question/` directory: answer-U07.txt … answer-U12.txt, user-message-Uxx.txt, row-Uxx.json, telemetry-Uxx.json, stream-Uxx.jsonl, journal-Uxx.bin; exact stream/journal copies, answer/row extracted from raw result rows.
- `summary.json` (provenance/expected files/prompt hashes/runtime fields), `manifest.json` (sha256/sizes; 60 files at collect time), `collect.txt`, `run-verification.txt` (**39/39** checks: six rows/order/exact prompts; only holdout; budgets; delivery; stream run-id + done match; telemetry six T-292 ids + 3 pre-existing; frozen files/T-288 snapshot/bank/history unchanged; lock released/temp removed; per-question files present), `verify_run.py`, `collect_results.py`.
- Freeze/plan: `questions-holdout.json`, `sources-snapshot.json`, `plan.md`, `plan.json`, `prepare_t292.py`, `prepare.txt`; pre/post: `preconditions.txt`, `preconditions-file-checks.txt`, `run-start.txt`, `postconditions.txt`.

## Boundaries

- **Holdout execution only; no scoring, adjudication, tuning, rollout/M1/impact claim.** Separate adjudication is required to interpret answer quality.
- Dev U01..U06 frozen (T-288/289) and untouched; no holdout leak into dev, no dev prompts here. No prompt/bank/default/sealed/accept/loopmod/gates/active changes; no product code changes in T-292.
- BUG-024 host fix context: HEAD `caa8fdd8` includes T-290/T-291; active room_ui PID 9624 is the post-activation process; temp runner ran the same HEAD code. No active restart/deploy in T-292.
- Snapshot delta only `/mnt/docs/RECOVERY.md` relative to older T-287 observed value; current frozen value equals T-288 snapshot. Additional holdout paths STATUS/NOT-CLAIMED match T-287 bank.
