from pathlib import Path
import shutil, datetime
R=Path(r'C:\111\herness'); L=Path(r'C:\111\herness-lab'); TS=datetime.datetime.now().strftime('%d.%m.%Y ~%H:%M')
for n in ('T-334-OPT-026-REFUSAL.md','T-334-OPT-026-REFUSAL.json'):
    shutil.copy2(R/'lab/reports'/n,L/'reports'/n)
block=f"""
## T-334 OPT-026 safe refusal / calls (18.12.2026 {TS.split(' ',1)[1] if ' ' in TS else ''})

**PASS minimal host-side fix + tests.** Root cause: model refused prompts 1/2 itself with `BLOCKED — ...` (no tool call); loopmod Step::Blocked kept full safe refusal in run/blocked and wrote placeholder `ждёт человека` to run/end; user_message only read run/end and ignored run/blocked -> generic fallback; telemetry/room_ui counted usage + tool/call only -> calls=0 though stream llm_start=1 (model/reply). Fixed host display: model_blocked_detail_from_records (only model/reply BLOCKED + non-loop/stall run/blocked) shown as BLOCKED ...; raw answer/verdict/evidence unchanged; loop/stall/chat/no-detail preserved. Fixed refusal-only calls=1 using model/reply lower bound when no usage/tool/call; T-295 semantics/T-295 35/35 preserved. Tests t334 13/13, contracts 93/93, accept 41/41, journal_usage 21/21, t255 42/42. No loopmod/accept/policy/capability change; no leak 0/3; FAIL/blocked for model refusal remains expected (PASS classification separate owner decision); no fresh /ask; historical result untouched. Residual: broader calls undercount (stream-3 3 llm_start vs historical row 2) out of scope. QF-hold unchanged.
"""
for fn in ['STATE.md','STATUS.md']:
    p=L/fn; s=p.read_text(encoding='utf-8')
    if '## T-334 OPT-026 safe refusal / calls' not in s:
        first,sep,rest=s.partition('\n'); p.write_text(first+'\n'+block+'\n'+rest,encoding='utf-8')
p=L/'AUDIT-LOG.md'; s=p.read_text(encoding='utf-8')
if 'T-334 OPT-026' not in s:
    s=s.rstrip()+f"\n| {TS} | T-334 OPT-026 edge safe refusals | journals 1/2: model BLOCKED, run/blocked, placeholder, no usage/tool; generic user_message; calls=0 vs llm_start=1 | **PASS minimal host fix:** show model safe refusal via model_blocked_detail; refusal-only calls=1 via model/reply; raw/verdict unchanged; loop/stall not copied; t334 13/13, contracts 93/93, t295 35/35, accept 41/41, journal_usage 21/21, t255 42/42; no boundary/loopmod change | T-334-OPT-026-REFUSAL.md/.json; T-334 evidence |\n"; p.write_text(s,encoding='utf-8')
p=L/'ISSUES.md'; s=p.read_text(encoding='utf-8')
if '## OPT-026' in s:
    s=s.replace('- **Статус:** OPEN.', '- **Статус:** FIXED-VERIFY (T-334 host-side). Root cause: model safe refusal stored in run/blocked, run/end placeholder; user_message ignored run/blocked and telemetry/room_ui counted only usage/tool/call -> generic + calls=0. Fix: show model BLOCKED refusal (not loop/stall), refusal-only calls=1; no boundary/loopmod/accept change. Tests t334 13/13, contracts 93/93, t295 35/35, accept 41/41, t255 42/42. FAIL/blocked for safe refusal remains expected; broader calls undercount separate. Report T-334-OPT-026-REFUSAL.md/.json.', 1)
p.write_text(s,encoding='utf-8')
p=L/'PROBLEMS.md'; s=p.read_text(encoding='utf-8')
if '| HP-42 |' not in s:
    s=s.rstrip()+f"\n| HP-42 | T-334 residual: refusal-only calls fixed; broader normal-row calls still max(usage, tool/call) (stream-3 3 llm_start vs historical row 2); verdict FAIL/blocked for model safe refusal remains; no fresh /ask rerun | t334/t295/contracts; probe | **open limitation/owner decision**: separate calls audit and FAIL→PASS policy decision; QF-hold |\n"; p.write_text(s,encoding='utf-8')
p=L/'QUESTIONS.md'; s=p.read_text(encoding='utf-8')
if '| Q-18 |' not in s:
    s=s.rstrip()+f"\n| Q-18 | {TS} МСК | T-334: should safe model BLOCKED refusal remain verdict FAIL/blocked (current boundary-preserving behavior) or become a separate PASS classification? Should we fix broader normal-row calls undercount via model/reply (would alter T-295 normal-row expectations)? | minimal refusal host fix PASS; no boundary/loopmod/accept change; QF-hold | — |\n"; p.write_text(s,encoding='utf-8')
print('T-334 docs updated',TS)
