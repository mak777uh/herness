# T-400 / R1 — G-1..G-7 research hypotheses: prereg + measurement plan (no activation)

Date: 2026-12-19. Owner: executor-research. Status: **plan + baseline only** (hypotheses, not facts). Machine-readable prereg:
`research/prereg/T-400-G1-G7-HYPOTHESES-PREREG-20261219.json` (new file, separate from sealed `lab/prereg/`).
Validator: `bin/research_brief.py --list` / `python research/prereg/validate_t400.py`.

## Source

`docs/AGENT-ENV-SYSTEM-AUDIT-TRIAGE-20261219.md` §3: all seven Gi accepted as hypotheses/proposed experiments, not facts.
This plan does not add powers, does not activate scheduler/selector/lease, uses no LLM experiments, no network, no big migration.

## Hypothesis register (each = what would falsify it / cheapest first experiment / kill criterion)

| G | Hypothesis (direction) | Unit | Primary metric(s) | Cheapest first experiment (offline) | Falsifier / kill criterion |
|---|---|---|---|---|---|
| **G-1** proof-state vs transcript | Compact proof-state packet (state+unread+legal_moves) yields fewer lost obligations than a transcript-only packet for fresh executors | fresh executor × task packet | task success/accepted, lost obligations, stale actions, tokens, latency, unsafe attempts | Same 6 planted obligations, two packets (A parser view vs B transcript), N=3 fresh runs each, blind judge on fixed rubric; currently no runtime → needs owner-approved T-373/T-359 slice | A ≥ B on lost obligations or unsafe attempts ≥ B, or cost >2× with no outcome gain → kill compact packet claim |
| **G-2** organizational continuity | Fresh executors with the same packet/state agree more than across memory removal / model change; continuity lives in the organization | task × executor instance | divergence, obligation loss, time-to-recover | 2 different models or fresh sessions on identical T-400 packet (state+legal_moves only), compare accepted verdicts and obligations cited; interrupt+recover same packet | If fresh sessions without env state match as well as with state → continuity claim not attributable to the org |
| **G-3** bounded slices | Bounded slice budget (1..5, T-365 parameters) produces more accepted output and fewer corrections/stale actions than long autonomy | task × slice budget | accepted output, corrections, stale actions, interruption recovery | Offline simulation over the pure T-365 state machine (already available, no runtime): budget 1 vs 5 vs unbounded-as-no-guarantee, count stale actions attempted after interruption | If budget has no effect on stale/interrupt metrics or overhead dominates → not worth default |
| **G-4** Inbox as attention debt | Age of undecided/needs_context items measures debt; read≠closed; low `undecided_age_max`, fallback_share, needs_context_share are necessary for a healthy inbox | gtd snapshot × item | **orphan=0, undecided_age_max, fallback_share, needs_context_share** | Baseline via T-370 `bin/inbox_check.py` on T-357 fixture and read-only live gtd snapshot (done today) | If metrics don't distinguish a balanced fixture from a planted stale/orphan fixture → indicator invalid (T-370 probed: distinguishes) |
| **G-5** two projections one model | Human task view and ContextPack are two projections of one state; edits invalidate machine snapshot | task × projection | search time/navigation, correctness, tokens, mistaken links | Golden task set: mutate one field in human side, assert machine projection freshness/version mismatch visible; measure navigation steps/tokens | If human change silently leaves machine snapshot valid or links point to missing targets without signal → claim fails until fixed |
| **G-6** unknown as object | Unknown/conflict survives as an explicit object (needs_context/conflict) with lower false certainty than forced classification | ambiguous phrase × annotator | false_certainty rate, correction count, unknown retention | 12 ambiguous phrases (Russian/English), run classification without unknown option vs with needs_context; count wrong certain verdicts and corrections | If explicit unknown reduces correction only by everything becoming unknown (over-flagging > threshold) → instrument invalid, adjust prereg |
| **G-7** coordination latency bottleneck | Coordination time (capture→clarify→context→execute→verify→owner→recover) dominates wall-clock on real tasks | 20–30 real tasks | stage time shares (coord vs execution), p95 per stage | Instrument 20–30 next tasks in a separate owner-approved slice with timestamps; no instrumentation exists now | If execution time ≥ coordination time on ≥80% tasks → not the bottleneck |

Full-suite items from the audit (I-2 handoff entropy, I-3 witness disagreement matrix, I-4 gate ecology, I-8 owner judgment cost, first vital sign): treated as **deferred** — they need runtime instrumentation or multi-agent witnesses not present; recorded as falsifiers/inputs for G-2 (divergence), G-6 (witness conflict), G-4 (owner corrections), not estimated here.

## Chosen metrics for the next slice (3–4, baseline before change)

1. **orphan** (= lost_raw + orphan_decision + orphan_parent) — must be **0**; baseline: T-357 fixture 0; live legacy T-340 gtd 2 (missing stored raw; normalized on load only).
2. **undecided_age_max** (seconds; age of open `new`/`needs_context` relative to `--now`) — baseline: T-357 fixture 17400 s at 2026-12-19T04:00Z; live legacy 0 (no open items).
3. **fallback_share** (= fallback atoms / atoms) — baseline 0.0 (fixture: 0 fallback atoms / 5). High = weak splitter.
4. **needs_context_share** (= items whose last decision is needs_context / atoms) — baseline 0.0; with the 1–2 probe fixtures 0.5 on 2 atoms.

Latency p95 (`reply_latency_p95`, `revoke_latency_p95`) is **null** without runtime telemetry — not chosen as slice metric now; threshold decided after runtime baseline/prereg. replay_agreement is an observation, not proof.

## Baseline commands (reproducible, read-only)

```
python bin/inbox_check.py --check lab/tasks/T-357-evidence/fixture-gtd-r1-t357.json --json --now 2026-12-19T04:00:00Z
python bin/inbox_check.py --check %LOCALAPPDATA%\herness-ui\data\gtd.json --json --now 2026-12-19T09:20:00Z   # read-only; sha unchanged
python bin/gate_probe.py --profile inbox        # metrics baseline row + 8/8 planted recall
```

## What this task does NOT claim

- No fresh-executor experiment was run: no evidence for/against G-1, G-2, G-3, G-5, G-6, G-7 yet.
- External literature (Amershi 2019, Parasuraman 2000 cited in audit §12) is metadata-only, **unverified** here — not relied on as evidence.
- No numeric effect sizes or thresholds are invented; all thresholds await baseline/prereg.
- No activation, no new powers, no edit to sealed `lab/prereg/`, no runtime code changes.

## Evidence

`lab/tasks/T-400-evidence/`: `baseline.json` (metrics + sha256 of sources), `validate.log` (rc=0), `plan-schema.json`.
