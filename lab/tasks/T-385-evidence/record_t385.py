from pathlib import Path
import shutil, datetime
R=Path(r'C:\111\herness'); L=Path(r'C:\111\herness-lab'); TS=datetime.datetime.now().strftime('%d.%m.%Y ~%H:%M')
for n in ('T-385-UI-DESTRUCTIVE-ACTIONS.md','T-385-UI-DESTRUCTIVE-ACTIONS.json'): shutil.copy2(R/'lab/reports'/n,L/'reports'/n)
block=f"""
## T-385 / UI P0 destructive actions ({TS})

**PASS tested UI slice; ui_impact=yes; live CUA after deploy = lead pending.** UI herness-ui-rs commit c8e2a7f, test exe 49717b…: shared safe confirm (name/consequences, cancel primary/default, Enter/Esc cancel) for task delete, schedule delete, manual finish. Task delete archives to tasks-archive.jsonl under board lock + Undo restore + visible toast; schedule delete confirms, rolls back + surfaces save error on failure, Undo reinsert; schedule toggle save errors surfaced; running task undeletable. Manual finish renamed «Завершить вручную без проверки» both buttons + confirm says verdict/evidence empty, not PASS/not T-347; existing Board::complete empty verdict/evidence unchanged (T-347 acceptance untouched). Tests red-first (t385-red.log unresolved safety module) → green 195 lib+18 bin+6 integration; 6 temp-home screenshots + manifest state assertions (T-300 removed+archive, schedule [], T-343 verdict/evidence empty). Installed live exe is old T-355-era; live CUA before/after after lead deploy pending. No production data/deploy, T-379 untouched, no new powers/agents/network. Report T-385-UI-DESTRUCTIVE-ACTIONS.md/.json; evidence T-385. QF unchanged.
"""
for fn in ['STATE.md','STATUS.md']:
 p=L/fn; s=p.read_text(encoding='utf-8')
 if '## T-385 / UI P0 destructive actions' not in s:
  first,sep,rest=s.partition('\n'); p.write_text(first+'\n'+block+'\n'+rest,encoding='utf-8')
p=L/'AUDIT-LOG.md'; s=p.read_text(encoding='utf-8')
if 'T-385 / UI P0 destructive actions' not in s:
 s=s.rstrip()+f"\n| {TS} | T-385 / UI P0 destructive actions | shared confirm task/schedule delete/manual finish; archive+undo; save error visible; running undeletable; rename manual finish | **PASS tested UI slice:** 195 lib+18 bin+6; red→green; 6 screenshots; live CUA after deploy lead pending; T-347 untouched; no new powers | T-385-UI-DESTRUCTIVE-ACTIONS.md/.json; T-385 evidence |\n"; p.write_text(s,encoding='utf-8')
p=L/'ISSUES.md'; s=p.read_text(encoding='utf-8')
if 'T-385 / UI P0 destructive actions' not in s:
 s=s.rstrip()+"\n\n## T-385 / UI P0 destructive actions ("+TS+")\n- **PASS tested UI slice; live CUA after deploy lead pending:** UI c8e2a7f, exe 49717b…; shared PendingConfirm/modal for task delete, schedule delete, manual finish; name+consequences; Cancel primary/default; Enter/Esc cancel; task delete archives to tasks-archive.jsonl under board lock + Undo restore + visible toast; schedule delete confirms, rolls back and shows save error on failure, Undo reinsert+rollback; toggle save errors visible; running in_progress undeletable (UI/safety/board). Manual finish buttons renamed «Завершить вручную без проверки» + confirm says verdict/evidence empty, not PASS/not T-347; Board::complete unchanged, T-347 acceptance untouched. Red tests first (t385-red.log unresolved safety module) → green 195 lib+18 bin+6 integration; 6 temp-home screenshots + manifest assertions (T-300 removed + archive true; schedule []; T-343 completed verdict/evidence empty). Installed live exe old T-355-era; no production data/deploy; T-379 untouched; no redesign/new powers; schedule undo in-memory only, task archive append-only; no global save cleanup outside scope. QF unchanged.\n"; p.write_text(s,encoding='utf-8')
print('T-385 docs updated',TS)
