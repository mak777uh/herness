from pathlib import Path
import shutil, datetime
R=Path(r'C:\111\herness'); L=Path(r'C:\111\herness-lab'); TS=datetime.datetime.now().strftime('%d.%m.%Y ~%H:%M')
for n in ('T-360-KNOWLEDGE-REFS-R1.md','T-360-KNOWLEDGE-REFS-R1.json'): shutil.copy2(R/'lab/reports'/n,L/'reports'/n)
block=f"""
## T-360 / D-143 task↔knowledge refs (provisional prerequisite) ({TS})

**PASS design + smallest tested reference-side slice; ui_impact=yes (4 screenshots + owner action proof); manual live CUA/lead pending.** T-356 knowledge base still open: provisional read contract `knowledge.json` notes + separate append-only `knowledgerefs.json` explicit links/backlinks (not full T-356 schema/writer/graph; after T-356 schema-first same writer becomes canonical). Explicit refs authoritative; deterministic auto matches are separate suggestions with match_reason and states suggested|confirmed|rejected (state history append-only; reject suppresses; confirm appends explicit link+state); context pack `knowledge_refs` explicit only + `knowledge_suggestions` optional hints. Inspector «Справочники по теме» for goal/task (tree/map/queue): source labels explicit/backlink/suggestion, reason, title/id/summary/link; owner path confirm/reject/attach any catalog note; backlinks via central link/note refs. UI herness-ui-rs commit 3c943c7 (app.rs hunks also in concurrent T-361 1112531), exe c6ec16…; Python 26/26; UI 193 lib+18 bin; Rust 4; T-350/T-355 ok; 4 screenshots + UI confirm/attach proof. No new powers/agents/LLM/network; no Task/goal changes; T-361 untouched; QF unchanged.
"""
for fn in ['STATE.md','STATUS.md']:
 p=L/fn; s=p.read_text(encoding='utf-8')
 if '## T-360 / D-143 task↔knowledge refs' not in s:
  first,sep,rest=s.partition('\n'); p.write_text(first+'\n'+block+'\n'+rest,encoding='utf-8')
p=L/'AUDIT-LOG.md'; s=p.read_text(encoding='utf-8')
if 'T-360 / D-143 task↔knowledge refs' not in s:
 s=s.rstrip()+f"\n| {TS} | T-360 / D-143 task↔knowledge refs | provisional read boundary + knowledgerefs.json explicit links/backlinks + deterministic suggestions states suggested/confirmed/rejected + context explicit refs vs optional hints + inspector owner path | **PASS slice:** Python 26/26; UI 193 lib+18 bin; Rust 4; 4 screenshots + proof; T-356 dependency open; no graph/new powers; live CUA pending | T-360-KNOWLEDGE-REFS-R1.md/.json; T-360 evidence |\n"; p.write_text(s,encoding='utf-8')
p=L/'ISSUES.md'; s=p.read_text(encoding='utf-8')
if 'T-360 / D-143 task↔knowledge refs' not in s:
 s=s.rstrip()+"\n\n## T-360 / D-143 task↔knowledge refs ("+TS+")\n- **PASS design + tested provisional slice, lead/live UI review pending; T-356 dependency open:** minimal read contract knowledge.json notes (id/title/summary/tags/aliases/topic_tags/link/task_refs/goal_refs; unknown fields tolerated) + separate append-only knowledgerefs.json explicit links/backlinks (many-to-many, unique, reasons, missing-note kept); no full T-356 writer/schema/graph/tree; after T-356 schema-first same writer must become canonical. Explicit refs/note_ref authoritative; deterministic tag/alias matches are suggestions with source=suggestion, match_reason, states suggested|confirmed|rejected (state history append-only; reject suppresses; confirm appends explicit link+state); context pack knowledge_refs explicit only + knowledge_suggestions optional hints. UI herness-ui-rs 3c943c7: inspector «Справочники по теме» for goal/task in tree/map/queue with source labels/reason/title/id/summary/link, confirm/reject suggestions, owner attach list; two-way backlinks via central link/note refs. Tests Python 26/26; UI 193 lib+18 bin; Rust 4; 4 synthetic screenshots + UI owner confirm/attach proof; T-350/T-355 ok; T-361 untouched. Limits: no T-356 full schema/graph/UI; synthetic fixture; manual live CUA pending; no new powers/agents/LLM/network; no Task/goal schema changes; local full test_contracts stops at unrelated T-263. QF unchanged.\n"; p.write_text(s,encoding='utf-8')
print('T-360 docs updated',TS)
