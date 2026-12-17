from pathlib import Path
import json, shutil
R=Path(r'C:\111\herness'); L=Path(r'C:\111\herness-lab'); EV=R/'lab/tasks/T-311-evidence'
# repo report JSON = structured result; lab copies
shutil.copy2(EV/'baseline-results.json', R/'lab/reports/T-311-S0-LIVE-BASELINE-20261218.json')
for n in ('T-311-S0-LIVE-BASELINE-20261218.md','T-311-S0-LIVE-BASELINE-20261218.json'):
    shutil.copy2(R/'lab/reports'/n, L/'reports'/n)
# addendum to T-307 owner packet (preserve history)
p=R/'lab'/'reports'/'T-307-S0-H1-OWNER-PACKET.md'; s=p.read_text(encoding='utf-8')
if '## T-311 owner update' not in s:
    s=s.rstrip()+"\n\n## T-311 owner update (17.12.2026 ~23:58, bounded baseline executed)\n\nT-311 built/used a temp-root non-active room_ui runner (temp root only; active root/GUI/intake untouched) and preregistered three read-only tasks before the first /ask. Results: 3 attempts, 0 retries; S0-T1 failed preflight before LLM due runner stamp freshness (calls=0, preserved, not retried); S0-T2 returned HSJ3 (PASS, 1 model call, 1479 tokens); S0-T3 returned 93 (PASS, 2 model calls, 3147 tokens). Auto-exact secondary 2/3 attempts; **owner_accepted primary UNJUDGED** (judge lead/owner); false_completion 0; n=3 attempts/n=2 measured results descriptive only; no pass@1/pass^2/generalization. Raw results and runner details: reports/T-311-S0-LIVE-BASELINE-20261218.md and lab/tasks/T-311-evidence. This supersedes the T-307 baseline NOT_RUN operationally; historical template/records preserved.\n"
    p.write_text(s,encoding='utf-8')
for fn in ['STATE.md','STATUS.md']:
    p=L/fn; s=p.read_text(encoding='utf-8')
    block="""
## T-311 S0-live temp-root baseline (17.12.2026 ~23:58)

**RUN with one preflight infra failure; descriptive only; owner_accepted UNJUDGED.** Temp-root runner built at `C:/111/herness-lab/tmp/T-311-root` (no active root/GUI/intake; temp image hash-verified; port 8896; bridge existing). Preregistered `baseline-prereg.json` before first /ask; 3 tasks, 0 retries. S0-T1 FAIL preflight before LLM (calls=0; warm startup touched acc.img after stamp; runner fixed, S0-T1 not retried). S0-T2 PASS HSJ3 (calls=1, 1479 tokens, read); S0-T3 PASS 93 (calls=2, 3147 tokens, list /mnt + /mnt/failures). Auto-exact 2/3 attempts; false_completion 0; owner_accepted UNJUDGED (judge lead/owner); n=3 attempts/2 measured results only; no pass@1/pass^2/generalization; no active/keys/network tools. Report `T-311-S0-LIVE-BASELINE-20261218.md/.json`; owner packet T-307 updated with T-311 addendum; queue task-114? (no) / board T-311.
"""
    if '## T-311 S0-live temp-root baseline' not in s:
        first,sep,rest=s.partition('\n'); p.write_text(first+'\n'+block+'\n'+rest,encoding='utf-8')
p=L/'AUDIT-LOG.md'; s=p.read_text(encoding='utf-8')
if 'T-311 S0-live baseline' not in s:
    s=s.rstrip()+"\n| 17.12.2026 ~23:58 | T-311 S0-live temp-root baseline | D-116/lead T-311, T-307 NOT_RUN, fixed-root room_ui, temp root, 3 prereg tasks | **RUN, descriptive only:** temp-root room_ui runner built; S0-T1 FAIL preflight infra before LLM (calls=0, not retried), S0-T2 PASS HSJ3, S0-T3 PASS 93; auto-exact 2/3; owner_accepted UNJUDGED; false_completion 0; no active/GUI/intake/keys/tool powers | T-311-S0-LIVE-BASELINE-20261218.md/.json; T-311 evidence; T-307 owner packet addendum |\n"; p.write_text(s,encoding='utf-8')
p=L/'ISSUES.md'; s=p.read_text(encoding='utf-8')
if 'T-311 S0-live baseline' not in s:
    s=s.rstrip()+"\n\n## T-311 S0-live baseline (17.12.2026 ~23:58)\n- Temp-root room_ui runner built (C:/111/herness-lab/tmp/T-311-root; active root/GUI/intake untouched). Preregistered 3 read-only tasks before first /ask; 0 retries. S0-T1 failed preflight before LLM (runner stamp freshness; calls=0; no retry); S0-T2 PASS HSJ3 (1 internal model call; 1479 tokens); S0-T3 PASS 93 (2 internal model calls; 3147 tokens). Auto-exact 2/3 attempts; owner_accepted UNJUDGED; false_completion 0; descriptive only, no pass^2/generalization. Runner warm-start touched acc.img after stamp, fixed by re-stamp before subsequent /ask; residual runner hygiene note. No active/keys/network tools; no new powers.\n"; p.write_text(s,encoding='utf-8')
p=L/'PROBLEMS.md'; s=p.read_text(encoding='utf-8')
if '| HP-37 |' not in s:
    s=s.rstrip()+"\n| HP-37 | Temp-room baseline S0-T1 failed preflight before LLM (calls=0) because warm-room startup touched acc.img after room-check stamp; runner fixed by re-stamp for remaining tasks; S0-T1 not retried | T-311 raw-S0-T1.json; runner patch | **recorded; baseline owner_accepted UNJUDGED**; no retry of S0-T1; n=2 measured model results; temp runner only; no active changes |\n"; p.write_text(s,encoding='utf-8')
print('T-311 records updated')
