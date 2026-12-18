# T-325 — D-121 C1 P0 shared Rust-mirror ↔ Lean policy vector corpus (bounded slice)

**Status: PASS bounded implementation/evidence; real Lean differential NOT_RUN/N/A because the Lean toolchain is unavailable.** The shared corpus, generator, runner, planted-divergence check, coverage declaration and stub-oracle evidence are implemented. No new powers/write/shell/network/active; QF-hold T-317 NO-GO and T-318 blocked remain; no new audit.

## Delivered

- Shared corpus: tests/vectors/policy_evaluate_vectors.json — schema herness.policy-evaluate-vectors.v1, version T-325-1, **49 raw-input vectors**, policy_sha256 2f135171…, corpus_sha256 a51f058f…; fields tool/action/resource (raw strings), expected allow/deny, ruleset, class; generator bin/make_policy_vectors.py (deterministic; rerun equal file sha256 60879b47…).
- Runner: existing bin/policy_diff.py now has `--vectors [ROOT]` and `--vectors --self-test` while `--templates` and `--self-test` remain unchanged. It verifies corpus schema/version/hash and current policy hash, evaluates the same raw strings with the literal Python admit.rs mirror and Lean Match.policyAllowsG (imports Proofs.Match/Policy), and writes research/outputs/policy-diff-vectors.txt.
- Planted divergence: case V-SKIP-BY-TWO class **skip_by_two** (search/read file:/mnt/a/b/c, expected allow). A one-side flip returns rc=1 and prints `FOUND-ERROR class=skip_by_two case=V-SKIP-BY-TWO ...` with the exact input. Clean corpus returns rc=0 (stub oracle); no false PASS on mismatch.
- Coverage declared in the corpus: **21/23 live policy rules exercised**; not exercised: netprobe-allow and net-allow-bridge (bridge endpoint deliberately not duplicated in this corpus; existing policy_diff --templates/registry cover it). Live policy has no single-* rule, so a small inline `star_fixture` exercises the `*` branch; live cases cover `**`, `!`, implied rules, unknown tool/action, empty input, dot segments, scheme mismatch, deep paths and boundary names. Declared not covered: exhaustive/fuzz/unbounded inputs, live bridge allow endpoint, universal equality proof. Python mirror is the literal admit.rs seam, not a compiled Rust binary; full parity proof is not claimed.
- N/A reason: resolve_lean() resolves to C:\Users\Admin\.elan\toolchains\leanprover--lean4---v4.36.0-rc2\bin (no lean.exe); actual `policy_diff.py --vectors` returns **rc=2** with an honest N/A message. No toolchain installation/network used. Not green: real Lean side NOT_RUN.

## Checks / evidence

- `python bin/policy_diff.py --vectors --self-test` → **4/4**: clean 49-vector corpus rc=0; planted skip_by_two rc=1 and named; missing Lean rc=2 honest N/A; corpus hash tamper rc=1 CORPUS-ERROR.
- End-to-end `--vectors` subprocess with stub Lean (WSL) → clean rc=0, planted rc=1 named (e2e-stub-vectors.log).
- Actual `python bin/policy_diff.py --vectors` → rc=2 N/A (vectors-real.log); research/outputs/policy-diff-vectors.txt records the N/A + hashes/counts.
- Existing policy_diff regression: WSL `python3 tests/test_policy_diff_templates.py` **6/6**, WSL `python3 bin/policy_diff.py --self-test` **5/5**; bin/check_policy_parity.py --check rc=0. The local Windows stub shell script is non-executable for the historical --self-test (pre-existing environment limitation); WSL verifies 5/5. `py_compile` rc=0.
- No modifications to existing --templates/--self-test behavior/artifacts; no duplicate policy_diff/weakening parity; no manifest-count change (manifest is pinned at 151; the new self-test is inside policy_diff and evidence).
- Evidence: lab/tasks/T-325-evidence/ (REPORT.md, summary.json, generator.log, vectors-self-test.log, vectors-real.log, e2e-stub-vectors.log, test-policy-diff-templates.log, parity-check.log, evidence scripts). Report mirror: lab/reports/T-325-POLICY-VECTORS.md/.json; artifact research/outputs/policy-diff-vectors.txt.
- Bounded checks pending commit: build_lab/run_lab, pointers, seal, CI.

## Not claimed

- Real Lean execution of the clean corpus or planted divergence: **NOT_RUN/N/A** (toolchain unavailable); only stub-oracle self-test/e2e exercised the differential harness.
- No proof of Rust=Lean equality, no exhaustive coverage, no bridge endpoint allow coverage, no compiled Rust differential, no new capability/workflow/activation; QF-hold T-317 NO-GO; T-318 blocked.
