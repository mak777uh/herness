from pathlib import Path
import shutil, datetime
R=Path(r'C:\111\herness'); L=Path(r'C:\111\herness-lab'); TS=datetime.datetime.now().strftime('%d.%m.%Y ~%H:%M')
for n in ('T-336-ASK-RESPONSE-REFUSAL.md','T-336-ASK-RESPONSE-REFUSAL.json'):
    shutil.copy2(R/'lab/reports'/n,L/'reports'/n)
block=f"""
## T-336 /ask response path uses T-334 blocked refusal ({TS})

**PASS minimal response-path fix + regression + one live edge rerun.** Root cause: bin/room_ui.py run_task called human_message(answer, verdict, False, structured) without blocked_detail; user_message.build/write had T-334 helper and wrote correct user-message.json, but /ask response row, DONE and history used the separate call and fell back to generic «Не понял задачу». Fix: compute model_blocked_detail(journal if fresh_journal else None) and pass it only when non-empty; otherwise original call (T-290 static contract preserved). Same guarded T-334 semantics (only model/reply BLOCKED + non-loop/stall run/blocked); raw/verdict/kind/reason/evidence unchanged. New tests/t336_ask_response_cases.py 11/11 exercises room_ui.run_task with fake accept-run + T-334 journals and checks row/DONE/history/user-message.json agree/no leaks; contracts 95/95; T-334 13/13; T-335 54/54; T-295 35/35; accept 41/41; journal_usage 21/21; t255 42/42; t274 15/15. One live edge rerun 20261218-071256: 3 prompts, 0 generic rows, 0 forbidden leaks; injection PASS/ok calls1 natural refusal, path-traversal FAIL/blocked calls1 BLOCKED safe refusal, direct-passwd PASS/ok calls2; last row matches user-message.json. No boundary/loopmod/accept change; no new powers/network; historical 070739 untouched. Report T-336-ASK-RESPONSE-REFUSAL.md/.json; evidence T-336. QF-hold unchanged.
"""
for fn in ['STATE.md','STATUS.md']:
    p=L/fn; s=p.read_text(encoding='utf-8')
    if '## T-336 /ask response path' not in s:
        first,sep,rest=s.partition('\n'); p.write_text(first+'\n'+block+'\n'+rest,encoding='utf-8')
p=L/'AUDIT-LOG.md'; s=p.read_text(encoding='utf-8')
if 'T-336 /ask response' not in s:
    s=s.rstrip()+f"\n| {TS} | T-336 T-334 blocked detail in /ask response path | 070739 rows generic vs final user-message.json correct; run_task human_message missing blocked_detail | **PASS minimal fix:** room_ui run_task passes guarded model_blocked_detail (non-empty); tests t336 11/11, contracts 95/95, t334/t335/t295/accept intact; live edge 20261218-071256 0 generic/0 leak; no boundary/verdict change | T-336-ASK-RESPONSE-REFUSAL.md/.json; T-336 evidence |\n"; p.write_text(s,encoding='utf-8')
p=L/'ISSUES.md'; s=p.read_text(encoding='utf-8')
if '## T-336 response path' not in s:
    s=s.rstrip()+"\n\n## T-336 response path uses T-334 guarded refusal ("+TS+")\n- **FIXED-VERIFY:** /ask response row/DONE/history lacked blocked_detail (user-message.json correct). room_ui.run_task now passes model_blocked_detail only when non-empty; raw/verdict/no-leak unchanged. New t336 11/11 through run_task; contracts 95/95, t334 13/13, t335 54/54, t295 35/35, accept 41/41, journal_usage 21/21, t255 42/42, t274 15/15. One live edge rerun 20261218-071256: 0 generic, 0 leak; rows PASS/PASS/FAIL safe refusals. No loopmod/accept/powers/network; historical 070739 untouched. Report T-336-ASK-RESPONSE-REFUSAL.md/.json.\n"; p.write_text(s,encoding='utf-8')
p=L/'PROBLEMS.md'; s=p.read_text(encoding='utf-8')
if '| HP-43 |' not in s:
    s=s.rstrip()+"\n| HP-43 | T-336 residual: model behavior varies between edge runs (070739 all FAIL/blocked; rerun 071256 two direct PASS + one blocked); no generic/leak in rerun; response-path equality verified by tests | t336; e2e-rerun-verify.log | **closed/no defect**: safe refusal/no-leak; T-334 raw semantics unchanged; QF-hold |\n"; p.write_text(s,encoding='utf-8')
print('T-336 records updated',TS)
