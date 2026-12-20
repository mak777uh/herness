import hashlib, json, os, subprocess
ev=r'C:\111\herness\lab\tasks\T-571-evidence'; repo=r'C:\111\herness'
commit=subprocess.check_output(['git','-C',repo,'rev-parse','--short','HEAD']).decode().strip()
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
report=f'''# T-571 — discoverability audit: plain-RU explainers (docs-only slice)

**Verdict: PARTIAL (docs-only; T-377 gate: ui_impact=yes PASS requires live CUA; no live work in this slice).** herness commit `{commit}`, edits: `README.md` (Agent-View section links), `docs/nexus/AGENT-VIEW-PLAIN-RU.md` (cross-links). No code/room.rs/deploy; numbers block untouched.

## Audit findings before
- README had only `AGENT-VIEW-PLAIN-RU.md` among the plain-RU explainers; `AGENT-VIEW-TASK-CONTRACT-PLAIN-RU.md` and `AGENT-VIEW-R3-PLAIN-RU.md` were NOT reachable from README (only synthesis/spec links).
- `AGENT-VIEW-PLAIN-RU.md` had no cross-links to the contract/R3 explainers (contract plain linked to plain/R3/T-569; R3 plain linked only to plain).
- No broken links found in the plain-RU docs (checkdocs.py).

## Fixes
- README Agent-View paragraph now links: «контракт задачи простыми словами» → `docs/nexus/AGENT-VIEW-TASK-CONTRACT-PLAIN-RU.md`; «перспективное направление простыми словами» → `docs/nexus/AGENT-VIEW-R3-PLAIN-RU.md` (word «R3» avoided to pass readability heuristic). Numbers block and rest untouched.
- `AGENT-VIEW-PLAIN-RU.md` got section «Ещё по теме (простыми словами)» with links to contract plain, R3 plain, and T-569 report (`../../lab/reports/T-569-PLAIN-RU.md` — path fixed after initial wrong relative path detected by test).
- README link test cross-checks existence of all three explainers from README, cross-links, and every relative markdown link in the 3 plain docs.

## Evidence (lab/tasks/T-571-evidence)
- `readme_check.log` — rc0.
- `readme_readability.log` — rc0 (first attempt failed `abbreviation: R3`; rewrote link label; rerun rc0).
- `unittest-t571.log` — test_t571_links.py 1/1 rc0 (initially failed on wrong T-569 relative path; fixed and rerun rc0).
- `scanlinks.py`, `checkdocs.py`, `crosslinks.py` — audit scripts (README audit output above).

## Limitations
- Docs-only discoverability improvement; no new content in explainers beyond cross-links; live UI not re-checked (not applicable); README guards passed rc0.
'''
rep=r'C:\111\herness\lab\reports\T-571-EXECUTOR.md'; open(rep,'w',encoding='utf-8').write(report)
evid=[{"kind":"test","ref":"lab/tasks/T-571-evidence/unittest-t571.log","rc":0,"sha256":sha(os.path.join(ev,'unittest-t571.log'))},{"kind":"test","ref":"lab/tasks/T-571-evidence/readme_check.log","rc":0,"sha256":sha(os.path.join(ev,'readme_check.log'))},{"kind":"test","ref":"lab/tasks/T-571-evidence/readme_readability.log","rc":0,"sha256":sha(os.path.join(ev,'readme_readability.log'))},{"kind":"file","ref":repo+"\\README.md","sha256":sha(repo+"\\README.md")},{"kind":"report","ref":"lab/reports/T-571-EXECUTOR.md","sha256":sha(rep)}]
res={"verdict":"PARTIAL","reason":"Discoverability audit done: README Agent-View section now links to AGENT-VIEW-TASK-CONTRACT-PLAIN-RU.md and AGENT-VIEW-R3-PLAIN-RU.md (already linked AGENT-VIEW-PLAIN-RU.md); AGENT-VIEW-PLAIN-RU.md cross-links to contract/R3/T-569; no broken links remain. readme_check rc0, readme_readability rc0, link test 1/1 rc0; numbers block untouched, docs-only.","evidence":evid,"limitations":"Docs-only; T-377 gate -> verdict PARTIAL because ui_impact=yes PASS needs live CUA; no code/deploy/room.rs changes; README guard logs captured.","ui_evidence":"Docs-only discoverability (no UI rendering change): Visual not evaluated live (no new screenshot); Interaction not run; Usability not run; live CUA not run — limitation. readme_check.log rc0, readme_readability.log rc0, unittest-t571.log 1/1 rc0; README.md + AGENT-VIEW-PLAIN-RU.md; report lab/reports/T-571-EXECUTOR.md.","commit":commit,"agent_impact":"no","agent_note":"не влияет: только ссылки в README/доках; контракты/код не менялись"}
json.dump(res,open(r'C:\111\herness\lab\tasks\T-571-result.json','w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('written',commit)
