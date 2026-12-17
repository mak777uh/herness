# T-306 — network/browser security prereg/fix plan (PASS, plan only)

**PASS as prereg/fix plan; NOT implemented; no live network/browser/cookies, no capability enable/active/keys.** Base HEAD `61fb723f`; T-302 facts authoritative; OD-4 pinned/snapshot only (live later), OD-8 stop Chrome profile/cookie copying.

**Deliverables:** `lab/reports/T-306-NETWORK-BROWSER-SECURITY-PREREG.md` + `.json`; evidence here; lab STATE/STATUS/ISSUES/PROBLEMS/QUESTIONS/AUDIT-LOG updated; queue task-108 completed.

## Plan summary
- **N-01/K-03:** one host-only common guard; DNS pin resolved IP; `getpeername == pinned`; TLS SNI/cert original host; manual redirect loop revalidates fresh DNS/pin/scheme/port; no proxy env; private/loopback/link-local/metadata/CGNAT/IPv4-mapped/IPv6-zone/unspecified blocked; refuse if peer cannot be verified; no "checked earlier" fallback.
- **N-02:** explicit run_id/cell_id/epoch, per-Run `runs/<run_id>/net/session.json` + `net.jsonl`; no global fallback; fail closed on missing/ambiguous/corrupt; path/symlink guards; atomic writes; per-run cookies/journal; concurrency/stale replay controls.
- **N-03 (OD-8):** remove `core/browser_search.py:71-77` profile copy/all user profile reads; no default-profile `--remote-debugging-port=9222`; host hs browser fails closed until separate owner-approved browser cell; future fresh ephemeral profile only. Existing `C:\111\chrome-cdp` copied-profile dir exists (24.11.2026); T-306 did **not** read contents; owner cleanup/quarantine + rotate cookies/sessions (HP-36, Q-13).
- **N-04/K-03:** unify webfetch/net on common guard; same allowlist/private checks/limits/taint; host-only; room fetch disabled; `/v1/net` blocked until guard/owner; NC-017/018 explicit not-K9/no-taint proof; S4 pinned/snapshot only, live deferred (OD-4).
- **NC-S1..S12:** DNS rebinding, redirect to private/loopback/metadata/file, IP/userinfo tricks, proxy/raw-socket bypass, peer mismatch/absent, cross-Run concurrency/cookie replay, missing run_id/path traversal/symlink, profile-copy call/user-profile read, webfetch/net parity, K9/taint overclaim, corrupt session, default-profile/fixed 9222. All future offline/mocked; RED before GREEN.
- **Owner decisions:** egress allowlist/live timing, proxy/CA/TLS/IPv6/DNS, cleanup/rotation of existing copied profile, separate browser cell, per-run retention/ACL, implementation prereg, `/v1/net` disabled until guard.

## Not claimed
No code fix; N-01..N-04/K-03 remain open; no live network/browser/cookie tests; no active/keys/capability enable; no S4 live/room network/shell/write; no K9/taint/low-IL/Landlock safety proof; no browser cell.

**Checks:** `run_lab` rc0; check_plan 0 errors/21 warnings; pointers/seal checked. **Next:** owner-approved implementation prereg; P0 N-01/N-04, P1 N-02, P2 N-03; owner cleanup existing copied profile.
