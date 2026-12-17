# T-276 — build_room --check made acc.img mtime move and invalidated fast readiness (fixed)

**Verdict: PASS.** Root cause found and reproduced deterministically on isolated temp fixtures; one-line minimal fix in bin/build_room.py. **No active root/GUI/intake/sealed/gates/owner-gated changes; no manual touch used by tests or fix.** Root currently remains ok after lead's earlier touch; this task did not modify active root.

## Root cause (RED, deterministic temp repro)

`bin/build_room.py` `check()` mounted the image with `mount -o loop` (read-write). Even though check only runs `find`/`sha256sum`, ext4 mount/unmount updates core-rs/acc.img mtime. The freshly written `runs/accept/room-check.ok` stamp was still strictly newer by only ~24–32 ms in the fixture (same displayed second; so the timestamp tie/coarse-clock symptom), but the real observed fast readiness failure is:

- `herness-cli --check --fast` (and `status_snapshot.py` which calls it) uses the Rust UI readiness cache data/room-check.json; its fingerprint includes core-rs/acc.img **size + mtime** (`herness-ui/src/room.rs` readiness_fingerprint/fast_readiness).
- Running `build_room --build`/`--check` after the cache was seeded changes `acc.img` mtime; `build_room --check` therefore invalidates that fingerprint even though `room-check.ok` is fresh (`--stamp-fresh` rc0). Fast returns `readiness: fast ... — валидного штампа нет (нужен --deep)`; `lead_cycle` falls back to `--deep`, which re-seeds the cache and reports OK. `status_snapshot` uses the same fast CLI. Manual touching only `room-check.ok` does not repair the Rust cache; the observed recovery came from the subsequent deep/lead-cycle path.
- T-175 already relies on `stamp_fresh` requiring stamp strictly newer than inputs; freshness itself was not weakened. The check being a write-side-effect is the defect.

### Deterministic before/after (isolated temp roots; installed CLI + temp HERNESS_UI_HOME; no active)

Repro script: `repro_t276.py`; raw result: `repro.json` (before uses `git show 38ebe3f4:bin/build_room.py`; after uses working-tree fixed `bin/build_room.py`). Each arm: tiny temp manifest/image build → CLI `--deep` rc0 (seeds cache) → CLI `--fast` rc0 → `build_room --check` ×3 → CLI `--fast` after each.

| arm | check rc (3×) | acc.img mtime changed? | stamp − image | `--stamp-fresh` rc (3×) | CLI `--fast` rc (3×) |
|---|---:|---|---:|---:|---:|
| **before** (38ebe3f4) | 0/0/0 | **True / True / True** | +29.0 / +24.3 / +31.8 ms | 0/0/0 | **1 / 1 / 1** (`валидного штампа нет`) |
| **after** (fixed) | 0/0/0 | **False / False / False** | +1.727 / +2.596 / +3.406 s | 0/0/0 | **0 / 0 / 0** |

Before: every check mutated acc.img mtime (baseline `img_mtime_ns` → different each time); stamp was still valid for `--stamp-fresh` but fast cache fingerprint was stale → root fast FAIL. After: acc.img mtime is byte/time identical to baseline across all three checks; stamp remains strictly newer; `--stamp-fresh` and CLI `--fast` pass every time with no manual touch. `stamp_fresh` was NOT relaxed (still strict `>`).

## Fix (minimal, one option in one file)

`bin/build_room.py` `check()`: `mount -o loop {image} /tmp/room` → **`mount -o loop,ro {image} /tmp/room`**, plus explanatory comment. Build still mounts read-write for staging as before. Verification is now truly read-only; repeated real checks no longer invalidate stamp/UI cache. Freshness semantics remain strict: newer README/docs/room.json/acc.img still invalidates; a failed check does not stamp; after rebuilding an image (`--build` changes acc.img) a deep check is legitimately still needed to refresh the UI readiness cache (expected freshness, not weakened).

## Tests (offline, temp only)

- tests/t276_stamp_ro_cases.py: **18/18** — fake WSL mount fixture; old rw behavior would touch image and fail; fixed check:
  - 3 repeated checks rc0; acc.img mtime unchanged each time; stamp strictly newer; `stamp_fresh()` true; check scripts all use `mount -o loop,ro`;
  - newer README invalidates freshness; next real check heals without manual touch; newer acc.img remains not fresh (strict `>` preserved); no stamp touch.
- Existing stamp tests remain green: `t182_stamp_cases.py` 8/8; `t175_speed_cases.py` 8/8.
- Full `tests/test_contracts.py`: **86/86** (new T-276 case added); `py_compile` rc0.
- Host evidence repro above: before flag false/true values and after success (repro.json, repro.log.txt, build_room.before.py, repro_t276.py).

## Scope / next

Changed: `bin/build_room.py` (mount option + comment), `tests/t276_stamp_ro_cases.py` (new), `tests/test_contracts.py` (case), evidence. No active/GUI/intake/root/keys/sealed/gates/owner-gated changes; no new agents. No live `build_room --build/--check` was run against the active root by T-276; root remains as lead left it (touch ok earlier). Evidence: lab/tasks/T-276-evidence/.
