from pathlib import Path
import json, shutil
R=Path(r'C:\111\herness'); L=Path(r'C:\111\herness-lab'); EV=R/'lab/tasks/T-309-evidence'
for n in ('T-309-HOST-ANCHOR-PREPOST-EVIDENCE.md','T-309-HOST-ANCHOR-PREPOST-EVIDENCE.json'):
    shutil.copy2(R/'lab/reports'/n, L/'reports'/n)
for fn in ['GOAL.md','ROADMAP.md','STATE.md','STATUS.md','ISSUES.md','PROBLEMS.md','QUESTIONS.md','AUDIT-LOG.md']:
    p=L/fn; s=p.read_text(encoding='utf-8')
    if fn in ('GOAL.md','ROADMAP.md','STATE.md','STATUS.md'):
        block="""
## T-309 evidence-root design/prereg (D-116, 17.12.2026 22:58)

**Design/prereg ONLY — no code/implementation/key handling/active changes.** D-116 owner answers: all Q0 lanes authorized; live baseline on current read-only read/list/search; S1 pilot after baseline; **S2 only after T-309 + separate owner-approved prereg**; S4 only pinned/snapshot now, live network later; owner key/custody to be discussed (OD-5), no key action; T-309 scope delegated: host-anchored journal + mandatory pre/post evidence design, HSJ3-compatible; T-302 facts baseline (HSJ3 CRC only, no host anchor/pre-post, HSJ4/action-cert not implemented). Design: host-owned append-only anchor ledger outside write closure + owner-signed Merkle checkpoints over exact HSJ3 prefix; additive `evidence ` HSJ3 Data payloads (`herness.evidence.v1`) with pre/post workspace digests and op pair; leaf/root domain-separated; no HSJ3 binary change; no HSJ4 switch; rollback/crash/tamper/TOCTOU typed refusals; NC-01..NC-10 planned; owner decisions D1–D8 open. Report `T-309-HOST-ANCHOR-PREPOST-EVIDENCE.md` + draft JSON; task-113 owner-approved prereg/implementation later; **S2 blocked**. No key generated/read; no active/network/write/shell/LLM.
"""
        if '## T-309 evidence-root design/prereg' not in s:
            first,sep,rest=s.partition('\n'); p.write_text(first+'\n'+block+'\n'+rest,encoding='utf-8')
    if fn=='PROBLEMS.md' and '| HP-34 |' not in s:
        s=s.rstrip()+"\n| HP-34 | T-309 host-anchor/pre-post design only: HSJ3 no host anchor/pre-post; owner key/custody/cadence and anchor path decisions open | T-302 facts; T-309 design | **design/prereg draft, not implemented**; S2 blocked until owner-approved prereg; no key/code/active; owner decisions D1–D8 |\n"; p.write_text(s,encoding='utf-8')
    if fn=='QUESTIONS.md' and '| Q-12 |' not in s:
        s=s.rstrip()+"\n| Q-12 | 17.12.2026 ~23:05 МСК | T-309 owner decisions D1–D8: anchor path/ACL, owner key/custody, checkpoint cadence, additive HSJ3 vs opt-in sidecar, retention/backup, owner signs at S2, revocation, separate implementation prereg? | D-116 delegated T-309 design only; no key handling until owner decides; S2 blocked | — |\n"; p.write_text(s,encoding='utf-8')
    if fn=='ISSUES.md' and 'T-309 evidence-root design' not in s:
        s=s.rstrip()+"\n\n## T-309 evidence-root design/prereg (17.12.2026 ~23:05)\n- Design-only deliverable: host-owned append-only anchor ledger + owner-signed Merkle checkpoints + pre/post evidence (`herness.evidence.v1`) on HSJ3-compatible additive Data payloads; threat model T1–T10; NC-01..NC-10; rollback/crash/TOCTOU/pending typed outcomes; owner decisions D1–D8 open. **Not implemented; no key handling; S2 blocked until separate owner-approved prereg.** No code/active/network/write/shell/LLM.\n"; p.write_text(s,encoding='utf-8')
    if fn=='AUDIT-LOG.md' and 'T-309 host-anchor/pre-post design' not in s:
        s=s.rstrip()+"\n| 17.12.2026 ~23:05 | T-309 evidence-root design/prereg (D-116) | HSJ3 CRC baseline, host anchor gap, pre/post hashes absent, T-302 facts, D-115 HSJ4 proposal | **PASS design-only:** host-anchored journal + owner-signed Merkle checkpoints + pre/post state evidence spec; threat model T1–T10; schema, HSJ3 compatibility, rollback/crash, NC-01..NC-10; no implementation/key/active/network; S2 blocked pending separate owner prereg | T-309-HOST-ANCHOR-PREPOST-EVIDENCE.md/.json; lab T-309 evidence |\n"; p.write_text(s,encoding='utf-8')
# queue task-113
p=L/'queue.json'; q=json.loads(p.read_text(encoding='utf-8'))
if not any(x.get('id')=='task-113' for x in q['items']):
    q['items'].append({'id':'task-113','title':'T-309 evidence-root follow-up: owner-approved prereg + separate implementation task (host anchor/pre-post, HSJ3-compatible; no code yet)','impact':5,'cost':'L','status':'pending','owner':'lead + herness-dev','why':'T-309 design done; S2 blocked until T-309 owner-approved prereg; owner decisions D1–D8; no key/active changes; queue only','tie':55})
q['updated']='2026-12-18T00:05:00+03:00'; p.write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('T-309 records updated')
