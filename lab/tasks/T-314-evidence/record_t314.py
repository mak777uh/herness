from pathlib import Path
import json, shutil
R=Path(r'C:\111\herness'); L=Path(r'C:\111\herness-lab'); EV=R/'lab/tasks/T-314-evidence'
for n in ('T-314-EVIDENCE-COMPLETENESS-ATOMIC-LEDGER.md','T-314-EVIDENCE-COMPLETENESS-ATOMIC-LEDGER.json'):
    shutil.copy2(R/'lab/reports'/n,L/'reports'/n)
for fn in ['STATE.md','STATUS.md']:
    p=L/fn; s=p.read_text(encoding='utf-8')
    block="""
## T-314 evidence completeness + atomic Ledger/Artifact (18.12.2026 ~00:20, design only)

**PASS design addendum ONLY — no implementation/code/keys/active/GUI/network/write/shell/LLM.** T-309 retained (HSJ3 unchanged; host anchor/pre-post not implemented). Adds: digest vs chain/Merkle vs signature vs independent verifier distinctions; completeness relative to expected effect/artifact set; missing/duplicate/replay/fork; protocol `PREPARE→CREATE ARTIFACT→VERIFY DIGEST→RECORD EFFECTS→HOST ANCHOR→COMMIT→UPDATE PROJECTION`; crash windows artifact↔commit/projection; anchor holder/threat model; **L1 local host-controlled anchor → L2 owner-signed checkpoint → L3 external independent witness** (never call L1 third; no owner key required for small reversible scratch at L1); orphan artifact not accepted; projection only from committed; D-118/T-312 egress metadata compatibility; T-309 D1–D8 open + D9–D15 (level/witness/privacy/GC/verifier/S2 prereg) open; NC-11…NC-23 future. Report `T-314-EVIDENCE-COMPLETENESS-ATOMIC-LEDGER.md/.json`. Next: owner/lead review; merge into separate implementation prereg later (T-318 QO after T-317 QF); no new audit/capability from T-314.
"""
    if '## T-314 evidence completeness' not in s:
        first,sep,rest=s.partition('\n'); p.write_text(first+'\n'+block+'\n'+rest,encoding='utf-8')
p=L/'AUDIT-LOG.md'; s=p.read_text(encoding='utf-8')
if 'T-314 evidence completeness' not in s:
    s=s.rstrip()+"\n| 18.12.2026 ~00:20 | T-314 evidence completeness + atomic Ledger/Artifact addendum | T-309 design, D-118/T-312 egress, D-119 living organism, T-311 baseline | **PASS design-only:** digest/chain/signature/verifier distinctions; completeness expected set; missing/duplicate/replay/fork; PREPARE→ARTIFACT→VERIFY→EFFECTS→ANCHOR→COMMIT→PROJECTION; crash windows/orphans; anchor holder/threat model; L1→L2→L3 assurance (not third); D1–D8 retained + D9–D15 open; NC-11..23; D-118 metadata; no implementation/key/active | T-314-EVIDENCE-COMPLETENESS-ATOMIC-LEDGER.md/.json |\n"; p.write_text(s,encoding='utf-8')
p=L/'ISSUES.md'; s=p.read_text(encoding='utf-8')
if 'T-314 evidence/atomicity design' not in s:
    s=s.rstrip()+"\n\n## T-314 evidence/atomicity design (18.12.2026 ~00:20)\n- Design addendum only: T-309 retained; completeness relative to expected effects/artifacts; missing/duplicate/replay/fork; atomic Ledger+Artifact protocol PREPARE→CREATE ARTIFACT→VERIFY DIGEST→RECORD EFFECTS→HOST ANCHOR→COMMIT→UPDATE PROJECTION; orphan artifact not accepted; projection only committed events; crash windows; L1 host anchor/L2 owner-signed/L3 external witness distinctions; D-118 egress metadata; D9–D15 open. No implementation/keys/active/capability; T-318 QO after T-317 QF.\n"; p.write_text(s,encoding='utf-8')
p=L/'PROBLEMS.md'; s=p.read_text(encoding='utf-8')
if '| HP-38 |' not in s:
    s=s.rstrip()+"\n| HP-38 | T-314 evidence completeness/atomicity unresolved implementation: no host anchor/artifact commit protocol; L1/L2/L3 custody/witness/privacy decisions open | T-314 design addendum; T-309 facts | **design-only, not implemented**; D9–D15 owner decisions open; no owner key for small scratch at L1; T-318 QO blocked by T-317; no capability/active |\n"; p.write_text(s,encoding='utf-8')
p=L/'QUESTIONS.md'; s=p.read_text(encoding='utf-8')
if '| Q-14 |' not in s:
    s=s.rstrip()+"\n| Q-14 | 18.12.2026 ~00:20 МСК | T-314 D9–D15: default level L1 for reusable scratch; when L2 owner-signed required; external witness choice/cost/privacy; verifier independence; orphan GC/retention; evidence/model-artifact classification; host anchor acceptable for limited S2 prereg? | design-only; no keys/active; owner decides later; #32 custody still open | — |\n"; p.write_text(s,encoding='utf-8')
# queue follow-up (if absent)
p=L/'queue.json'; q=json.loads(p.read_text(encoding='utf-8'))
if not any(x.get('id')=='task-115' for x in q['items']):
    q['items'].append({'id':'task-115','title':'T-314/T-309 evidence completeness + atomic Ledger/Artifact owner-approved implementation prereg (after owner decisions D1–D15; no code yet)','impact':5,'cost':'L','status':'pending','owner':'lead + herness-dev','why':'T-314 design-only; T-309 retained; QO T-318 blocked by T-317 QF; no keys/active/capability','tie':50})
q['updated']='2026-12-18T00:20:00+03:00'; p.write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('T-314 records updated')
