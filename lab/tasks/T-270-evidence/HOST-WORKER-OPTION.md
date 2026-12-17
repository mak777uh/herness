# Host worker / Python launcher candidate — separate from provider/effort E-0210

Status: **separate option only; not part of E-0210 and not implemented in T-270.** This note keeps the host candidate from contaminating the provider/effort A/B. Any implementation/experiment needs its own sealed prereg, approval, tests and evidence, and must not change active/sealed/loopmod/accept/gates or prompt/budget/retry.

## Observed (T-269/E-0209)

- Same-host child-process probes: `pwsh -NoProfile -Command "exit 0"` 614–747 ms; `python -c "pass"` 98–117 ms (three probe rounds; listeners active 8790/8791 only, temp 8792/8797 false, lock free).
- T-269 enqueue (room_ui enqueue → accept-run started): mock 934 ms median (range 925–1084), real 1089 ms median (range 1073–1106); mock host_total 2764.5 ms vs real 3251 ms (+486.5 ms); all mock rows ≤4 s (3.3–3.7 s), all real rows >4 s (5.6–7.8 s).
- Provider delta +2248 ms median dominates total +2701.5 ms; host candidate can add margin but cannot alone explain/close live M1. Do not mix host timing into E-0210 provider/effort rows or claim a host fix as provider fix.

## Candidate (future, separate prereg)

Test replacing per-ask child PowerShell startup with a persistent worker or Python launcher in an isolated temp room/worker, keeping the same room/bridge/accept/stream/telemetry semantics. The candidate must reduce a named measured host phase (enqueue→child spawn→accept-run start or equivalent), not just move a wall/total/seconds boundary. It must preserve:
- accept/verdict/claim/strict semantics and raw answers; no prompt/budget/retry/threshold change;
- bridge token/key isolation (never pass provider key into room; no new network);
- temp 8792/8797+lock only; no active GUI/room/bridge changes;
- process lifecycle/cleanup, output/telemetry parity, recovery and failure behavior.

## Proposed future A/B (own prereg)

- Same fixed two direct prompts ×2 cycles per arm; A = current per-ask pwsh path; B = proposed persistent worker/Python launcher; temp 8792/8797+lock; random/ABBA if affordable.
- Primary metric: named host phase (enqueue→spawn→accept-run start) and total/server/HTTP; secondary: first_feedback, calls=1, PASS/format; all rows preserved; no retries.
- Decision: accept only if actual measured phase drops (e.g. ≥300 ms median) without PASS/calls/format regression and with no active/sealed changes; otherwise keep current path. A host win alone does not close M1 while provider adds >2 s; report separately.
- Limitations: pwsh startup can reflect ambient host load; Python launcher itself has startup and would need to preserve PowerShell semantics; persistent worker introduces lifecycle/security/recovery risk; this note is not a sealed prereg and runs no calls.

Evidence: T-269 analysis.json (host probes, enqueue, phases), M1-CONTROLLED-PLAN.md, raw/probes in lab/tasks/T-269-evidence/.
