import hashlib, json, os, subprocess
ev=r'C:\111\herness\lab\tasks\T-570-evidence'; repo=r'C:\111\herness'
commit=subprocess.check_output(['git','-C',repo,'rev-parse','--short','HEAD']).decode().strip()
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
report=f'''# T-570 — Task Contract / Ledger / Finish Gate plain-Russian note (docs-only slice)

**Verdict: PARTIAL (docs-only; T-377 gate requires live CUA for PASS with ui_impact=yes; no live work done).** herness commit `{commit}`, `docs/nexus/AGENT-VIEW-TASK-CONTRACT-PLAIN-RU.md`.

## Content
- Explains Task Contract (desired result + constraints + success evidence), Task State Ledger (facts/constraints/evidence/TTL, not screen history), independent Finish Gate (does not trust agent's "done" or button press; checks pre/postconditions against independent evidence), auxiliary AgentView (window map of elements, not proof of result).
- Synthetic «Открыть файл» JSON example (fictional names): task_contract intent/constraints/preconditions/success/reversibility/evidence_class_required observed; task_state_ledger entries observed/inferred/unknown with TTL and constraints_status; finish_gate independent=true, declared_by_agent=false, verdict NOT_VERIFIED_YET; agent_view auxiliary_observation with elements and unknown canvas.
- Explicit "design-only NOT wired": not wired to runtime, not a live benchmark (NEXUS-01/02/R3 prototypes not run, example invented), no 100% realism (network/internal memory/canvas invisible → unknown), not universal driver/password reader, AgentView cannot prove result, no efficiency/reliability claims without real reproducible live trials.
- Links: AGENTVIEW-R3-OUTCOME-FIRST-SPEC.md, AGENTVIEW-FABRIC-SPEC-R0.md, AUDIT-01.md, AUDIT-02-VERIFIED.md, AGENT-VIEW-R3-PLAIN-RU.md, T-569-PLAIN-RU.md (owner explainer), T-569-evidence dir, AGENT-VIEW-PLAIN-RU.md, NEXUS-EVIDENCE-CLASSES-R0.md.

## Evidence
- `unittest-t570.log` — doc terms + valid synthetic JSON example + all repo-relative links resolve + T-569-evidence dir exists: 1/1 rc0.

## Limitations
- Docs-only; no code/room.rs/deploy; no live claims; synthetic example invented; README not touched (readme guards not needed).
'''
rep=r'C:\111\herness\lab\reports\T-570-EXECUTOR.md'; open(rep,'w',encoding='utf-8').write(report)
evid=[{"kind":"test","ref":"lab/tasks/T-570-evidence/unittest-t570.log","rc":0,"sha256":sha(os.path.join(ev,'unittest-t570.log'))},{"kind":"file","ref":repo+"\\docs\\nexus\\AGENT-VIEW-TASK-CONTRACT-PLAIN-RU.md","sha256":sha(repo+"\\docs\\nexus\\AGENT-VIEW-TASK-CONTRACT-PLAIN-RU.md")},{"kind":"report","ref":"lab/reports/T-570-EXECUTOR.md","sha256":sha(rep)}]
res={"verdict":"PARTIAL","reason":"Docs-only plain-Russian note written: Task Contract, Task State Ledger, independent Finish Gate, auxiliary AgentView; synthetic «Открыть файл» JSON; explicit design-only NOT wired and non-claims; links to R3/FABRIC spec, AUDIT-01/02, T-569-PLAIN-RU + evidence; link/JSON test 1/1 rc0. No code/deploy/live claims.","evidence":evid,"limitations":"Docs-only; T-377 gate means verdict PARTIAL (no live CUA); synthetic example invented; README untouched.","ui_evidence":"Docs-only note (no UI rendering change in this slice): Visual: not evaluated live — no new screenshots; Interaction: not run; Usability: not run; live CUA not run — limitation. unittest-t570.log 1/1 rc0; docs/nexus/AGENT-VIEW-TASK-CONTRACT-PLAIN-RU.md; report lab/reports/T-570-EXECUTOR.md.","commit":commit,"agent_impact":"no","agent_note":"не влияет: docs-only учебная заметка; контракты/код не менялись"}
json.dump(res,open(r'C:\111\herness\lab\tasks\T-570-result.json','w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('written',commit)
