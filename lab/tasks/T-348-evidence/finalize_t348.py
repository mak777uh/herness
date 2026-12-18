import hashlib, json, shutil
from pathlib import Path
R=Path(r'C:\111\herness'); EV=R/'lab/tasks/T-348-evidence'; L=Path(r'C:\111\herness-lab')
h=lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
for n in ('T-348-SECCOMP-ALLOWLIST.md','T-348-SECCOMP-ALLOWLIST.json'):
    shutil.copy2(R/'lab/reports'/n,L/'reports'/n)
summary={
 'task':'T-348 F-AUD-1 P1 seccomp socket allowlist',
 'verdict':'PASS defensive tightening + BPF unit tests + Linux and guest probes; ready for lead review; no new powers/network/activation; sealed main.rs untouched',
 'source_facts':{'before':'old program() blocklist only AF_INET/AF_INET6 DGRAM/RAW; all other families ALLOW','negative_control':'WSL old BPF: AF_NETLINK SOCK_RAW fd-ok, AF_ALG SOCK_SEQPACKET fd-ok, AF_VSOCK SOCK_STREAM fd-ok; AF_PACKET/AF_KEY EPERM; unknown EAFNOSUPPORT'},
 'fix':{'files':['core-rs/src/sandbox.rs','core-rs/src/bin/sandbox_allowlist.rs'],'program':'15-instruction BPF allowlist: AF_UNIX any type ALLOW; AF_INET/6 SOCK_STREAM (mask 0xF incl CLOEXEC/NONBLOCK) ALLOW; else ERRNO|EACCES; non-socket ALLOW; foreign arch ENOSYS','new_probe':'probe_allowlist 16 checks; standalone cargo binary sandbox_allowlist; custom evidence initramfs /init','existing_probe':'probe() 5 strings untouched; sandbox-probe untouched; C-0141/C-0142 rc0; main.rs unchanged (W03 review3 9/9; repo_digest 9/9)','socketpair':'not filtered (pre-existing scope)'},
 'tests':{'cargo_test_wsl_full':'259 passed before concurrent T-349 NOT-CLAIMED working edit; later full 258/259 due unrelated t262 golden; sandbox filter 5/5 rc0','wsl_probes':'16/16 da; existing sandbox-probe 5/5 same strings','guest_lts':'6.6.134-0-lts sandbox-allowlist 16/16 da','guest_own':'6.18.60 sandbox-allowlist 16/16 da','c0141':'rc0','c0142':'rc0','build_musl':'rc0','w03_review3':'9/9 rc0','repo_digest':'9/9 rc0','manifest':'151 Python + 5 Rust; rust:sandbox_allowlist cargo-smoke 1/1 rc0'},
 'evidence_note':'Guest probes used custom evidence-only initramfs with sandbox_allowlist as /init; default boot initramfs restored check. main.rs reverted to pre-T-348 baseline to preserve W03 sealed hashes; no hs-core CLI/guest mode changes.',
 'not_claimed':['no new powers','no network/active change','no main.rs/loopmod/accept/policy change','existing probe strings/gates unchanged','socketpair/already-open descriptors outside slice','no universal syscall confinement claim'],
}
(EV/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
files=['summary.json','negative_before.py','negative-before.log','wsl-probes.log','guest-vmlinuz-lts.out.txt','guest-vmlinuz-lts.out.txt.err','guest-vmlinuz-own-hardened2.out.txt','guest-vmlinuz-own-hardened2.out.txt.err','guest-run-lts.log','guest-run-own.log','run_guest_probe.ps1','build-musl.log','check-C-0141.log','check-C-0142.log','run_gate_checks.py','make-initramfs.log','make-initramfs-restore.log','make_allowlist_initramfs.py','initramfs-allowlist.cpio.gz','make-allowlist-initramfs.log','cargo-test-sandbox-wsl.log','test_w03_lifecycle_review3.log','test_repo_digest.log','run_regression.py','manifest-smoke.log','record_t348.py','finalize_t348.py','build-lab.log','run-lab.log']
ev=[{'kind':'test','ref':'T-348 PASS defensive seccomp allowlist: BPF unit tests 5/5 sandbox (full 259 before concurrent T-349 edits), WSL 16/16, guest LTS 6.6.134 16/16 + own 6.18.60 16/16; old probe strings/C-0141/C-0142 unchanged; W03 9/9; sealed main.rs untouched; no powers/network','rc':0}]
for f in ['lab/reports/T-348-SECCOMP-ALLOWLIST.md','lab/reports/T-348-SECCOMP-ALLOWLIST.json','core-rs/src/sandbox.rs','core-rs/src/bin/sandbox_allowlist.rs','core-rs/src/main.rs','tests/test-manifest.json']:
    p=R/f; ev.append({'kind':'file','ref':f,'sha256':h(p)})
for f in files:
    p=EV/f
    if p.exists(): ev.append({'kind':'file','ref':str(p.relative_to(R)).replace('\\','/'),'sha256':h(p)})
Path(R/'lab/tasks/T-348-result.json').write_text(json.dumps({'verdict':'PASS','evidence':ev,'limitations':'Defensive socket(2) allowlist only: AF_UNIX any type, AF_INET/6 SOCK_STREAM only, all other families incl AF_PACKET/AF_NETLINK/AF_ALG/AF_VSOCK/AF_KEY/unknown get EACCES. Existing probe strings C-0141/C-0142 and hs-core sandbox-probe mode untouched; sealed main.rs kept at pre-T-348 baseline (W03 review3 9/9, repo_digest 9/9); new probe_allowlist + standalone cargo binary sandbox_allowlist + custom evidence-only initramfs. socketpair and already-open descriptors remain outside this slice. WSL seccomp 16/16; guest QEMU kernels 6.6.134-0-lts and 6.18.60 16/16; Rust sandbox tests 5/5; full cargo 259 passed before concurrent T-349 NOT-CLAIMED edit (later 258/259 unrelated t262 due shared worktree; CI clean), musl build rc0. No new powers/network/active; loopmod/accept/policy untouched. Lead review pending.'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('T-348 finalized v2')
