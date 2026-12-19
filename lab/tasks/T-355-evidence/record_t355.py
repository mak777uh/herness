from pathlib import Path
import shutil, datetime
R=Path(r'C:\111\herness'); L=Path(r'C:\111\herness-lab'); TS=datetime.datetime.now().strftime('%d.%m.%Y ~%H:%M')
for n in ('T-355-HISTORY-R1.md','T-355-HISTORY-R1.json'):
    shutil.copy2(R/'lab/reports'/n,L/'reports'/n)
block=f"""
## T-355 / D-142 unified goal/task history + quick comments + receipts ({TS})

**PASS design + smallest tested slice; ui_impact=yes evidence 7 screenshots + UI owner append proof; manual live CUA/lead review pending.** New `herness.history.r1` `taskhistory.json`: one append-only timeline per goal_id or task_id (legacy tq-* keys, board T-* ids, unexecuted high-level goals), kinds comment/action/revision/link/evidence with strict validation; receipts append-only per reader; unread comments computed; T-350/T-354 comments migrate preserving ids/tq keys/source=voice (explicit migrate --apply; old file untouched; UI archive readable). UI herness-ui-rs commit 7ad5975: inline history block + quick comment box at bottom of same inspector (tree/map/queue), task history via 💬, unread badges `• новое`/`! N`/`💬 total !unread`, owner mark-read button, legacy comments archive; owner writes owner/typed append-only. context pack unread comments FIRST + all task fields/history; task_loop requires acknowledged_comment_ids before non-error action (missing => comment-ack-required FAIL attempt), ack writes receipts. Tests t355 26/26; UI cargo 179 lib+17 bin; focused wrappers T-125/T-346/T-347/T-350/T-352/T-353/T-355 ok; screenshots 7 + UI append proof revision 7→8 on high-level g-root; no knowledge graph/inbox, no new agents/LLM/network/powers; local full contracts stops at unrelated T-263 artifact. Report T-355-HISTORY-R1.md/.json; evidence T-355. QF-hold unchanged.
"""
for fn in ['STATE.md','STATUS.md']:
    p=L/fn; s=p.read_text(encoding='utf-8')
    if '## T-355 / D-142 unified goal/task history' not in s:
        first,sep,rest=s.partition('\n'); p.write_text(first+'\n'+block+'\n'+rest,encoding='utf-8')
p=L/'AUDIT-LOG.md'; s=p.read_text(encoding='utf-8')
if 'T-355 / D-142 unified goal/task history' not in s:
    s=s.rstrip()+f"\n| {TS} | T-355 / D-142 unified goal/task history + quick comments | herness.history.r1 goal/task timeline, receipts/unread, legacy migration, unread-first context + ack gate; UI inline inspector box | **PASS slice:** t355 26/26; UI 179+17; 7 screenshots + append proof; focused wrappers ok; no KG/inbox/powers; live CUA pending | T-355-HISTORY-R1.md/.json; T-355 evidence |\n"; p.write_text(s,encoding='utf-8')
p=L/'ISSUES.md'; s=p.read_text(encoding='utf-8')
if 'T-355 / D-142 unified goal/task history' not in s:
    s=s.rstrip()+"\n\n## T-355 / D-142 unified goal/task history ("+TS+")\n- **PASS design + tested slice, lead/live UI review pending:** `herness.history.r1` taskhistory.json unified append-only timeline for any goal_id/task_id (high-level unexecuted goals, tq-* keys, board T-* ids; kinds comment/action/revision/link/evidence; strict validation; per-reader append-only receipts; unread comments computed). T-350/T-354 comments migrate explicitly preserving ids/tq keys/source=voice; old file untouched and shown as archive. UI herness-ui-rs 7ad5975: inline history + quick comment box at bottom of same inspector (tree/map/queue), task history via 💬, unread badges, Прочитать receipts, legacy archive. task_loop context unread_comments FIRST + all task fields/history; acknowledged_comment_ids required before any non-error action, missing -> comment-ack-required FAIL attempt; ack writes receipts. Tests t355 26/26, UI 179 lib+17 bin, focused wrappers T-125/T-346/T-347/T-350/T-352/T-353/T-355 ok; 7 screenshots, UI owner comment append proof rev 7→8 on g-root. No knowledge graph/inbox/agents/LLM/network/powers; Task schema/status/D-136/T-347 preserved; local full contracts stops at unrelated T-263 artifact; live manual CUA pending. QF-hold unchanged.\n"; p.write_text(s,encoding='utf-8')
print('T-355 docs updated',TS)
