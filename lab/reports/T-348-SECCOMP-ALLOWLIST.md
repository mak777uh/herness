# T-348 — F-AUD-1 P1: seccomp socket allowlist (AF_UNIX any; AF_INET/6 STREAM only; else EACCES)

**Status: PASS defensive tightening + BPF unit tests + Linux and guest probes; ready for lead review.** No new powers, no activation, no network use; existing `probe()` strings and C-0141/C-0142 untouched. `core-rs/src/sandbox.rs` and `core-rs/src/main.rs` only.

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

`probe()` (existing five labels) is not edited: `udp4 закрыт`, `udp6 закрыт`, `udp с CLOEXEC закрыт`, `raw закрыт`, `tcp открыт`. C-0141/C-0142 artifact gates checked rc0 unchanged. New `probe_allowlist()` + new CLI mode `hs-core sandbox-allowlist` + guest `/mode` value `sandbox-allowlist` provide the new evidence without changing existing probe strings/modes. `socketpair(2)` is not filtered (same scope as before; the filter targets `socket(2)` only).

## Evidence

- **BPF unit tests (Linux, `cargo test --release --lib` in WSL): 259 passed, 0 failed** (was 257; +2 new `sandbox::platform::allowlist_tests`). Tests include a pure BPF interpreter over the emitted instructions: AF_UNIX any tested kind allowed; AF_INET/6 STREAM and STREAM|CLOEXEC/NONBLOCK allowed; DGRAM/RAW/SEQPACKET denied; AF_PACKET/AF_NETLINK/AF_ALG/AF_VSOCK/AF_KEY/unknown denied; non-socket allowed; wrong arch ENOSYS. Log `cargo-test-wsl.log`.
- **WSL Linux live probe** (`hs-core sandbox-allowlist`, kernel supports seccomp; all 16 checks "да"; `sandbox-probe` existing 5/5 same strings): `wsl-probes.log`.
- **Guest QEMU live probe** (new initramfs containing current binary, `HS_MODE=sandbox-allowlist`):
  - `vmlinuz-lts` kernel **6.6.134-0-lts**: `sandbox-allowlist: ... 16/16 да` (`guest-vmlinuz-lts.out.txt`);
  - `vmlinuz-own-hardened2` kernel **6.18.60**: `sandbox-allowlist: ... 16/16 да` (`guest-vmlinuz-own-hardened2.out.txt`).
  - Guest init exits 0 after probe (`Attempted to kill init! exitcode=0x00000000` is expected shutdown); no host active state touched. Initramfs restored to default `check` mode after evidence.
- `bin/check_artifacts.py C-0141` / `C-0142` → rc0; old probe artifact expectations intact (`check-C-0141.log`, `check-C-0142.log`).
- Build: `cargo build --release --target x86_64-unknown-linux-musl` with `CARGO_TARGET_X86_64_UNKNOWN_LINUX_MUSL_LINKER=rust-lld` → rc0 (`build-musl.log`). WSL native cargo test rc0 (259).

## Review / reproduce

```
# from repo root
$env:CARGO_TARGET_X86_64_UNKNOWN_LINUX_MUSL_LINKER='rust-lld'
cd core-rs; cargo build --release --target x86_64-unknown-linux-musl
# WSL/Linux:
wsl -e bash -lc 'cd /mnt/c/111/herness/core-rs && target/x86_64-unknown-linux-musl/release/hs-core sandbox-allowlist'
# guest (one run):
HS_MODE=sandbox-allowlist python bin/make_initramfs.py
# QEMU vmlinuz-own-hardened2 / initramfs.cpio.gz / console=ttyS0 panic=-1, look for sandbox-allowlist
```

## Not claimed / limits

This is a defensive host/guest filter tightening; no new powers, no active/network changes, no changes to `loopmod`, accept, policy, gates C-0141/C-0142 or existing probe strings. No claim of universal syscall confinement beyond `socket(2)`; `socketpair` and already-open descriptors remain outside this slice (pre-existing boundary). Guest probes ran with the existing guest kernel/initramfs workflow; no external network used. QF-hold T-317 NO-GO; T-318 blocked.
