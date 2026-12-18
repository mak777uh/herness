import hashlib, json, shutil
from pathlib import Path
R=Path(r'C:\111\herness'); EV=R/'lab/tasks/T-348-evidence'; L=Path(r'C:\111\herness-lab')
h=lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
for n in ('T-348-SECCOMP-ALLOWLIST.md','T-348-SECCOMP-ALLOWLIST.json'):
    shutil.copy2(R/'lab/reports'/n,L/'reports'/n)
summary={
 'task':'T-348 F-AUD-1 P1 seccomp socket allowlist',
 'verdict':'PASS defensive tightening + BPF unit tests + Linux and guest probes; ready for lead review; no new powers/network/activation',
 'source_facts':{'before':'old program() blocklist only AF_INET/AF_INET6 DGRAM/RAW; all other families ALLOW','negative_control':'WSL old BPF: AF_NETLINK SOCK_RAW fd-ok, AF_ALG SOCK_SEQPACKET fd-ok, AF_VSOCK SOCK_STREAM fd-ok; AF_PACKET/AF_KEY EPERM; unknown EAFNOSUPPORT'},
 'fix':{'files':['core-rs/src/sandbox.rs','core-rs/src/main.rs'],'program':'15-instruction BPF allowlist: AF_UNIX any type ALLOW; AF_INET/6 SOCK_STREAM (mask 0xF incl CLOEXEC/NONBLOCK) ALLOW; else ERRNO|EACCES; non-socket ALLOW; foreign arch ENOSYS','new_probe':'probe_allowlist 16 checks; CLI hs-core sandbox-allowlist; guest /mode sandbox-allowlist','existing_probe':'probe() 5 strings untouched; sandbox-probe untouched; C-0141/C-0142 rc0','socketpair':'not filtered (pre-existing scope)'},
 'tests':{'cargo_test_wsl':'259 passed, 0 failed (+2 BPF interpreter tests)','wsl_probes':'16/16 da; existing sandbox-probe 5/5 same strings','guest_lts':'6.6.134-0-lts sandbox-allowlist 16/16 da','guest_own':'6.18.60 sandbox-allowlist 16/16 da','c0141':'rc0','c0142':'rc0','build_musl':'rc0'},
 'not_claimed':['no new powers','no network/active change','no loopmod/accept/policy change','existing probe strings/gates unchanged','socketpair/already-open descriptors outside slice','no universal syscall confinement claim'],
}
(EV/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
files=['summary.json','negative_before.py','negative-before.log','wsl-probes.log','guest-vmlinuz-lts.out.txt','guest-vmlinuz-lts.out.txt.err','guest-vmlinuz-own-hardened2.out.txt','guest-vmlinuz-own-hardened2.out.txt.err','guest-run-lts.log','guest-run-own.log','run_guest_probe.ps1','cargo-test-wsl.log','build-musl.log','build-wsl.log','check-C-0141.log','check-C-0142.log','run_gate_checks.py','make-initramfs.log','make-initramfs-restore.log','record_t348.py','finalize_t348.py','build-lab.log','run-lab.log']
ev=[{'kind':'test','ref':'T-348 PASS defensive seccomp allowlist: BPF unit tests 259 passed (+2), WSL 16/16, guest LTS 6.6.134 16/16 + own 6.18.60 16/16; old probe strings/C-0141/C-0142 unchanged; no powers/network','rc':0}]
for f in ['lab/reports/T-348-SECCOMP-ALLOWLIST.md','lab/reports/T-348-SECCOMP-ALLOWLIST.json','core-rs/src/sandbox.rs','core-rs/src/main.rs']:
    p=R/f; ev.append({'kind':'file','ref':f,'sha256':h(p)})
for f in files:
    p=EV/f
    if p.exists(): ev.append({'kind':'file','ref':str(p.relative_to(R)).replace('\\','/'),'sha256':h(p)})
Path(R/'lab/tasks/T-348-result.json').write_text(json.dumps({'verdict':'PASS','evidence':ev,'limitations':'Defensive socket(2) allowlist only: AF_UNIX any type, AF_INET/6 SOCK_STREAM only, all other families incl AF_PACKET/AF_NETLINK/AF_ALG/AF_VSOCK/AF_KEY/unknown get EACCES. Existing probe strings C-0141/C-0142 and sandbox-probe mode untouched; new probe_allowlist/CLI/guest mode added. socketpair and already-open descriptors remain outside this slice (pre-existing boundary); no universal syscall claim. WSL seccomp and guest QEMU kernels 6.6.134-0-lts and 6.18.60 probes all 16/16; Rust lib 259 passed; musl build rc0. No new powers/network/active; loopmod/accept/policy untouched. Lead review pending.'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('T-348 finalized')
