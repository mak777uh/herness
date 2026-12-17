from pathlib import Path
import json, shutil
R=Path(r'C:\111\herness'); L=Path(r'C:\111\herness-lab'); EV=R/'lab/tasks/T-313-evidence'
for n in ('T-313-ACTIVE-ENFORCEMENT-COVERAGE.md','T-313-ACTIVE-ENFORCEMENT-COVERAGE.json'):
    shutil.copy2(R/'lab/reports'/n,L/'reports'/n)
for fn in ['STATE.md','STATUS.md']:
    p=L/fn; s=p.read_text(encoding='utf-8')
    block="""
## T-313 active enforcement coverage (18.12.2026 ~01:15)

**PASS evidence/classification + existing tests; no implementation/new powers/activation.** Active read/list/search + net special path covered by 51 machine rows in `research/outputs/enforcement-active-coverage.json`: ENFORCED_RUNTIME 28, ENFORCED_BY_OS 1 (read openat2 path), OBSERVED_ONLY 0, DECLARATIVE_ONLY 18, NOT_IMPLEMENTED 4. Confirmed: read READ_OUTPUT 8192 (card 8000 mismatch) and MAX_FILE 1MiB; list LIST_LIMIT 100; search MAX_FILES 500/MAX_DEPTH 4/MAX_FILE 1MiB/MAX_MATCHES 40; path/symlink closure. Gaps: read line_count/lines.max and 64KiB max_bytes_read not enforced; read >1MiB dedicated test absent; list/search output_bytes, search query max 256, wall/cpu/memory/max_open_fds/max_processes declarative or missing; search card 0/100 values vs runtime 500/4/1MiB/40; no setrlimit; net special path not active/granted by default, registry special bypass but authority/policy still require net; no net card/timeouts/live test. Tests: cargo lib 257 passed 0 failed; test_enforcement_matrix 10/10, test_list_card_matrix 10/10, test_list_contract 8/8, test_path_matrix 72/72+6/6, test_enforceability_r1 6/6. No code/active/network; QF-hold T-317 NO-GO remains; T-318 blocked. Report `T-313-ACTIVE-ENFORCEMENT-COVERAGE.md/.json`.
"""
    if '## T-313 active enforcement coverage' not in s:
        first,sep,rest=s.partition('\n'); p.write_text(first+'\n'+block+'\n'+rest,encoding='utf-8')
p=L/'AUDIT-LOG.md'; s=p.read_text(encoding='utf-8')
if 'T-313 active enforcement coverage' not in s:
    s=s.rstrip()+"\n| 18.12.2026 ~01:15 | T-313 active enforcement coverage | T-302 facts, cards read/list/search, loopmod caps, net special path | **PASS evidence/tests:** 51 rows ENFORCED_RUNTIME28/ENFORCED_BY_OS1/OBSERVED_ONLY0/DECLARATIVE_ONLY18/NOT_IMPLEMENTED4; cargo lib 257 passed; matrix/list/path tests pass; gaps card/runtime mismatches (read line_count/lines.max/64KiB; search 0/100 vs 500/4/1MiB/40; query256; output_bytes; limits); net special not active/granted, no live test; no code/active/network | T-313-ACTIVE-ENFORCEMENT-COVERAGE.md/.json; research/outputs/enforcement-active-coverage.json; T-313 evidence |\n"; p.write_text(s,encoding='utf-8')
p=L/'ISSUES.md'; s=p.read_text(encoding='utf-8')
if 'T-313 active enforcement coverage' not in s:
    s=s.rstrip()+"\n\n## T-313 active enforcement coverage (18.12.2026 ~01:15)\n- 51 limit rows classified; ENFORCED_RUNTIME28, ENFORCED_BY_OS1, OBSERVED_ONLY0, DECLARATIVE_ONLY18, NOT_IMPLEMENTED4. Confirmed read READ_OUTPUT=8192/MAX_FILE=1MiB; list LIST_LIMIT=100; search MAX_FILES=500/MAX_DEPTH=4/MAX_FILE=1MiB/MAX_MATCHES=40; path/symlink tests pass. Gaps: read line_count/lines.max/64KiB max_bytes_read not enforced; read >1MiB exceed test absent; list/search output_bytes, search query max256, wall/cpu/memory/max_open_fds declarative/missing; search card values 0/100 conflict with runtime 500/4/1MiB/40; no setrlimit; net special path not active/granted by default (registry special bypass, authority/policy gates), no net card/timeouts/live test. No code/active/network; QF-hold stays.\n"; p.write_text(s,encoding='utf-8')
p=L/'PROBLEMS.md'; s=p.read_text(encoding='utf-8')
if '| HP-39 |' not in s:
    s=s.rstrip()+"\n| HP-39 | Active enforcement card/runtime mismatches: read line_count/lines.max & 64KiB max_bytes_read not enforced; search card max_files/max_depth/max_bytes_read/matches.max 0/0/0/100 vs runtime 500/4/1MiB/40; output_bytes/query256/timeouts/cpu/memory/fds declarative/missing | T-313 51-row matrix + cargo/tests | **recorded; not fixed**; no new activation; fix/waiver owner decision; T-318 blocked; no new audits before measured exchange |\n"; p.write_text(s,encoding='utf-8')
p=L/'QUESTIONS.md'; s=p.read_text(encoding='utf-8')
if '| Q-15 |' not in s:
    s=s.rstrip()+"\n| Q-15 | 18.12.2026 ~01:15 МСК | T-313 gaps: fix card/runtime limits or recorded waiver? read line_count/200-line/64KiB; search card 0/100 vs 500/4/1MiB/40; query256; output_bytes; wall/cpu/memory/fds; no setrlimit; net special no card? | no code/active in T-313; QF-hold T-317 NO-GO; T-318 blocked | — |\n"; p.write_text(s,encoding='utf-8')
print('T-313 records updated')
