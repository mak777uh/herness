from pathlib import Path
import shutil, datetime
R=Path(r'C:\111\herness'); L=Path(r'C:\111\herness-lab'); TS=datetime.datetime.now().strftime('%d.%m.%Y ~%H:%M')
for n in ('T-350-TASK-COMMENTS.md','T-350-TASK-COMMENTS.json'):
    shutil.copy2(R/'lab/reports'/n,L/'reports'/n)
block=f"""
## T-350 / D-139 task comments — chat thread, voice field, executor context ({TS})

**PASS design + staged implementation; ui_impact=yes evidence: 6 screenshots + owner voice-append proof + external reload proof + tests; live manual CUA by lead pending.** Separate append-only taskcomments.json (herness.taskcomments.r1): core/task_comments.py strict store + CLI, TaskCommentsStore Rust + mtime sync, chat modal accessible via 💬 on queue rows/cards/inspector tasks; source typed|voice via system dictation into same field (no STT/audio); unknown task honest error/notice. task_loop context pack includes all task fields + all comments + conflict policy, SubprocessExecutor env HERNESS_TASK_COMMENTS_JSON/HERNESS_CONTEXT_PACK_JSON. Tests t350 19/19, UI cargo 176 lib+16 bin, UI owner voice append revision 3->4 old preserved, external agent reload notice. UI commit herness-ui-rs e338bc5; report T-350-TASK-COMMENTS.md/.json; evidence T-350. Local full contracts stops at unrelated T-263 artifact. No new powers/agents/network/STT; QF-hold unchanged.
"""
for fn in ['STATE.md','STATUS.md']:
    p=L/fn; s=p.read_text(encoding='utf-8')
    if '## T-350 / D-139 task comments' not in s:
        first,sep,rest=s.partition('\n'); p.write_text(first+'\n'+block+'\n'+rest,encoding='utf-8')
p=L/'AUDIT-LOG.md'; s=p.read_text(encoding='utf-8')
if 'T-350 / D-139 task comments' not in s:
    s=s.rstrip()+f"\n| {TS} | T-350 / D-139 task comments | append-only taskcomments r1 + UI chat modal/voice field + context pack | **PASS staged:** t350 19/19; UI cargo 176+16; 6 screenshots; voice append 3->4; external reload proof; UI e338bc5; lead live CUA pending | T-350-TASK-COMMENTS.md/.json; T-350 evidence |\n"; p.write_text(s,encoding='utf-8')
p=L/'ISSUES.md'; s=p.read_text(encoding='utf-8')
if 'T-350 / D-139 task comments' not in s:
    s=s.rstrip()+"\n\n## T-350 / D-139 task comments ("+TS+")\n- **PASS staged, lead UI review pending:** append-only taskcomments.json (herness.taskcomments.r1) with strict validation/append-only guard/unknown-id error; Rust UI store + chat modal (💬 counts in queue rows/cards and inspector tasks), owner typed/voice field via system dictation (no STT/audio), external mtime reload notice preserving draft; executor context pack includes all task fields and all comments, env HERNESS_TASK_COMMENTS_JSON/HERNESS_CONTEXT_PACK_JSON. Evidence: t350 19/19; UI cargo 176 lib+16 bin; 6 screenshots; UI voice append proof rev 3→4 old preserved; external reload proof. UI commit e338bc5. No production data seeded; live manual CUA click-through pending. Local contracts stopped at unrelated T-263 artifact. No new powers/QF-hold unchanged.\n"; p.write_text(s,encoding='utf-8')
print('T-350 docs updated',TS)
