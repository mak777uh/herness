# T-165 — root readiness rebuild/deep after T-163/T-164/docs 2cbec0c

Root: `C:\Users\Admin\Documents\Qoder\2026-11-23\59e41fc7\herness` (C:\111\herness junction). Lock free; active_guard blocked=false; pending intake `T-20261215T173846-aa9b010f.json` preserved (sha256 same before/after); active GUI PID 28424 not touched; no active accept-run/warm --ask/qemu workers.

Baseline: `herness-cli --check --fast` rc=1 (no valid stamp); `--check --deep` rc=1: docs 6 missing, 3 content mismatches; room not ready.
Rebuild: `PYTHONPATH=runtime python bin/build_room.py --build` → «собрано»; first post-build WSL check transient `WSAETIMEDOUT`, retry `build_room --check` rc=0 (478 files/478 hashes; docs 246/246; matches manifest).
After: `herness-cli --check --fast` rc=0 (103 ms cached); `herness-cli --check --deep` rc=0; `lead_cycle.py --deep --json` root checks pass, only failure `ui-deploy` (UI HEAD 928b011 source newer than deployed exe 15:01:45 UTC — T-166 room-ui active; not touched), warning e2e old 4.8h.
Kernel-profile line pins fixed after T-164 prompt: main.rs CLONE_NEWNS/USER 1217/1218 → 1223/1224; lab/kernel_profile.json + docs/KERNEL-SWAP.md regenerated; probe --check PASS; tests/test_kernel_profile.py 6/6; W03 9/9.
Sealed R16/R17 and loopmod not changed; pointers gate 0 (lead fixed research links commit 2cbec0c; not touched).

Evidence: before-*.txt/json, build.txt, check-after-build.txt, after-fast.txt, after-deep.txt, lead-cycle-deep-final.json (wrong-lab baseline kept separately), summary.json.
