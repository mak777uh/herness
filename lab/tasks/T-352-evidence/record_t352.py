from pathlib import Path
import shutil, datetime
R=Path(r'C:\111\herness'); L=Path(r'C:\111\herness-lab'); TS=datetime.datetime.now().strftime('%d.%m.%Y ~%H:%M')
for n in ('T-352-OUTBOX-R1.md','T-352-OUTBOX-R1.json'):
    shutil.copy2(R/'lab/reports'/n,L/'reports'/n)
block=f"""
## T-352 / T-346 slice 2 — transactional claim+dispatch outbox ({TS})

**PASS design + smallest tested slice; lead review pending; slice 3 lease NOT started.** Board lock transaction: dispatch loads/claims board, save_locked, appends deterministic claim.dispatch events to append-only JSONL outbox (schema herness.taskdispatch.outbox.v1; event_id = sha256(schema/task_id/owner/claimed_at)), then writes dispatch.json projection. Crash after board before outbox = probe missing -> explicit repair --apply appends same deterministic events (board untouched); crash after outbox before dispatch.json = probe pending -> deliver/ack from outbox; crash before board = open/no phantom. Idempotent deliver/repeat ack/duplicate event; read-only probe + pending/deliver/ack/repair CLI; stale writer conflict. Tests t352 22/22 (including three crash windows, duplicate delivery/ack, CLI, D-136 gate, Task schema unchanged); T-346 8/8; T-347 25/25; T-125 dispatch wrapper pass. No automatic send/agent/LLM/network/new powers; report T-352-OUTBOX-R1.md/.json; evidence T-352. Local full test_contracts stops at unrelated T-263 artifact. QF-hold unchanged.
"""
for fn in ['STATE.md','STATUS.md']:
    p=L/fn; s=p.read_text(encoding='utf-8')
    if '## T-352 / T-346 slice 2' not in s:
        first,sep,rest=s.partition('\n'); p.write_text(first+'\n'+block+'\n'+rest,encoding='utf-8')
p=L/'AUDIT-LOG.md'; s=p.read_text(encoding='utf-8')
if 'T-352 / T-346 slice 2' not in s:
    s=s.rstrip()+f"\n| {TS} | T-352 / T-346 slice 2 transactional outbox | board lock transaction + deterministic append-only outbox + idempotent deliver/ack + read-only probe/repair | **PASS slice 2:** t352 22/22; T-346 8/8; T-347 25/25; crash/lost-wake/stale tests; no send/agents/powers; lease slice 3 not started | T-352-OUTBOX-R1.md/.json; T-352 evidence |\n"; p.write_text(s,encoding='utf-8')
p=L/'ISSUES.md'; s=p.read_text(encoding='utf-8')
if 'T-352 / T-346 slice 2' not in s:
    s=s.rstrip()+"\n\n## T-352 / T-346 slice 2 transactional outbox ("+TS+")\n- **PASS design + tested slice, lead review pending:** board and deterministic outbox now under board lock: `TaskBoard.save_locked` -> append-only `claim.dispatch` JSONL events (deterministic `evt-sha256(task_id/owner/claimed_at)`) -> dispatch.json projection; read-only `bin/task_outbox.py probe` + pending/deliver/ack/repair --apply; duplicate delivery/ack idempotent, ack append-only. Crash windows: before board commit = no phantom; board claimed before outbox = probe missing + explicit deterministic repair; outbox before dispatch.json = pending deliver/ack. Tests t352 22/22, T-346 8/8, T-347 25/25, T-125 dispatch case; stale writer conflict. No auto send/agents/LLM/network/new powers; Task schema/D-136/T-347 gates unchanged; lease/heartbeat/expiry slice 3 NOT started. Local full test_contracts stops at unrelated T-263 artifact. QF-hold unchanged.\n"; p.write_text(s,encoding='utf-8')
print('T-352 docs updated',TS)
