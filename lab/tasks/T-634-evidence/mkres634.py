import hashlib, json, os, subprocess
ev=r'C:\111\herness\lab\tasks\T-634-evidence'; repo=r'C:\111\herness'
commit=subprocess.check_output(['git','-C',repo,'rev-parse','--short','HEAD']).decode().strip()
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
report=f'''# T-634 — AV-SHELL-SAFETY-R0: threat model for continuous screen mirror (docs-only research brief)

**Verdict: PARTIAL (docs-only; T-377 gate ui_impact=yes PASS needs live CUA; no live work in this slice).** herness commit `{commit}`, `docs/nexus/AV-SHELL-SAFETY-R0.md`. No code/screen capture/deploy/room.rs changes.

## Content
- Plain-Russian threat model: what continuous live screen capture sees (passwords/password fields, personal messages/mail/medical docs, banking notifications/card numbers, tokens/keys in terminals/browsers, whole desktop incl. unrelated windows, JSONL log becoming persistent copy of sensitive data). Threat table: accidental observation, local storage, agent as receiver (OCR noise), local attacker reading journals, misconfiguration.
- Minimization/redaction strategy: excluded regions/apps by default (password managers, banks/payments, messengers/mail, terminals with keys, password fields, system popups/protected areas; unknown app → excluded = default-deny), explicit opt-in per application/window (no whole-desktop), redact/mask secrets BEFORE agent/log events (replace with marker, no OCR on excluded), local storage only (no network/cloud/external models; full frames in memory only like T-627, local events with TTL/rotation, owner-only permissions), kill-switch (visible hotkey/signal stops capture, clears unpersisted frames, works even under stuck OCR), audit log of opt-in/excluded regions/on-off/events sent (without content), principle "better not see than see extra" (own-window mode, explicit expansion only).
- What T-612/T-614/T-627 own-window tests do NOT prove: T-612 is R0 design spec; T-614 bounded own Tk/PrintWindow test with own window only, full-frame in memory; T-627 pilot on own 520x160 Tk «Export saved. Invoice 2026.» window — no other windows touched, no input sent; they don't test live desktop capture with passwords/banking/messengers/foreign windows, excluded regions/opt-in/redaction/audit/kill-switch, OCR noise on foreign data.
- Live requirements: explicit owner gate per live mode; QF-hold applies (no live capture/desktop clicks before owner decision/gates); privacy protocol/tests on temp windows with synthetic secrets first, then limited owner-approved live scenario + audit.
- Honest boundaries: not legal expertise (GDPR/152-FZ/SOC2 etc not assessed), does not guarantee security (OS compromise/new apps/misconfig residual risk), measures are R0 recommendations not implemented claims.

## Evidence
- `unittest-t634.log` — doc terms + links resolution test 1/1 rc0 (initially failed on wrong relative path depth to T-627 report; fixed `../../lab/reports/...` and rerun rc0).

## Limitations
- Docs-only; no code/capture/deploy; no live claims; T-627 report path fixed.
'''
rep=r'C:\111\herness\lab\reports\T-634-EXECUTOR.md'; open(rep,'w',encoding='utf-8').write(report)
evid=[{"kind":"test","ref":"lab/tasks/T-634-evidence/unittest-t634.log","rc":0,"sha256":sha(os.path.join(ev,'unittest-t634.log'))},{"kind":"file","ref":repo+"\\docs\\nexus\\AV-SHELL-SAFETY-R0.md","sha256":sha(repo+"\\docs\\nexus\\AV-SHELL-SAFETY-R0.md")},{"kind":"report","ref":"lab/reports/T-634-EXECUTOR.md","sha256":sha(rep)}]
res={"verdict":"PARTIAL","reason":"Docs-only threat model written in plain Russian: what live screen mirror sees, threat table, minimization/redaction (excluded regions/apps, opt-in, local storage, kill-switch, audit), what own-window T-612/T-614/T-627 tests do not prove, live requires owner gate + QF-hold, non-legal/non-guarantee limits; link test 1/1 rc0. No code/capture/deploy.","evidence":evid,"limitations":"Docs-only; T-377 gate -> PARTIAL (no live CUA/runtime); no legal certification or security guarantee; no live capture performed.","ui_evidence":"Docs-only threat model (no UI rendering change): Visual not evaluated live (no screenshot); Interaction not run; Usability not run; live CUA not run — limitation. unittest-t634.log 1/1 rc0; docs/nexus/AV-SHELL-SAFETY-R0.md; report lab/reports/T-634-EXECUTOR.md.","commit":commit,"agent_impact":"no","agent_note":"не влияет: docs-only threat model; контракты/код не менялись"}
json.dump(res,open(r'C:\111\herness\lab\tasks\T-634-result.json','w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('written',commit)
