# T-522 — browser owner session state machine (bounded pure slice)

**Verdict: PASS for the bounded deterministic helper.** New `core/browser_owner/session.py` models `idle`, `observing`, `navigating`, `awaiting_owner`, `interacting`, `revoked`, `exhausted`; no browser transport, real network, OS authority, runtime wiring, or change to existing adapter defaults. Existing core browser-owner suites were unchanged and green in baseline: T-467 9/9, T-485 15/15 (`lab/tasks/T-522-baseline-t467.log`, `lab/tasks/T-522-baseline-t485.log`).

## Behavior actually tested

- `Lease` + `Action` + optional `Approval` are explicit typed objects, with exact (non-inheriting) capabilities `browser.observe` / `browser.navigate` / `browser.interact`, agent/task binding, exact URL host allowlist without subdomain inheritance, no userinfo, finite HTTP(S) URL restrictions, and TTL boundary (`now >= expires_at` refuses). Revoked lease, contract mismatch, exhausted operation budget, replay `op_id`, malformed/forbidden operation (`eval`, upload, network capture, cookie/storage access, etc.) refuse before effect execution.
- Interact requires specific owner approval bound to lease/task/agent/operation/URL and is consumed after a successful op. Without an injected executor, an allowed op is only recorded `awaiting_owner`, with `executed:false`; no effect is claimed. Explicit `resume_pending` allows exact same pending action, refuses swapped op_id; never blind replay. Async/torn audit fails before executor and an executor exception marks exhausted.
- `Action` digest binds op_id/agent/task/operation/URL/canonical payload; audit JSONL records `decision` / `pending` / `completed` / `refused` with typed action, agent, op_id, digest into caller temp path under a file lock + fsync, and rejects a non-newline-terminated tail. It is a local, untrusted-process-scoped trace, not an authenticated external ledger.

## Evidence and limitations

`python -m unittest tests.test_browser_owner_session -v` → **11 tests OK rc=0**, `lab/tasks/T-522-evidence/unittest.log`. No timer/background browser/LLM.

Limits: This slice is NOT wired into default tools or identity/authority checker; lease strings and Approval are caller assertions, not authenticated owner signatures. Pending resume is in-memory only (no durable restore across process crash). Effects are synthetic callback executions in tests; no crash recovery of an already-started real browser, no real T-485 adapter integration. Existing adapter has its own distinct interfaces. Initial unit invocations exposed fixture-author bugs; corrected final log above is authoritative.
