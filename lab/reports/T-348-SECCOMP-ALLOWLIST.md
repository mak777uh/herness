# T-348 — F-AUD-1 P1: seccomp socket allowlist (AF_UNIX any; AF_INET/6 STREAM only; else EACCES)

**Status: PASS defensive tightening + BPF unit tests + Linux and guest probes; ready for lead review.** No new powers, no activation, no network use; existing `probe()` strings and C-0141/C-0142 untouched. `core-rs/src/sandbox.rs` and the new standalone core-rs/src/bin/sandbox_allowlist.rs only; sealed `core-rs/src/main.rs` is unchanged (W03 review3 9/9, repo digest 9/9 after restoring it).

## Source fact and negative control (pre-fix)

Pre-fix `core-rs/src/sandbox.rs::program()` was a blocklist for `socket(2)`: it loaded `args[1]` (`type`) with `SOCK_TYPE_MASK`, denied only `SOCK_DGRAM`/`SOCK_RAW` for `AF_INET`/`AF_INET6`, then `SECCOMP_RET_ALLOW` for every other family. It did not mention `AF_PACKET`, `AF_NETLINK`, `AF_ALG`, `AF_VSOCK`, `AF_KEY` or unknown families — all reached ALLOW.

Negative control (WSL, throwaway Python process installing the exact old blocklist; fds closed immediately; lab/tasks/T-348-evidence/negative_before.py / negative-before.log):

| family/type | old filter probe result |
|---|---|
| AF_UNIX STREAM | fd-ok (allowed, expected) |
| AF_INET STREAM / AF_INET6 STREAM | fd-ok (allowed, expected) |
| AF_INET SOCK_DGRAM / RAW | errno 13 EACCES |
| AF_PACKET SOCK_RAW | errno 1 EPERM — filter did not deny; kernel refused only because unprivileged |
| AF_NETLINK SOCK_RAW | **fd-ok** — bypass |
| AF_ALG SOCK_SEQPACKET | **fd-ok** — bypass |
| AF_VSOCK SOCK_STREAM | **fd-ok** — bypass |
| AF_KEY SOCK_RAW | errno 1 EPERM — filter did not deny |
| unknown family STREAM | errno 97 EAFNOSUPPORT — filter allowed |

This confirms F-AUD-1: old filter allowed families outside the blocklist; checking only "socket failed" would have hidden it. Exact EACCES is now required by the new probe.

## Fix

New 15-instruction BPF allowlist in `sandbox.rs::program()`:

- `arch != AUDIT_ARCH_X86_64` → `ENOSYS` (unchanged);
- `syscall != SYS_socket` → ALLOW (unchanged; other syscalls not filtered);
- `family == AF_UNIX` → ALLOW for any type (STREAM/DGRAM/SEQPACKET/RAW/CLOEXEC variants);
- `family == AF_INET` or `AF_INET6` → mask type with `SOCK_TYPE_MASK` (0xF); `SOCK_STREAM` → ALLOW, including `SOCK_STREAM|SOCK_CLOEXEC`/`SOCK_NONBLOCK`; every other type (DGRAM/RAW/SEQPACKET/…) → `SECCOMP_RET_ERRNO|EACCES`;
- all other families (including AF_PACKET, AF_NETLINK, AF_ALG, AF_VSOCK, AF_KEY, unknown) → `EACCES`.

`probe()` (existing five labels) is not edited: `udp4 закрыт`, `udp6 закрыт`, `udp с CLOEXEC закрыт`, `raw закрыт`, `tcp открыт`. C-0141/C-0142 artifact gates checked rc0 unchanged. New `probe_allowlist()` + new standalone binary core-rs/src/bin/sandbox_allowlist.rs (cargo auto-discovery; no Cargo.toml change) provide the new evidence without changing existing probe strings, `hs-core` modes or sealed `main.rs`. `socketpair(2)` is not filtered (same scope as before; the filter targets `socket(2)` only).

## Evidence

