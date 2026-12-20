# INBOX-R2 conservation gate (T-370) — `inbox_check`, `gate_probe --profile inbox`, metrics

Date: 2026-12-19. Owner of this slice: executor-research. Status: **read-only audit tooling, no runtime activation, no new powers**.

## What exists

| Piece | Where | Role |
|---|---|---|
| Conservation check | `core/inbox_r2.py` (`check_conservation`) | pure function over a parsed `herness.gtd.r1` dict → typed problems + derived states + metrics |
| CLI | `bin/inbox_check.py --check gtd.json [--json] [--now ISO] [--metrics path] [--ttl-s N] [--require-envelopes]` | read-only check; exit 0 balanced, 1 problems, 2 IO/usage |
| Metrics (read-only) | `core/inbox_r2_metrics.py` (`collect_metrics`, `nearest_rank_p95`, `replay_agreement`) | orphan, undecided_age_max, fallback_share, needs_context_share; latency p95 and replay only from caller-supplied samples; thresholds NOT set here |
| Shadow control view | `core/inbox_dispatch.py` (`inbox_view`, `can_dispatch`, `is_stop_command`, `is_prompt_injection`, `is_meta_note`) | pure view over T-365 `SchedulerState`: a stop control makes shadow Dispatch → Listen (`stopped_for_owner_decision`); never executes anything, no dispatcher/lease/UI touched |
| Planted-defect probe | `bin/gate_probe.py --profile inbox [--json] [--only ...]` | 8 planted defects + metrics baseline; report `research/outputs/gate-probes-inbox.txt`; default `PROBES` registry unchanged (37) |
| Tests | `tests/test_inbox_r2.py` (36 tests) | gate cases, metrics, shadow control, probe green and blind-gate negative control |

## Conservation law checked (INBOX-R2 §3.6)

Every raw envelope is covered by ≥1 atom/fallback note (`parent_id`); every atom belongs to a raw envelope or parent atom; every decision references an existing atom; decision outcome is in the closed enum, author `agent`, `why`/`at`/refs non-empty; derived state = last appended decision; open items (`new`, `needs_context`) older than the threshold are `stale_pending`; unparseable/missing age anchor is `eternal_pending`; duplicate envelope id or repeated `source_message_id` is flagged; raw text of an atom must equal its envelope.

### Storage layouts (honest legacy handling)

- `envelopes` — `raw_messages` present (T-363 `append_raw_capture`/R1 shell): full envelope conservation.
- `legacy_t357_items_only` — T-357 layout: zero envelopes, raw duplicated on each item, `parent_id` is a provenance pointer only. Coverage = item raw text (missing → `lost_raw`). T-357 fixture passes (`orphan=0`).
- `t340_no_raw_on_disk` — T-340 legacy items have neither `raw` field nor envelope on disk; Rust `normalize_legacy` copies `text` into `raw` on load only. The gate reports `lost_raw` per item with that explanation. **Live read-only baseline of `%LOCALAPPDATA%\herness-ui\data\gtd.json` shows exactly this (2 items, 2 decisions, 0 raw_messages → 2 `lost_raw`)**, file sha256 unchanged after check. Fixing stored raw for old items is a data migration (out of scope; UI/store owner).
- `--require-envelopes` forces envelope conservation for legacy layouts.

## Planted-defect set (`--profile inbox`), recall 8/8 = 1.000

lost_raw (removed atom and emptied-raw atom), orphan_decision, eternal_pending (stale needs_context > T, fresh ok, unparseable age), prompt_injection (flagged as data only; selector unchanged; still covered), duplicate_message (repeated source_message_id; covered-envelope duplicate), meta_rule_note (detected; no rule applied; object unmutated), ambiguous_needs_context (last decision → needs_context, other atom unaffected), control_stop_dispatcher (shadow Dispatch → Listen, note text is not control), metrics_baseline (orphan=0, p95 nearest-rank from samples, null without samples).

## Metrics honesty

- `orphan` must be 0 on conserved data; `undecided_age_max` relative to `--now` (or unbounded flag); `fallback_share` = fallback atoms / atoms; `needs_context_share` = items whose last decision is `needs_context` / atoms.
- `reply_latency_p95` / `revoke_latency_p95` are **null** without runtime telemetry (T-365 selector is shadow-only, T-372 control fast-path is a separate open task). Thresholds `≤ квант` are **not invented here** — decided after baseline/prereg (`lab/tasks/T-370-evidence/prereg.md`).
- `replay_agreement` is an observation, not proof.

## Limitations (not claimed)

- Structural, not semantic: the gate catches lost raw/orphan decisions/stale state, not misrouting of triage.
- Control stop is a **shadow prediction** over a given `SchedulerState`; it does not revoke leases or stop `bin/task_dispatch.py`, UI or workers (T-372/T-365 runtime wiring).
- Prompt-injection/meta-note detectors are regex heuristics for planted probes; they are not an enforcement layer and not a semantic classifier.
- No LLM, network, agents, auto-execution, new powers; live gtd/board/sealed/root/GUI untouched.

## Evidence

`lab/tasks/T-370-evidence/`: `unittest-inbox-r2.log` (36 OK), `gate-probe-inbox.txt|json` (8/8, control PASS), `negative-control.txt` (blind gate → recall 0/3, FAIL rc=1), `inbox-check-t357-fixture.json` (ok), `inbox-check-live-readonly.json` (FAIL legacy raw absent; sha unchanged), `summary.json`, `prereg.md`, `run-evidence.log`, `test-gates-readonly.log` (9/9), `test-gates-w11.log` (15/16; 1 unrelated pre-existing `claims disposable` failure `C-0001: Python`).
