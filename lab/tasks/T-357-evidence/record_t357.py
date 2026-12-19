from pathlib import Path
import shutil, datetime
R=Path(r'C:\111\herness'); L=Path(r'C:\111\herness-lab'); TS=datetime.datetime.now().strftime('%d.%m.%Y ~%H:%M')
for n in ('T-357-INBOX-R1.md','T-357-INBOX-R1.json'): shutil.copy2(R/'lab/reports'/n,L/'reports'/n)
block=f"""
## T-357 / D-142 Unified Inbox R1 ({TS})

**PASS design + smallest tested slice; ui_impact=yes (4 screenshots); manual live CUA/lead review pending.** gtd.json `herness.gtd.r1` backward-compatible extension: items kind task|note, full raw + raw_messages parent_id, source quick_capture|chat|audit, why/links/linked_goal/linked_note; decisions note_refs; legacy T-340 items load as note/raw=text/quick_capture. GtdStore::split_message/append_split atomically records many atoms from one owner message, raw never lost (empty atoms fallback note with full raw); strict validation; no rewrite/delete. UI herness-ui-rs commit 67ffc3e: list kind/source labels, detail provenance/raw block/parent/why/links/note_refs. Contract docs/INBOX-R1.md §3 mandatory procedure: capture raw first; owner present → reply/listen, queue new messages; owner absent → dispatch ready tasks first, then triage Inbox in batches, explicit reasons, return to listening; no new powers/agents/LLM/network. Cargo 183 lib+17 bin; gtd 13 tests (9 T-340 + 4 T-357). No knowledge graph (T-356); atoms supplied by main agent, owner-presence automation/contract orchestration not implemented; manual live CUA pending. Report T-357-INBOX-R1.md/.json; evidence T-357. QF-hold unchanged.
"""
for fn in ['STATE.md','STATUS.md']:
 p=L/fn; s=p.read_text(encoding='utf-8')
 if '## T-357 / D-142 Unified Inbox R1' not in s:
  first,sep,rest=s.partition('\n'); p.write_text(first+'\n'+block+'\n'+rest,encoding='utf-8')
p=L/'AUDIT-LOG.md'; s=p.read_text(encoding='utf-8')
if 'T-357 / D-142 Unified Inbox R1' not in s:
 s=s.rstrip()+f"\n| {TS} | T-357 / D-142 Unified Inbox R1 | task\\|note atoms + raw/parent/source provenance + raw_messages + split_message no-loss fallback + UI labels/provenance + procedure contract | **PASS slice:** 183 lib+17 bin; gtd 13 (4 new); 4 screenshots; no KG/agents/LLM/network/new powers; live CUA pending | T-357-INBOX-R1.md/.json; T-357 evidence |\n"; p.write_text(s,encoding='utf-8')
p=L/'ISSUES.md'; s=p.read_text(encoding='utf-8')
if 'T-357 / D-142 Unified Inbox R1' not in s:
 s=s.rstrip()+"\n\n## T-357 / D-142 Unified Inbox R1 ("+TS+")\n- **PASS design + tested slice, lead/live UI review pending:** gtd.json herness.gtd.r1 backward-compatible fields kind task|note, raw full original message + raw_messages parent_id, source quick_capture|chat|audit, why/links/linked_goal/note; decisions note_refs; legacy T-340 items load as note/raw=text/quick_capture. GtdStore::split_message/append_split atomically records supplied atoms; empty atoms fallback full-raw note; strict validation/parent checks/no rewrite. UI herness-ui-rs 67ffc3e: [задача]/[знание] labels, source, raw block, parent id, why/links/linked goal/note, note_refs. Mandatory procedure docs/INBOX-R1.md §3: capture raw first; present → reply/listen/queue; absent → dispatch ready tasks first then triage Inbox batches; explicit reasons; listen again. Tests cargo 183 lib+17 bin; gtd 13 (9 T-340+4 T-357); 4 synthetic screenshots + fixture. Limitations: atoms supplied explicitly by main agent (no LLM/NL splitter); owner-presence detection/live chat orchestration is contract/main-agent duty, not automated; quick capture note only; no knowledge graph; no new powers/agents/network; manual live CUA pending. QF-hold unchanged.\n"; p.write_text(s,encoding='utf-8')
print('T-357 docs updated',TS)
