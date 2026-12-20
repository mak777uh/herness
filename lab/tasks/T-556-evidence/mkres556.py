import hashlib, json, os, subprocess
ev=r'C:\111\herness\lab\tasks\T-556-evidence'; repo=r'C:\111\herness'
commit=subprocess.check_output(['git','-C',repo,'rev-parse','--short','HEAD']).decode().strip()
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
report=f'''# T-556 — NEXUS evidence classes R0 research brief (docs-only slice)

**Verdict: PASS (docs-only S0 brief; no runtime/network/code change).** herness commit `{commit}`, `docs/nexus/NEXUS-EVIDENCE-CLASSES-R0.md`.

## Content
- Evidence classes observed/inferred/proved/predicted per AUDIT-01 epistemic layer: observed = direct world observation with TTL; inferred = belief with TTL/provenance/class, never satisfies observed floor; proved satisfies observed floor (tier proved); predicted never satisfies observed; unknown class fail-closed.
- Staleness fail-closed: Event.expired on elapsed>=ttl_s or future-dated; ActionContract.stale on now>=verification_at+calibration_ttl_s or future-dated; deterministic caller UTC `now`; typed refusal codes verification_stale/evidence_expired (+tier_unknown), evidence_missing/insufficient, unknown_evidence_class, capability_missing, precondition/postcondition_unmet; `ok` only if all contracts admitted.
- Irreversible guard: reversibility default irreversible; irreversible contract must require observed/proved; inferred/predicted insufficient; capabilities=None = no grants; fixture examples from NEXUS-LANE-R0 (delete_doc_a stale at 04:15Z; rename at 04:45Z; events ttl 600s boundary 04:09:00Z).
- Relation to T-553 protocol: metadata-only mapping (A0 screenshot-CUA vs A1 UIA-tree planted discrepancy benchmark NOT run; NEXUS-01 not executed); scaffold core/nexus_lane.py S0 synthetic fixture only.
- Honest non-claims: no real-world/OSWorld evidence, no universal causal model, no runtime/journal, QF-hold untouched.

## Evidence
- `unittest-t556.log` — docs link/term test 1/1 rc0.
- Cited local docs: docs/nexus/AUDIT-01.md, NEXUS-LANE-R0.md, NEXUS-01-BENCHMARK-DESIGN.md/json, lab/reports/T-553-nexus-benchmark-design.md.

## Limitations
- Docs-only brief synthesizing existing docs/code/tests; did not re-run T-554 suite (cited 16/16 from lane doc/results) and did not run NEXUS-01; no live network; no UI.
'''
rep=r'C:\111\herness\lab\reports\T-556-EXECUTOR.md'; open(rep,'w',encoding='utf-8').write(report)
evid=[{"kind":"test","ref":"lab/tasks/T-556-evidence/unittest-t556.log","rc":0,"sha256":sha(os.path.join(ev,'unittest-t556.log'))},{"kind":"file","ref":repo+"\\docs\\nexus\\NEXUS-EVIDENCE-CLASSES-R0.md","sha256":sha(repo+"\\docs\\nexus\\NEXUS-EVIDENCE-CLASSES-R0.md")},{"kind":"report","ref":"lab/reports/T-556-EXECUTOR.md","sha256":sha(rep)}]
res={"verdict":"PASS","reason":"Docs-only S0 brief written and link/term-tested (1/1): explains observed/inferred/proved/predicted, TTL/verification_at fail-closed staleness, irreversible guard, grounded in local AUDIT-01, NEXUS-LANE-R0 (T-554), T-553 protocol; metadata-only, no live network/UI/runtime changes.","evidence":evid,"limitations":"Synthesis of existing docs; T-554 tests not re-run (cited 16/16); NEXUS-01 not executed; docs-only.","ui_evidence":"docs-only (no UI): unittest-t556.log 1/1 rc0; docs/nexus/NEXUS-EVIDENCE-CLASSES-R0.md; report lab/reports/T-556-EXECUTOR.md.","commit":commit,"agent_impact":"no","agent_note":"не влияет: docs-only brief, контракты/код не менялись"}
json.dump(res,open(r'C:\111\herness\lab\tasks\T-556-result.json','w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('written',commit)
