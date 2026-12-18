from pathlib import Path
import shutil
R=Path(r'C:\111\herness'); L=Path(r'C:\111\herness-lab')
for n in ('T-348-SECCOMP-ALLOWLIST.md','T-348-SECCOMP-ALLOWLIST.json'):
    shutil.copy2(R/'lab/reports'/n,L/'reports'/n)
repls={
 'new probe_allowlist() 16 checks, new CLI `hs-core sandbox-allowlist` and guest mode `/mode=sandbox-allowlist`; existing probe() 5 strings and C-0141/C-0142 unchanged (artifact gates rc0).':'new probe_allowlist() 16 checks + new standalone sandbox_allowlist cargo binary + custom evidence initramfs; sealed main.rs untouched (W03 review3 9/9, repo_digest 9/9); existing probe() 5 strings and C-0141/C-0142 unchanged (artifact gates rc0).',
 'new probe/CLI/guest mode; WSL+guest (6.6 LTS, 6.18 own) 16/16; Rust 259 passed; existing probe strings/gates C-0141/C-0142 unchanged; no active/powers/network; loopmod/accept untouched; socketpair out of scope.':'new probe_allowlist + standalone binary + custom guest initramfs; WSL+guest (6.6 LTS, 6.18 own) 16/16; Rust 259 passed; existing probe strings/gates C-0141/C-0142 unchanged; main.rs restored/untouched (W03 9/9); no active/powers/network; loopmod/accept untouched; socketpair out of scope.',
}
for fn in ['STATE.md','STATUS.md','AUDIT-LOG.md','ISSUES.md']:
    p=L/fn; s=p.read_text(encoding='utf-8')
    for a,b in repls.items(): s=s.replace(a,b)
    p.write_text(s,encoding='utf-8')
print('T-348 doc correction done')
