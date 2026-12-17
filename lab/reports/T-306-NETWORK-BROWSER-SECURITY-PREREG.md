# T-306 — network/browser security prereg/fix plan (N-01…N-04, K-03, NC-017/018)

**Status: PASS as security prereg/fix plan — NOT implemented; no live network/browser/cookies, no capability enable, no active/keys.** Base facts: T-302 Audit 2 (`lab/reports/AUDIT-2-CODE-SECURITY-20261217.md/.json`); owner OD-4 (pinned/snapshot only now, live later), OD-8 (stop Chrome profile/cookie copying; browser separate owner-approved cell later only), D-116. No code changes in T-306; all open gaps remain open until separate owner-approved implementation prereg.

## 1. Facts confirmed by T-302 (current baseline)

- **N-01:** `bin/net.py:304-324` calls `net_policy.check_url(url)` (DNS resolved inside `bin/net_policy.py:115,128`) then `_OPENER.open`; `bin/net.py` has no peer-IP verification/`getpeername`; `_CheckedRedirect` (`bin/net.py:280-295`) calls `check_url(newurl)` on redirect but still cannot pin actual socket IP; K-03/SSRF-HARDEN-R1 open. DNS can change between check and connect; redirects re-check but are not peer-pinned.
- **N-02:** `bin/net.py:55-57` uses fixed `STATE=ROOT/runs/net`, `SESSION=STATE/session.json`, `JOURNAL=STATE/net.jsonl`; files opened/written globally (`:207-256`); no run/cell/epoch identity. Concurrent runs can share/overwrite session/cookies/journal.
- **N-03:** `core/browser_search.py:71-77` copies browser profile files (`Local State`, `Default/Preferences`, `Default/Secure Preferences`, `Default/Network/Cookies`, `Default/Login Data`, `Default/Web Data`) into fixed `C:\111\chrome-cdp`; launches Chrome `--remote-debugging-port=9222` (`:82`, fixed port); host CLI/collector only, not room. The copied profile directory **exists** (last write 24.11.2026); T-306 did not read its contents. Owner OD-8: remove copying; separate owner-approved browser cell later.
- **N-04:** `core/webfetch.py:74` is host `hs fetch`/ToolRouter path; no `net_policy`/IP/DNS pin/full redirect revalidation; `bin/net.py` has partial URL/redirect checks; two enforcement contours. NC-017/018: low-IL/Landlock and `/v1/net` do not prove safety/K9 or close taint; no K9/taint claim.
- OD-4: only pinned/snapshot in current research; **live host fetch/network postponed** to security prereg/owner decision. No S4/live; no cell capability enable.

## 2. Threat model (short)

**Adversary:** untrusted URL/content/redirect; hostile DNS (rebinding); malicious proxy/environment; local attacker reading shared files; concurrent agent runs; agent requesting arbitrary fetch; browser process/profile exposure. **Trusted for design:** host OS, pinned CA store, owner policy/allowlist, owner-approved key/decision, verifier; host anchor not yet implemented (T-309). **Out of scope:** compromised host/OS/CA, owner key theft, complete sandbox escape, semantic truth of fetched content, network availability/DoS, live-network anonymity. **Non-claims:** no K9/general taint proof, no low-IL/Landlock safety, no room network, no browser isolation, no live network, no current fix.

## 3. Fix plan (owner-gated; future implementation, phased, no live calls)

