# T-401 / P0 truth in architecture — Landlock mismatch, two substrates, verified-on

**Status: PASS docs/claims/tests slice; ui_impact=no; no active root/prod changes; no new powers.** F-01 and F-05 of the full audit are addressed with truthful architecture wording, a first-class `verified-on` boundary-claim registry + gate, kernel_audit negative control, and updated t349 assertions.

## F-01 — Landlock claim now matches NC-030 and the source

- docs/ARCHITECTURE.md replaced the old «namespaces, cgroups, Landlock и seccomp» claim with: **Landlock ABI 7 is only probed (`landlock_create_ruleset(NULL, 0, VERSION_FLAG)`), not applied**; no `landlock_add_rule`/`landlock_restrict_self` (NC-030). Actual file boundary: `openat2` + `RESOLVE_BENEATH`/`RESOLVE_NO_SYMLINKS`/`RESOLVE_NO_MAGICLINKS`/`RESOLVE_NO_XDEV`; socket layer: **seccomp-BPF + `PR_SET_NO_NEW_PRIVS`**.
- bin/kernel_audit.py now also audits the architecture statement: `landlock_claim_problems` flags a non-negated Landlock enforcement claim (e.g. «Landlock ограничивает …») when core source has no `landlock_restrict_self`; honest negated wording is allowed; a real application token suppresses the false red. `main()` returns red if the claim is detected.
- Negative control evidence: landlock-negative-control.log — planted «Landlock ограничивает файлы процесса.» without restrict_self → 1 problem; with restrict_self → 0; honest wording/current ARCHITECTURE → 0; kernel-audit-after.log has explicit honest section.
- docs/DEVELOPMENT.md also no longer calls the Windows SSRF filter a network-isolation boundary.

## F-05 / S-5 — two substrates + `verified-on` for boundary claims

- docs/ARCHITECTURE.md gained «Два субстрата и verified-on для граничных утверждений» with explicit rows: **Windows-uid** (current owner host; not a network boundary, F-0084 guestfwd/restrict=on fails, NC-017/018 low-IL/token caveats), **WSL-root** (Rust tests/static boundary in WSL; not the Windows user boundary), **CI-Linux** (static/build only, not live QEMU or Windows).
- **lab/boundary-claims.json** (`herness.boundary-claims.r1`) lists 4 boundary claims, each with an explicit required **`verified-on`** array using only `WSL-root`, `Windows-uid`, `CI-Linux` and existing evidence paths: BC-001 Landlock probe-only (WSL-root), BC-002 actual openat2/seccomp/NO_NEW_PRIVS boundary (WSL-root), BC-003 Windows-uid not a network boundary + S4 gates closed (Windows-uid), BC-004 kernel config walls vs application distinction (Windows-uid; static config audit).
- **bin/claim_boundaries.py --check** validates schema, non-empty claims, `verified-on` present/non-empty/allowed, unique IDs, non-empty evidence that exists. Empty/missing/unknown → red. It is invoked from the existing `gate_claims` gate in bin/hs.py (no new gate count, baseline/ratchet untouched), so a boundary claim without verified-on fails the claims gate; no silent N/A/PASS.
- S4 network gates remain closed: docs/ARCHITECTURE.md and DEVELOPMENT explicitly say the Windows-uid room is not a network boundary and this task opens no network transport/egress; no new powers.

## Tests / evidence

- `tests/test_kernel_profile.py` → **8 checks, 0 failures** (test-kernel-profile-after.log): added T-401 Landlock negative control and verified-on gate positive/negative; original 6 checks still pass; manifest count 151 unchanged.
- `python bin/claim_boundaries.py --check` → `[ok] boundary claims: 4; verified-on обязателен и валиден` (boundary-claims-check.log); missing verified-on in temp copy → rc1 (test_kernel_profile check 8).
- **WSL** `cargo test --release --test t349_landlock_boundary` → **5 passed; 0 failed** (t349-rust-test.log): original 3 t349 assertions + 2 T-401 tests (honest architecture/actual layers; every boundary claim has allowed verified-on and existing evidence). Existing NC-030 row intact.
- `gate_claims` direct → 0 problems (gate-claims-check.log); `pointers.py --check` → 0 problems. Full `bin/hs.py gates --profile auto` in the dirty local tree → only the known ignored local runs/accept journal index limitation; all other gates pass including claims; no claim of local full green (runtime logs not deleted).
- Evidence directory lab/tasks/T-401-evidence/: kernel-audit-after.log, landlock-negative-control.log, boundary-claims-check.log, gate-claims-check.log, t349-rust-test.log, test-kernel-profile-after.log, gates-auto.log.

## Limitations / not claimed

- No Landlock ruleset was added or activated; no new sandbox/powers/network. ABI availability is not enforcement.
- `verified-on` values reflect the recorded substrate evidence (T-349 report/static source assertions and the F-0084/NC-017/018 record); this task does not run a live QEMU Windows-user boundary test or add CI-Linux-only claims. CI-Linux is an allowed enum value, not a claim that every entry was independently rerun in CI.
- No full-suite rust gate run/runs index repaired here; no active prod/root touched; no T-379/T-380/T-411 changes. The `verified-on` validator is a claims-gate addition, not a new gate number; ratchet/gates not weakened.
