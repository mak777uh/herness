from pathlib import Path
import shutil, datetime
R=Path(r'C:\111\herness'); L=Path(r'C:\111\herness-lab'); TS=datetime.datetime.now().strftime('%d.%m.%Y ~%H:%M')
for n in ('T-335-CALLS-SEMANTICS.md','T-335-CALLS-SEMANTICS.json'):
    shutil.copy2(R/'lab/reports'/n,L/'reports'/n)
block=f"""
## T-335 calls semantics audit (HP-42/Q-18) ({TS})

**PASS audit + documented expected semantics + pinned tests; no behavior change.** Audited 15 existing rows (T-288 U01–U06, T-292 U07–U12, T-334 journals 1–3): `stream llm_start == journal model/reply` everywhere; stream is derived from model/reply in bin/stream_base.py. Normal rows U01/U04/U05/U07/U11 and T-334 direct-passwd have one extra final-prose model reply (model/reply=llm_start=calls+1, tool/call=usage=calls); T-295's intended calls semantics = tool/usage-bearing rounds, final prose is not a tool round. Stalled U06/U09 (12/21) and direct U03=1 preserved; T-334 refusal-only calls=1 exception preserved. Retries: model.rs retries transport up to 2 and marks usage unknown; no per-attempt events; calls counts completed turns not HTTP attempts. No room_ui/telemetry/loopmod/accept change; no /ask; historical rows untouched. Tests t335 54/54, contracts 94/94, t295 35/35, t334 13/13, accept 41/41, journal_usage 21/21, t255 42/42. Report T-335-CALLS-SEMANTICS.md/.json; evidence T-335. QF-hold unchanged.
"""
for fn in ['STATE.md','STATUS.md']:
    p=L/fn; s=p.read_text(encoding='utf-8')
    if '## T-335 calls semantics audit' not in s:
        first,sep,rest=s.partition('\n'); p.write_text(first+'\n'+block+'\n'+rest,encoding='utf-8')
p=L/'AUDIT-LOG.md'; s=p.read_text(encoding='utf-8')
if 'T-335 calls semantics' not in s:
    s=s.rstrip()+f"\n| {TS} | T-335 HP-42/Q-18 calls semantics audit | 15 rows T-288/T-292/T-334; stream llm_start=model/reply; normal extra final prose reply vs calls=tool rounds; retries; T-334 exception | **PASS documented expected semantics + pinned tests, no behavior change:** T-295/T-334/accept/telemetry preserved; t335 54/54, contracts 94/94, t295 35/35, t334 13/13, accept 41/41, journal_usage 21/21; no powers/network; no /ask | T-335-CALLS-SEMANTICS.md/.json; T-335 evidence |\n"; p.write_text(s,encoding='utf-8')
p=L/'ISSUES.md'; s=p.read_text(encoding='utf-8')
if '## HP-42 / Q-18 calls semantics (T-335' not in s:
    s=s.rstrip()+"\n\n## HP-42 / Q-18 calls semantics (T-335 "+TS+")\n- **Audited, expected semantics — no code behavior change.** `calls` for normal tool runs = tool/usage-bearing rounds (T-295); `llm_start` = every completed model reply including final prose after tool loop; stream llm_start derived from journal model/reply. T-334 refusal-only exception calls=1 preserved; direct-passwd 2 vs 3 model replies; T-295 stalls 12/21 preserved. Retries collapse to one completed turn with unknown usage; no per-attempt events. New tests t335 54/54 + contracts 94/94 pin semantics; optional all-model-replies/HTTP-attempt metric is a separate owner decision. Report T-335-CALLS-SEMANTICS.md/.json.\n"; p.write_text(s,encoding='utf-8')
p=L/'PROBLEMS.md'; lines=p.read_text(encoding='utf-8').splitlines(); out=[]; hit=False
for line in lines:
    if line.startswith('| HP-42 |'):
        hit=True
        line='| HP-42 | T-334/T-335 calls semantics: normal-row stream llm_start includes final prose model reply (U01/U04/U05/U07/U11/T-334 direct = calls+1); intentional T-295 calls=tool/usage-bearing rounds; T-334 refusal-only exception calls=1; no behavior change | audit.log; t335 54/54, contracts 94/94, t295 35/35, t334 13/13 | **resolved — documented expected semantics + pinned tests (T-335 PASS)**; all-model-replies/HTTP-attempt metric separate owner decision; QF-hold |'
    out.append(line)
if not hit: out.append('| HP-42 | T-335 calls semantics audit PASS: documented expected T-295/T-334 semantics + tests; no behavior change | T-335 report | resolved |')
p.write_text('\n'.join(out)+'\n',encoding='utf-8')
p=L/'QUESTIONS.md'; lines=p.read_text(encoding='utf-8').splitlines(); out=[]; hit=False
for line in lines:
    if line.startswith('| Q-18 |'):
        hit=True
        line='| Q-18 | '+TS+' МСК | T-335 resolved: T-295/T-334 calls semantics documented (normal calls=tool rounds; llm_start includes final prose; refusal-only exception=1); no behavior change. If owner wants all-model-replies or HTTP-attempt metric, that is a separate explicit metric/migration decision | t335 54/54; contracts 94/94; t295/t334 preserved | resolved/documented; Q-19 tracks optional metric |'
    out.append(line)
if not hit: out.append('| Q-18 | '+TS+' МСК | T-335 resolved calls semantics documented; optional new metric separate owner decision | T-335 report | resolved |')
if not any(x.startswith('| Q-19 |') for x in out):
    out.append('| Q-19 | '+TS+' МСК | Should HerNess add an explicit all-model-replies/HTTP-attempt metric (e.g. U01=4, U04=4, U05=5, U07=4, U11=2, T-334 direct=3) instead of redefining T-295 calls? | current calls preserved; no behavior change | — |')
p.write_text('\n'.join(out)+'\n',encoding='utf-8')
print('T-335 docs updated',TS)