### P0 — common guard (single contour; N-04, K-03)
1. One host-only module (name TBD, e.g. `core/net_guard.py`) owns URL validation, scheme allowlist **http/https only**, host/port parsing, userinfo rejection, IDNA/Unicode normalization, DNS resolution/allowlist, address classification and redirect handling; `bin/net.py` and `core/webfetch.py` both call it; no second policy path; remove/disable direct raw urllib use in webfetch and direct `_OPENER` bypass in net. Host `ToolRouter`/`hs fetch` and `/v1/net` must pass same guard; `/v1/net` remains blocked/disabled until the guard is enforced (NC-017/018).
2. Reject **all non-public destinations** before any connection: loopback, private, link-local, multicast, unspecified, broadcast, carrier-grade NAT, documentation/test ranges, IPv4-mapped IPv6, IPv6 zone IDs, metadata addresses, and any policy denylist. IP literals classified directly; hostnames resolved then every answer classified; empty/mixed answers fail. Never use `urllib` default proxy/environment (`proxy_handler` disabled; explicit `no_proxy`/proxy allowlist decision).
3. **Pin resolved IP** and verify the actual peer: resolution returns pinned candidate addresses; transport connects to a pinned IP (custom `http.client`/urllib handler or a subprocess/curl-equivalent with `--resolve` is a decision), `socket.getpeername()` must equal the pinned IP; TLS SNI/cert verification still uses original hostname, CA store intact; Host header original host; re-check peer after connect before sending request body. No TOCTOU between check and connect. If transport cannot expose/verify peer, refuse — no "checked earlier" fallback.
4. **Redirect loop** manually: max redirects (decision, default ≤5), each hop revalidated with fresh DNS/pin and scheme/port/private check; never forward credentials/Cookies/Authorization cross-origin; reject redirect to non-http(s), userinfo, loopback/private; downgrade policy explicit; final URL/status/peer IP recorded in audit (no live test now). Re-check after redirect connect; no urllib automatic redirect outside guard.
5. Unify **webfetch** and **net** decisions: same guard, same allowlist/private rules, same max bytes/time/charset/size, same proxy policy, same taint label; default **fetch disabled for room**; host-only explicit owner call; S4 pinned/snapshot only; live host fetch deferred (OD-4).
6. Negative controls: see §4. Unit tests must use injected resolver/socket fakes and no external network; no live DNS/TLS calls.

### P1 — per-Run session (N-02)
1. Require explicit immutable `run_id`/`cell_id`/`epoch` passed from host supervisor/bridge; **no global fallback**; missing/ambiguous context fails closed (`E_NET_SESSION_CONTEXT`).
2. Paths derived from validated IDs under host state, e.g. `runs/<run_id>/net/session.json` and `.../net/net.jsonl`; no shared `runs/net/`; reject `..`, separators, symlinks; open with no-follow/owner ACL; atomic/fsync writes; session file names/leases never inherited by another Run.
3. Session schema includes `schema`, `run_id`, `cell_id`, `epoch`, cookie jar/headers (per policy), created/updated, sequence; cookie jar never reused across Run IDs; on corrupt/partial session fail closed (no silent reset to global); expire/revocation per owner.
4. Journal per Run plus host anchor/audit integration (T-309 design, not implemented); concurrent test: two Runs with different cookies/counters cannot see each other; cleanup/retention decision; no capability enable.
5. Negative controls: missing run id, path traversal/symlink, concurrent overwrite, stale session replay, partial write, cross-run cookie replay → typed refusal.

### P2 — stop Chrome profile/cookie copy (N-03; OD-8)
1. **Remove the profile-copy block** (`core/browser_search.py:71-77`) and all reads of user Chrome profile files; do not copy `Local State`, Preferences, Secure Preferences, Cookies, Login Data, Web Data anywhere; do not launch default-profile Chrome with remote debugging. No browser/cookie live test; source-level and mocked-subprocess tests only.
2. Host `hs browser`/collector must fail closed with a clear owner message until a separately approved **disposable browser cell** exists; if a future host browser is approved, use a fresh ephemeral profile with no user cookies/passwords, no fixed port, no copied credentials, owner-only temp dir, explicit cleanup.
3. Existing `C:\111\chrome-cdp` may contain stale copied profile/credentials (exists, last write 24.11.2026). **T-306 did not inspect contents.** Owner action: delete/quarantine the directory, rotate/invalidate relevant Chrome sessions/cookies, confirm no other copies; do not print/read secrets; no cleanup performed without owner.
4. Browser remains **host-only privileged**; no room capability; separate owner-approved browser cell later (not in T-306); no CDP fixed 9222 on user profile.
5. Negative controls: source/callgraph proves no profile-copy calls; mocked Chrome launch has no copied files; empty clean profile only; lack of profile -> clear refusal (not fallback to user profile); no browser process/cookie test run.

