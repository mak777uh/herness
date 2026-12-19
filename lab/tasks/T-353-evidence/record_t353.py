from pathlib import Path
import shutil, datetime
R=Path(r'C:\111\herness'); L=Path(r'C:\111\herness-lab'); TS=datetime.datetime.now().strftime('%d.%m.%Y ~%H:%M')
for n in ('T-353-LEASE-R1.md','T-353-LEASE-R1.json'):
    shutil.copy2(R/'lab/reports'/n,L/'reports'/n)
block=f"""
## T-353 / T-346 slice 3 — optional leases, heartbeat, expiry probe, explicit reap audit ({TS})

**PASS design + smallest tested slice; lead review pending; no auto-reaping/agents/LLM/network/new powers.** Optional Task fields lease_owner/lease_generation/lease_until/heartbeat_at (omitted when absent, legacy boards byte-compatible); opt-in lease claim via TaskBoard.claim(lease_ttl, now) or task_protocol claim --lease-ttl/--now; heartbeat only current owner+generation and only before expiry; read-only expiry_probe/task_lease probe (legacy unleased active listed, never reaped); explicit lead|owner reap/requeue with exact generation guard and expired-only check -> open, preserves lease_generation history, append-only <board>.lease-audit.jsonl. Tests t353 33/33 with controlled clock; focused contract wrappers T-125/T-346/T-347/T-350/T-352/T-353 ok; T-346 8/8, T-347 25/25, T-350 19/19, T-352 22/22. No Task status/schema bump; D-136/T-347/outbox/T-346 preserved. Report T-353-LEASE-R1.md/.json; evidence T-353. Local full test_contracts stops at unrelated T-263 artifact. QF-hold unchanged.
"""
for fn in ['STATE.md','STATUS.md']:
    p=L/fn; s=p.read_text(encoding='utf-8')
    if '## T-353 / T-346 slice 3' not in s:
        first,sep,rest=s.partition('\n'); p.write_text(first+'\n'+block+'\n'+rest,encoding='utf-8')
p=L/'AUDIT-LOG.md'; s=p.read_text(encoding='utf-8')
if 'T-353 / T-346 slice 3' not in s:
    s=s.rstrip()+f"\n| {TS} | T-353 / T-346 slice 3 optional leases | lease fields/claim TTL, heartbeat owner+gen, read-only probe, explicit lead/owner reap + audit | **PASS slice 3:** t353 33/33; T-346 8/8; T-347 25/25; T-350 19/19; T-352 22/22; no auto-reap/agents/powers; local contracts T-263 artifact | T-353-LEASE-R1.md/.json; T-353 evidence |\n"; p.write_text(s,encoding='utf-8')
p=L/'ISSUES.md'; s=p.read_text(encoding='utf-8')
if 'T-353 / T-346 slice 3' not in s:
    s=s.rstrip()+"\n\n## T-353 / T-346 slice 3 optional leases ("+TS+")\n- **PASS design + tested slice, lead review pending:** optional lease_owner/lease_generation/lease_until/heartbeat_at (omitted when absent); opt-in claim via TaskBoard.claim(lease_ttl, now) / task_protocol claim --lease-ttl; heartbeat only current owner+generation before expiry, expired not resurrected. Read-only expiry probe (`bin/task_lease.py probe`) lists expired and unleased legacy active claims; no auto-reap. Explicit lead/owner reap/requeue with exact generation guard + expired-only -> open, generation preserved, append-only `<board>.lease-audit.jsonl`; second reap impossible; strict audit. Controlled-clock tests 33/33; focused wrappers T-125/T-346/T-347/T-350/T-352/T-353 all ok; logs T-346 8/8, T-347 25/25, T-350 19/19, T-352 22/22. Local full contracts stops at unrelated T-263 artifact. No Task status/schema bump, no agents/LLM/network/new powers; audit append-after-board-commit crash gap documented; lease-aware dispatch wiring future. QF-hold unchanged.\n"; p.write_text(s,encoding='utf-8')
print('T-353 docs updated',TS)
