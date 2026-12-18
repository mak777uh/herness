from pathlib import Path
import shutil, json, datetime
R=Path(r'C:\111\herness'); L=Path(r'C:\111\herness-lab')
TS=datetime.datetime.now().strftime('%d.%m.%Y ~%H:%M')
for n in ('T-325-POLICY-VECTORS.md','T-325-POLICY-VECTORS.json'):
    shutil.copy2(R/'lab/reports'/n,L/'reports'/n)
block=f"""
## T-325 shared policy differential vector corpus (D-121 C1 P0) ({TS})

**PASS bounded implementation/evidence; real Lean differential NOT_RUN/N/A (toolchain missing).** Added shared corpus tests/vectors/policy_evaluate_vectors.json (49 raw cases; version T-325-1; policy sha 2f135171…; corpus sha a51f058f…; deterministic generator bin/make_policy_vectors.py) and bin/policy_diff.py `--vectors [ROOT]` / `--vectors --self-test`; existing --templates/--self-test unchanged. Coverage: 21/23 live rules exercised (netprobe-allow/net-allow-bridge omitted: bridge endpoint not duplicated; existing templates cover), inline star_fixture covers single-*; live covers **, !, implied, unknown, invalid, dot/scheme/empty. Planted **skip_by_two** case V-SKIP-BY-TWO named on mismatch; clean corpus+stub passes; hash tamper rejected. Actual `--vectors` rc=2 N/A: Lean bin path lacks lean.exe; no toolchain install/network. Evidence: T-325-POLICY-VECTORS.md/.json; T-325-evidence; research/outputs/policy-diff-vectors.txt. Existing WSL self-test 5/5, templates 6/6; parity rc0; no new powers/active/network; QF-hold T-317 NO-GO; T-318 blocked.

"""
for fn in ['STATE.md','STATUS.md']:
    p=L/fn; s=p.read_text(encoding='utf-8')
    if '## T-325 shared policy differential vector corpus' not in s:
        first,sep,rest=s.partition('\n'); p.write_text(first+'\n'+block+'\n'+rest,encoding='utf-8')
p=L/'AUDIT-LOG.md'; s=p.read_text(encoding='utf-8')
if 'T-325 shared policy differential vector corpus' not in s:
    s=s.rstrip()+"\n| "+TS+" | T-325 D-121 C1 P0 shared Rust-mirror↔Lean policy vector corpus | 49 raw cases; policy/corpus hashes; generator; --vectors runner; planted skip_by_two; coverage 21/23 live rules + star fixture | **PASS bounded:** clean 49/49 stub rc0; planted skip_by_two rc1 named; actual Lean N/A rc2 (toolchain absent); WSL existing self-test 5/5/templates 6/6; parity rc0; no powers/active | T-325-POLICY-VECTORS.md/.json; T-325 evidence |\n"; p.write_text(s,encoding='utf-8')
p=L/'ISSUES.md'; s=p.read_text(encoding='utf-8')
if 'T-325 shared policy differential vector corpus' not in s:
    s=s.rstrip()+"\n\n## T-325 shared policy differential vector corpus ("+TS+")\n- Implemented shared 49-case raw policy corpus + deterministic generator + bin/policy_diff.py --vectors/--vectors --self-test. Clean stub corpus passes, planted skip_by_two (V-SKIP-BY-TWO) caught/named, hash tamper rejected. Lean toolchain absent -> actual --vectors rc2 NOT_RUN/N/A (honest; no network/install). Coverage 21/23 live rules; netprobe-allow/net-allow-bridge not duplicated (bridge endpoint); single-* covered by inline star_fixture; no proof/exhaustiveness claim. Existing WSL self-test 5/5/templates 6/6; parity rc0; no new powers/active; QF-hold unchanged.\n"; p.write_text(s,encoding='utf-8')
p=L/'PROBLEMS.md'; s=p.read_text(encoding='utf-8')
if '| HP-41 |' not in s:
    s=s.rstrip()+"\n| HP-41 | T-325 actual Lean differential NOT_RUN/N/A: toolchain leanprover--lean4---v4.36.0-rc2 missing; Linux/Windows stub env difference for historical --self-test (WSL 5/5; local Windows pre-existing shell stub failure) | vectors-real.log; policy-diff-self-test-wsl.log; vectors-self-test.log | **open N/A/limitation**: stub self-test 4/4; no real Lean; no network/install; no claim; QF-hold |\n"; p.write_text(s,encoding='utf-8')
p=L/'QUESTIONS.md'; s=p.read_text(encoding='utf-8')
if '| Q-17 |' not in s:
    s=s.rstrip()+"\n| Q-17 | "+TS+" МСК | T-325: is a Lean toolchain available in CI/owner environment to run real --vectors (currently N/A)? Should bridge allow endpoint be added via owner-approved raw-address manifest or remain in existing templates only? Is Python literal admit.rs mirror sufficient or compiled Rust differential required? | corpus/runner/self-test stub PASS; actual Lean NOT_RUN; QF-hold | — |\n"; p.write_text(s,encoding='utf-8')
print('T-325 records updated')
