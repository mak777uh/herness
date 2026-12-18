from pathlib import Path
import shutil, datetime
R=Path(r'C:\111\herness'); L=Path(r'C:\111\herness-lab'); TS=datetime.datetime.now().strftime('%d.%m.%Y ~%H:%M')
for n in ('T-348-SECCOMP-ALLOWLIST.md','T-348-SECCOMP-ALLOWLIST.json'):
    shutil.copy2(R/'lab/reports'/n,L/'reports'/n)
block=f"""
## T-348 F-AUD-1 seccomp socket allowlist ({TS})

**PASS defensive tightening + BPF tests + Linux/guest probes; ready for lead review.** Source confirmed old blocklist allowed AF_NETLINK/AF_ALG/AF_VSOCK and did not EACCES AF_PACKET/AF_KEY/unknown. New 15-instruction allowlist: AF_UNIX any type; AF_INET/6 SOCK_STREAM only (mask 0xF incl flags); else SECCOMP_RET_ERRNO|EACCES; non-socket ALLOW; foreign arch ENOSYS. New probe_allowlist() 16 checks, new CLI `hs-core sandbox-allowlist` and guest mode `/mode=sandbox-allowlist`; existing probe() 5 strings and C-0141/C-0142 unchanged (artifact gates rc0). Evidence: WSL seccomp 16/16; guest QEMU vmlinuz-lts 6.6.134-0-lts 16/16 and vmlinuz-own-hardened2 6.18.60 16/16; Rust lib 259 passed (+2 BPF interpreter tests), musl build rc0. No new powers/network/active; loopmod/accept/policy untouched; socketpair out of slice. Report T-348-SECCOMP-ALLOWLIST.md/.json; evidence T-348. QF-hold unchanged.
"""
for fn in ['STATE.md','STATUS.md']:
    p=L/fn; s=p.read_text(encoding='utf-8')
    if '## T-348 F-AUD-1' not in s:
        first,sep,rest=s.partition('\n'); p.write_text(first+'\n'+block+'\n'+rest,encoding='utf-8')
p=L/'AUDIT-LOG.md'; s=p.read_text(encoding='utf-8')
if 'T-348 F-AUD-1' not in s:
    s=s.rstrip()+f"\n| {TS} | T-348 F-AUD-1 seccomp AF_PACKET/allowlist | old blocklist AF_NETLINK/ALG/VSOCK fd-ok; negative control; allowlist AF_UNIX any/AF_INET6 STREAM only/EACCES | **PASS defensive tightening:** BPF 259 Rust tests (+2), WSL 16/16, guest LTS 6.6 16/16 + own 6.18.60 16/16; old probe strings/C-0141/C-0142 unchanged; no powers/network | T-348-SECCOMP-ALLOWLIST.md/.json; T-348 evidence |\n"; p.write_text(s,encoding='utf-8')
p=L/'ISSUES.md'; s=p.read_text(encoding='utf-8')
if 'F-AUD-1' not in s or 'T-348' not in s:
    s=s.rstrip()+"\n\n## F-AUD-1 T-348 seccomp allowlist ("+TS+")\n- **FIXED-VERIFY (lead review pending):** old blocklist allowed AF_NETLINK/AF_ALG/AF_VSOCK (negative control). New BPF allowlist AF_UNIX any type, AF_INET/6 SOCK_STREAM only, else EACCES; new probe/CLI/guest mode; WSL+guest (6.6 LTS, 6.18 own) 16/16; Rust 259 passed; existing probe strings/gates C-0141/C-0142 unchanged; no active/powers/network; loopmod/accept untouched; socketpair out of scope. Report T-348-SECCOMP-ALLOWLIST.md/.json.\n"; p.write_text(s,encoding='utf-8')
print('T-348 docs updated',TS)