### P3 — verification/review/rollout
- Prereg required before code: owner-approved scope, allowed networks/allowlist, proxy/CA decisions, browser cleanup/rotation, per-Run context identity, runbook; no live network in T-306.
- Tests: pure policy/socket fake tests RED before GREEN; redirect/rebinding controls; concurrency session tests; browser source/callgraph/mocked tests; webfetch/net parity matrix; `NC-017/018` explicit not-claimed assertions; full gates/pointers/seal; no active/quarantine/sealed changes without prerequisite.
- Rollout: N-04 common guard + N-01 pin/redirect first, N-02 session, N-03 copy removal; owner decides live enable later; no room network/S4 live; no K9 claim.
- Cost: implement/verify estimate M–L per phase; live network calls zero in this task; all tests offline/mocked.

## 4. Negative controls (future test matrix; no live calls here)

| id | attack/negative control | required result |
|---|---|---|
| NC-S1 | hostname resolves public during check then private/loopback at connect (rebinding) | pinned peer mismatch/refusal; no request sent; typed `E_DNS_PIN_MISMATCH`/`E_ADDRESS_BLOCKED` |
| NC-S2 | redirect 302 from public to `127.0.0.1`/`169.254.169.254`/private/`file://` | blocked before follow; `E_REDIRECT_BLOCKED`; no peer touched |
| NC-S3 | IP literal/private/IPv6-mapped/decimal/userinfo/port tricks | denied by classification/parser; no DNS/connect |
| NC-S4 | proxy env/http_proxy or direct raw socket path | proxy disabled/bypass refused; only guard transport used |
| NC-S5 | peer getpeername differs from pinned IP or absent | fail closed before body/response accepted |
| NC-S6 | two Runs with different session IDs; concurrent writes/cookies | no shared session/journal; cross-Run cookie write/read refused; no global fallback |
| NC-S7 | missing run_id / `../` / symlink session path | fail closed; no file outside run root |
| NC-S8 | browser profile copy call or user-profile read | source/callgraph test rejects; mocked browser test sees only empty ephemeral profile; no copied Cookies/Login Data/Web Data |
| NC-S9 | webfetch vs net same URL/redirect | identical guard decisions; no path bypass; `hs fetch` optional disabled/no live |
| NC-S10 | low-IL/Landlock/`/v1/net` claim attempts | NC-017/018 assertions document not-K9/no-taint proof; no claim emitted |
| NC-S11 | corrupt/partial session or missing context | typed refusal; no silent reset; no new session created under wrong Run |
| NC-S12 | direct browser launch uses user/default profile or fixed CDP 9222 | blocked; no credentials/copied profile; separate owner cell only |

## 5. Owner decisions / open questions

1. Allowed public egress policy/allowlist and whether any host fetch is allowed in Q0/S4 (OD-4 says pinned/snapshot only; live later).
2. Proxy/CA/TLS environment and no-proxy policy; IPv6 policy; DNS resolver trust.
3. Owner cleanup/quarantine of `C:\111\chrome-cdp` and rotation of exposed Chrome cookies/sessions; confirm no other copies.
4. Separate owner-approved browser cell scope/timing; until then host `hs browser` fails closed.
5. Retention/ACL for per-Run session/journal; revocation/cookie policy.
6. Whether to proceed to an implementation prereg (fix plan is not code).
7. `/v1/net` status: keep disabled until unified guard + owner decision; NC-017/018 remain limits, no K9 claim.

## 6. Not claimed / status

**Not implemented in T-306:** N-01 peer-IP pin/redirect, N-02 per-Run session, N-03 profile copy removal/cleanup, N-04 unified guard, K-03, any browser/network capability, `/v1/net` change, live call, keys, active. **No live network/browser/cookie tests were run; no capability enable.** Open gaps N-01…N-04/K-03 remain open; T-306 PASS is a prereg/fix-plan deliverable only. P0 priority: N-01/N-04 first, then N-02, N-03; owner cleanup of stale copied profile is immediate governance action (not performed here). **No network enable; no K9/taint proof claim.**