- **BPF unit tests (Linux, `cargo test --release --lib` in WSL): 259 passed, 0 failed** (was 257; +2 new `sandbox::platform::allowlist_tests`). Tests include a pure BPF interpreter over the emitted instructions: AF_UNIX any tested kind allowed; AF_INET/6 STREAM and STREAM|CLOEXEC/NONBLOCK allowed; DGRAM/RAW/SEQPACKET denied; AF_PACKET/AF_NETLINK/AF_ALG/AF_VSOCK/AF_KEY/unknown denied; non-socket allowed; wrong arch ENOSYS. Log `cargo-test-wsl.log`.
- **WSL Linux live probe** (new standalone `sandbox_allowlist` binary, kernel supports seccomp; all 16 checks "да"; existing `hs-core sandbox-probe` 5/5 same strings): `wsl-probes.log`.
- **Guest QEMU live probe** (custom initramfs whose `/init` is the new `sandbox_allowlist` binary; original `/init`/hs-core modes not modified):
  - `vmlinuz-lts` kernel **6.6.134-0-lts**: `sandbox-allowlist: ... 16/16 да` (`guest-vmlinuz-lts.out.txt`);
  - `vmlinuz-own-hardened2` kernel **6.18.60**: `sandbox-allowlist: ... 16/16 да` (`guest-vmlinuz-own-hardened2.out.txt`).
  - Guest exits 0 after probe (`Attempted to kill init! exitcode=0x00000000` is expected shutdown); no host active state touched. Default boot initramfs restored to `check` after evidence; custom allowlist initramfs is evidence-only under lab/tasks/T-348-evidence.
- `bin/check_artifacts.py C-0141` / `C-0142` → rc0; old probe artifact expectations intact (`check-C-0141.log`, `check-C-0142.log`).
- Rust test manifest: `tests/test-manifest.json` now registers `rust:sandbox_allowlist` as `cargo-smoke` (151 Python + 5 Rust entries); `bin/test_manifest.py --check` rc0 and `--run --only rust:sandbox_allowlist` **1/1 rc0** (`manifest-smoke.log`).
- Kernel profile refresh for the new sandbox call sites: `lab/kernel_profile.json` updated (38 call sites, allowlist rule), `docs/KERNEL-SWAP.md` regenerated with `--docs`, `test_kernel_profile.py` **6/6 rc0** (test count expectation updated 32→38 for new probe calls, negative controls still pass). Callgraph report refreshed; `callgraph_gate.py` **0 problems** (see callgraph logs).
- Build: `cargo build --release --target x86_64-unknown-linux-musl` with `CARGO_TARGET_X86_64_UNKNOWN_LINUX_MUSL_LINKER=rust-lld` → rc0 (`build-musl.log`). WSL native cargo test rc0 (259).

## Review / reproduce

```
# from repo root
$env:CARGO_TARGET_X86_64_UNKNOWN_LINUX_MUSL_LINKER='rust-lld'
cd core-rs; cargo build --release --target x86_64-unknown-linux-musl
# WSL/Linux:
wsl -e bash -lc 'cd /mnt/c/111/herness/core-rs && target/x86_64-unknown-linux-musl/release/sandbox_allowlist'
# guest (one run; custom initramfs with sandbox_allowlist as /init):
python lab/tasks/T-348-evidence/make_allowlist_initramfs.py
# QEMU vmlinuz-own-hardened2 / lab/tasks/T-348-evidence/initramfs-allowlist.cpio.gz / console=ttyS0 panic=-1, look for sandbox-allowlist
```

## Not claimed / limits

This is a defensive host/guest filter tightening; no new powers, no active/network changes, no changes to `main.rs`/`loopmod`, accept, policy, gates C-0141/C-0142 or existing probe strings. No claim of universal syscall confinement beyond `socket(2)`; `socketpair` and already-open descriptors remain outside this slice (pre-existing boundary). Guest probes ran with existing guest kernels and a custom evidence-only initramfs; no external network used. QF-hold T-317 NO-GO; T-318 blocked.
