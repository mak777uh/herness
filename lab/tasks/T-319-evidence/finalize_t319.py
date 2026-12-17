from pathlib import Path
import json, shutil
R=Path(r'C:\111\herness'); L=Path(r'C:\111\herness-lab'); EV=R/'lab/tasks/T-319-evidence'
# copy final report & gap register
for n in ('T-319-ENFORCEMENT-REMEDIATION.md','T-319-ENFORCEMENT-REMEDIATION.json'):
    shutil.copy2(R/'lab/reports'/n,L/'reports'/n)
shutil.copy2(R/'lab/reports/T-319-ENFORCEMENT-REMEDIATION.json',R/'research/outputs/enforcement-active-remediation-t319.json')
shutil.copy2(R/'lab/reports/T-319-ENFORCEMENT-REMEDIATION.json',EV/'gap-register.json')
# clean misleading attempt-only files, keep registry failure/revert evidence
for n in ['reconcile_cards.py','reconcile_cards2.py','record_t319.py','fix_t319_pointers.py','card-head-check.log','card-list-check.log','card-read-check.log','card-search-check.log','policy-check.log','test_activation_guard_coverage.log','test_activation_guard.log','test_card_atoms.log','test_list_card_matrix.log','test_tool_card.log']:
    p=EV/n
    if p.exists(): p.unlink()
# docs corrections
new_state="""
## T-319 enforcement remediation (18.12.2026 ~01:35)

**PASS bounded assessment/blocker record; NO runtime/card/registry/behavior changes remain; all gaps OWNER DECISION/WAIVER REQUIRED; no operator waiver claimed.** Attempted card truth edits (read 8192/1MiB, search 500/4/1MiB/40 etc.) broke registry/parity checks because active read/list/search cards are owner-pinned in owner-signed admitted events (D-42). Cards fully reverted; `build_registry --check` and `check_policy_parity --check` pass again. No loopmod/W03 test edits; no new tests; no keys/active/network. Dispositions: read output 8192 vs card 8000; line_count/lines.max unused; read 64KiB vs 1MiB; search card zeros/100 vs runtime 500/4/1MiB/40; query256 unenforced; list/search output_bytes no cap (registry 8000/16000 vs card 8000/32000); wall/cpu/memory/fds declarative/no setrlimit; read >1MiB exceed test blocked W03 — all OWNER DECISION/WAIVER REQUIRED. QF-hold T-317 NO-GO; T-318 blocked. Report `T-319-ENFORCEMENT-REMEDIATION.md/.json`; evidence T-319.
"""
new_issue="""## T-319 enforcement remediation (18.12.2026 ~01:35)
- Bounded assessment/blocker record only: no runtime/card/registry/behavior change remains. Attempted card truth edits were reverted because active read/list/search cards are owner-pinned by owner-signed registry admission (build_registry/check_policy_parity fail on mismatch). All gaps recorded as OWNER DECISION/WAIVER REQUIRED: read output 8192 vs 8000, line_count/lines.max unused, 64KiB vs 1MiB; search card zeros/100 vs runtime 500/4/1MiB/40; query256 unenforced; list/search output_bytes (registry 8000/16000 vs card 8000/32000); wall/cpu/memory/fds declarative/no setrlimit; read >1MiB exceed test blocked W03. No code/active/network; QF-hold T-317 NO-GO; T-318 blocked.
"""
for fn in ['STATE.md','STATUS.md']:
    p=L/fn; s=p.read_text(encoding='utf-8')
    start=s.find('## T-319 enforcement remediation')
    if start>=0:
        nxt=s.find('\n## ',start+3); end=len(s) if nxt<0 else nxt
        s=s[:start]+new_state.strip()+'\n'+s[end:]
    else:
        first,sep,rest=s.partition('\n'); s=first+'\n'+new_state+'\n'+rest
    p.write_text(s,encoding='utf-8')
p=L/'ISSUES.md'; s=p.read_text(encoding='utf-8'); start=s.find('## T-319 enforcement remediation')
if start>=0:
    nxt=s.find('\n## ',start+3); end=len(s) if nxt<0 else nxt; s=s[:start]+new_issue+'\n'+s[end:]
p.write_text(s,encoding='utf-8')
p=L/'AUDIT-LOG.md'; lines=p.read_text(encoding='utf-8').splitlines(); out=[]
for line in lines:
    if line.startswith('| 18.12.2026 ~01:35 | T-319'):
        line='| 18.12.2026 ~01:35 | T-319 enforcement remediation after T-313 | active read/list/search cards vs runtime; registry owner-pinned hashes; W03 loopmod | **PASS bounded assessment/blocker:** card truth edits attempted then reverted (registry/parity mismatch); no runtime/card/registry/behavior change; all gaps owner decision/waiver required (read 8192/1MiB vs 8000/64KiB, line_count/lines.max, search 500/4/1MiB/40 vs 0/0/0/100, query256, output_bytes, OS limits); read >1MiB test blocked W03; no new tests/powers/active/network; QF-hold | T-319-ENFORCEMENT-REMEDIATION.md/.json; T-319 evidence |'
    out.append(line)
p.write_text('\n'.join(out)+'\n',encoding='utf-8')
p=L/'PROBLEMS.md'; lines=p.read_text(encoding='utf-8').splitlines(); out=[]
for line in lines:
    if line.startswith('| HP-40 |'):
        line='| HP-40 | T-319 remaining enforcement truth gaps: active cards owner-pinned; read 8192/1MiB vs 8000/64KiB, line_count/lines.max; search 0/0/0/100 vs 500/4/1MiB/40; query256; list/search output_bytes; wall/cpu/memory/fds declarative/no setrlimit; read >1MiB test blocked W03 | T-313/T-319 evidence; registry/parity fail on card edit; reverted pass | **open — OWNER DECISION/WAIVER REQUIRED**; no operator waiver; no runtime/card changes; QF-hold |'
    out.append(line)
p.write_text('\n'.join(out)+'\n',encoding='utf-8')
p=L/'QUESTIONS.md'; lines=p.read_text(encoding='utf-8').splitlines(); out=[]
for line in lines:
    if line.startswith('| Q-16 |'):
        line='| Q-16 | 18.12.2026 ~01:35 МСК | T-319 owner decisions/waivers: owner-signed re-admission of corrected read/search cards or waiver of card/runtime drift; list/search output_bytes 8000/16000/32000; wall/cpu/memory/fds OS enforcement or declarative waiver; authorize W03 successor/prereg for read >1MiB exceed test? | no runtime/card/loopmod change; no keys/new powers; QF-hold | — |'
    out.append(line)
p.write_text('\n'.join(out)+'\n',encoding='utf-8')
print('T-319 final docs/evidence updated')
