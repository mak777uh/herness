# T-562 / AV-4 — independent Agent-View verification

**Verdict: PARTIAL; no acceptance sign-off for AV-0/AV-1.** This is design/reference tests plus early independent AV-0 probes. The author AV-0 helper became available during this slice at commit `9dc9705b`, source SHA-256 `a3e8cfaaf8df776bc3168aa06530e720b37aa6b163e0cd509fdd61ccd394610c`. Its own suite is **35/35 OK** (`lab/tasks/T-562-evidence/av0-baseline.log`). The independent AV-4 suite is **not green** in its checked state (15 cases run, 7 failures + 6 errors at the last log; these are fixture/test-harness failures, not author-code failures). An [actual helper probe](<../tasks/T-562-evidence/av0-probes.log>) records genuine AV-0 discrepancies below. No author code was fixed in this task. [Protocol and acceptance checklist](<../../docs/nexus/AGENT-VIEW-VERIFICATION-R0.md>), [sample snapshot](<../../docs/nexus/agent-view-sample.json>).

## What was delivered

- An independently written in-test `ReferenceView` and typed-failure fixture; no Win32/COM/collector/CLI imports and no network/click/provider traffic. It uses synthetic trees, a temporary 1280×720 procedural RGB screenshot, standard-library PNG chunks/DEFLATE and a construction-only timing loop. This is reference-contract work, not a supported public oracle or product implementation.
- The JSON sample is explicitly synthetic: one primary editor scene with 20 observed nodes, a second active archive-picker window as auxiliary metadata (not added to primary `roots` or the strict core schema), three observed change records (moved, focus, enabled_changed), and a pending-Post unknown. It is not a product capture or an AV-0 output. [Snapshot](<../../docs/nexus/agent-view-sample.json>).
- A §9 matrix distinguishes present product, AV-0 pure helper, unavailable live AV-1/CLI and unknown claims. Measures: JSON UTF-8 snapshot/delta bytes versus PNG file bytes, an explicit mock per-construction hook timing; no actual tokenizer, provider vision-token measure, OCR accuracy or UIA latency claim.

## Independent findings against real AV-0

The following are observed in `core/agent_view.py` at the pinned hash above; all probes are local, synthetic, read-only on product source. [Probe log](<../tasks/T-562-evidence/av0-probes.log>) prints the actual returns. Keep source/authorship distinctions.

| Control | Actual observed behavior / evidence |
|---|---|
| **0×0 / degenerate window** | `make_snapshot(..., window.rect=[0,0,0,0])` returned a snapshot with positive synthetic scene nodes instead of typed `WINDOW_NOT_FOUND` or a reasoned empty. `_bounds` clamps negative node dimensions to zero; fractional `[0.25,0.25]` also rounds to `[0,0,0,0]` without refusal. This may be intended permissive raw normalization, but does not meet the proposed negative-control outcome: it is not empty/typed. |
| **Bounded/private coverage** | Passing raw root with a visible child, an `offscreen=True` value-bearing child, and a sibling `is_password=True` value-bearing field returned the root and the masked password node, but the offscreen child was absent in the observed normal case. However, a controller-marked password node **is still listed** as `name="[password]"`, `value_present=False`, no actions; synthetic secret strings did not appear in canonical JSON. Treat this as masked metadata rather than proof of no node; review specification whether including a password node is intended. The hidden-offscreen child omission is expected for value filtering, but a parent with offscreen=True and nested child unexpectedly returned the nested child as a root in the observed synthetic probe. I initially predicted a KeyError; actual implementation returns it because it synthesizes ids for the omitted parent; this is a leak of hidden descendant semantics, not a proven exception. |
| **Stale / expiry semantics** | `is_stale()` returned False at 1000 and 1499, True at 1500; `diff(same, same, now_monotonic_ms=1500)` reported `stale=True` and no deltas. **`make_snapshot(..., stale=True)` preserved observed nodes with `confidence=1.0`**, so labels may be misread as current evidence unless every consumer downgrades explicitly. A failing provider's `diff(..., cur=None)` explicitly returns stale/no `gone`; its semantics are tested prospective. |
| **Raw deletion** | Removing a previously observed visible node without supplying deltas led `diff` to a `gone` outcome. The probe removed two nodes (relative path test fixture rebuilt at this node); the earlier two returned `gone` records on real AV-0. Stability of ids across sibling removal was not measured comprehensively. |
| **Unexpected artifacts** | No dependency on owner desktop, no tool writes to application data, no calls to network from the pure core. Safe API used only synthetic data and temp output; 35 author tests passed before independent probe (not a prerequisite certification). |

The independent suite's own failing helper/formula assertions must be fixed before treating it as a published test harness. Findings above are not waived or replaced by the oracle failures. A successful author suite does not override a failing independent negative control.

## Acceptance disposition

- AV-0 pure helper: **PARTIAL/UNKNOWN**; source and suite available, some contracts disagree. AV-0 not reworked by verifier.
- AV-1 collector/CLI/real UIA p95 or screenshots: **UNKNOWN/not exercised**.
- AV-4 independent method/sample: delivered with explicit NOT-CLAIMED; no full PASS of AV-0.

**Scope and limits.** S0 reference only; leave QF-hold and owner gates unchanged. No live desktop, network, provider, active-root/profile capture, PII or real credentials. This is not an empirical H-AV1 result and does not judge entire AV-R0 implementation or a competitor's entire design. Do not assert tokens or a 1280×720 window screenshot were measured: PNG is a deterministic procedural fixture. For next owner audit, inspect every failed negative in a fresh tree pinned to the source hash above; do not quietly widen permitted zero windows or stale evidence.
