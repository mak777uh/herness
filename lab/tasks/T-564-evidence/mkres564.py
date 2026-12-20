import hashlib, json, os, subprocess
ev=r'C:\111\herness\lab\tasks\T-564-evidence'; repo=r'C:\111\herness'
commit=subprocess.check_output(['git','-C',repo,'rev-parse','--short','HEAD']).decode().strip()
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
report=f'''# T-564 — AGENT-VIEW plain-Russian novice note (docs-only slice)

**Verdict: PARTIAL (docs-only; T-377 gate requires live CUA for PASS with ui_impact=yes; no live work in this docs slice).** herness commit `{commit}`, `docs/nexus/AGENT-VIEW-PLAIN-RU.md`.

## Content
- One-sentence definition: Agent-View — описание окна как «карты окна/полей» без пикселей (структурированный JSON-снимок сцены, дельта-обновления, компактнее скриншота).
- Why needed; what it isn't. Synthetic "Открыть файл" JSON example with invented names (schema herness.agent-view.v1, nodes dialog/edit/button/list/list_item, bounds, state, actions, evidence_class, confidence, source_layer, ancestry, unknowns u1/u2, limits_hit).
- Field table: role/kind, name, state, bounds, ancestry (explained as explanatory term — spec uses parent/id), freshness (at_monotonic_ms+ttl_ms pair), unknown(s), actions, evidence_class/confidence, source_layer, deltas, limits_hit.
- Evidence classes observed/inferred/proved/predicted + UnknownItem (links NEXUS-EVIDENCE-CLASSES-R0.md; refers to NEXUS-LANE-R0 semantics).
- Non-goals: not wired to runtime (S0 draft schema), not a live benchmark (NEXUS-01/02 not run, example invented), accessibility tree can lie/miss canvas; no passwords/hidden values; not universal driver; no live desktop clicks.
- Links: AGENT-VIEW-TASK-SPEC.md, NEXUS-02-SKETCH.md, AUDIT-01.md (+ evidence classes, lane R0, sample).

## Evidence
- `unittest-t564.log` — doc terms + valid JSON example + link resolution test 1/1 rc0.

## Limitations
- Docs-only; no code/room.rs/deploy changes; no live claims; demo JSON is synthetic illustration (explanatory `ancestry`/`freshness` naming differs from spec's parent/timestamps as noted in doc).
'''
rep=r'C:\111\herness\lab\reports\T-564-EXECUTOR.md'; open(rep,'w',encoding='utf-8').write(report)
evid=[{"kind":"test","ref":"lab/tasks/T-564-evidence/unittest-t564.log","rc":0,"sha256":sha(os.path.join(ev,'unittest-t564.log'))},{"kind":"file","ref":repo+"\\docs\\nexus\\AGENT-VIEW-PLAIN-RU.md","sha256":sha(repo+"\\docs\\nexus\\AGENT-VIEW-PLAIN-RU.md")},{"kind":"report","ref":"lab/reports/T-564-EXECUTOR.md","sha256":sha(rep)}]
res={"verdict":"PARTIAL","reason":"Docs-only plain-Russian AGENT-VIEW note written: map-of-window explanation, synthetic «Открыть файл» JSON with invented names, field table (role/name/state/bounds/ancestry/freshness/unknown), observed/inferred/proved/predicted/UnknownItem, non-goals, links to AGENT-VIEW-TASK-SPEC.md/NEXUS-02-SKETCH.md/AUDIT-01.md; test 1/1 rc0. No code/deploy/live claims.","evidence":evid,"limitations":"Docs-only; T-377 gate means verdict PARTIAL (no live CUA); JSON example is synthetic and explanatory terms ancestry/freshness map to spec parent/timestamps.","ui_evidence":"Docs-only note (no UI rendering change in this slice): Visual: not evaluated live — no new screenshots taken; Interaction: not run; Usability: not run; live CUA not run — limitation. unittest-t564.log 1/1 rc0; docs/nexus/AGENT-VIEW-PLAIN-RU.md; report lab/reports/T-564-EXECUTOR.md.","commit":commit,"agent_impact":"no","agent_note":"не влияет: docs-only учебная заметка; контракты/код не менялись"}
json.dump(res,open(r'C:\111\herness\lab\tasks\T-564-result.json','w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('written',commit)
