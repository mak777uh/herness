# T-282 / OPT-025 — r-typo-short extra call (1→2) investigation

**Verdict: PASS (review; no code/prompt/default change).** The reported extra `calls` is one extra **model-chosen tool round** (`read /mnt/README.md 1` after `list /mnt`), not a provider retry and not a T-264/T-277 prompt/routing regression. One bounded temp one-question confirmation with lock at HEAD b26a7d56 did **not** reproduce it: `PASS 4.4s calls=1`, direct clarification with no tool calls. Treat as transient/stochastic model behavior; no prompt change justified. No active/mass asks, no sealed/accept/gates/owner-gated changes.

## Saved-run comparison (same question `r-typo-short`, task `прив`)

| evidence | old 20261217-093834 | fresh 20261217-104709 | bounded confirmation 20261217-165455 |
|---|---|---|---|
| verdict/kind | PASS/ok | PASS/ok | PASS/ok |
| seconds | 12.0 | 13.3 | 4.4 |
| reported calls | 1 | **2** | 1 |
| provider_ms / room_ms | 2104 / 7553 | 6176 / 3819 | 2680 / 184 |
| output/reasoning tokens | 74 / 65 | 338 / 277 | 164 / 117 |
| stream `llm_start` calls | `[1,2]` | `[1,2,3]` | `[1]` |
| stream tool calls | `list /mnt` | `list /mnt`, **`read /mnt/README.md 1`** | none |
| journal model replies / tool calls / usage steps | 2 / 1 / 1 | 3 / 2 / **2** | 1 / 0 / 1 (step0) |
| final answer | correct clarification | correct clarification | correct clarification |

Both rough answers ask for the full task (only `прив` visible) and are correct. In the fresh run the model first listed `/mnt`, then chose to `read /mnt/README.md 1` (tool_result ok), then answered; this added a completed round (usage step2) and more provider/reasoning time. There is no `retry`/provider-error event; the `step/error провайдер не сообщил расход…` line is present identically in both runs after the final answer and is not a retry. Journals are complete (`tail=0`, no problems, `run/end`, `commit`).

**Metric note:** `bin/telemetry.py::_usage_and_provider` counts `usage ` journal payloads (`calls += 1`), not HTTP attempts or `llm_start` count. Old journal has 1 usage step, fresh has 2; the stream has one aggregate `usage` event in both but `llm_start` 3 vs 2. Thus `calls=2` is a real extra model/tool round; interpreted as LLM generations the count difference is likewise one extra round (3 vs 2).

## Why not T-264/T-277 regression

- **T-264** added the strict-only-number prompt exception in `core-rs/src/main.rs` + `core-rs/src/loopmod.rs`; it activates only if the task contains `только числом`/`только число`. Task `прив` does not; both rough runs are after T-264, and `main.rs`/`loopmod.rs` have **no diff** between T-264 and T-277.
- **T-277** changed only `bin/build_room.py` mount option `ro` → `ro,noload` among source files (plus tests/evidence); no prompt/model/routing/tool change. T-267/T-274 changed finalization delivery/UI visibility only; T-276/T-277 changed read-only mount/check. Both runs use `deepseek-v4.1-flash`, `reasoning_effort: null`, same question bank/task.
- **Fresh run has another extra-round row:** `r-missing-file` calls 1→2 with an extra `list /mnt` after the missing read; both old/fresh rows are expected blocked/rubric-accepted. This is broader model exploration variation in the fresh rough-10, not a r-typo-short-specific prompt regression.
- **Bounded confirmation:** one-question temp E2E with single-flight lock, temp ports 8792/8797 and temp root; result `20261217-165455`: PASS 4.4s, calls=1, no tool calls, direct clarification (`llm_start=[1]`, one usage step0). Lock was free before, and post-run `lock=free`, no listeners 8792/8797, `active_worker=[]`; active root/GUI untouched. Not reproduced in one bounded sample.

## Disposition

Investigation closed with **no fix/code/prompt/default/prereg change**: evidence favors transient/model stochastic extra exploration round with correct PASS answer; no reproducible regression. If repeated broadly or answer quality/cost degrades, reopen as a separate bounded OPT with fresh telemetry before touching prompts/defaults. Evidence: `analysis.json`, `analysis.txt`, `code-audit.txt`, `r-missing-file-comparison.txt`, raw-old/raw-fresh copies, raw-confirmation/20261217-165455, `post-run-guard.txt`, `confirmation-console.txt`. No active/mass /ask, no sealed/loopmod/accept/gates/owner-gated bypass.
