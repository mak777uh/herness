# T-292 — EXTERNAL-USE-1 holdout batch plan (pre-registered)

- Created: 2026-12-17T15:48:17.333693+00:00
- HEAD: `caa8fdd8ad63dfd0e76db826034b351256f87a74` (includes T-290/T-291 BUG-024 host finalization fix)
- Bank sha256: `50f7f4c43480a285c3124091cbdb01d5ea74ffd02e13308e0596ff689caff577`; history sha256: `e5c10f3714b3ed5c67ad612597262f5a10722868fd4bd89a4f82c7df23ee450e`
- Holdout frozen snapshot sha256: `eb230f88e79ca423bd1d00512a779022d85bb8de6340a8068aab5ff7fa7eb3f4`
- T-288 frozen snapshot reference: `e405fcde26c72827772edd551ff0cc81cf3d1031645255089bde6ad7ca06d823`; overlapping files match=True
- Scope: **ONLY holdout U07..U12** (EXTERNAL-USE-1-D07..D12); dev U01..U06 not selected, not rerun; no scoring/tuning.
- Order: U07, U08, U09, U10, U11, U12 — one invocation, exactly six `/ask`, no retries/reruns.
- Temp stand: room_ui **8792**, warm **8797**, single-flight lock `C:/111/herness-lab/ops/harness.lock`, temp root `temp-e2e-<stamp>`. Active 8791 PID 9624/GUI 31092 untouched.
- Budget: max_steps 24 / timeout 420s per question; tools allowed list/read/search, write forbidden; shell not in tool set.
- Frozen docs: see `sources-snapshot.json`. Overlapping files equal T-288 frozen hashes; additional `/mnt/STATUS.md` and `/mnt/NOT-CLAIMED.md` match T-287 bank; only documented RECOVERY T-286 §11 delta remains.
- Preserve raw result/stream/journal/telemetry/answers per question; no retries if failed/truncated — stop and report honestly.
- Evaluation/adjudication: **separate**; no acceptance/scoring/impact claim in T-292.

| id | type | provenance | expected files | missing expected |
|---|---|---|---|---|
| U07 | single | derived_replacement | /mnt/docs/PARTS-VECDHT-R3-R4.md | — |
| U08 | cross | derived_replacement | /mnt/README.md, /mnt/STATUS.md, /mnt/docs/RECOVERY.md | — |
| U09 | missing | derived_replacement | /mnt/lab/ISSUES.md, /mnt/lab/tasks/board.json, /mnt/README.md, /mnt/STATUS.md | /mnt/lab/ISSUES.md, /mnt/lab/tasks/board.json |
| U10 | ambiguous | derived_replacement | /mnt/docs/LAW-AND-CELLS.md, /mnt/docs/API-PROVIDER-LAW.md | — |
| U11 | single | derived_replacement | /mnt/docs/SELF-EXTENSION-MVP.md | — |
| U12 | cross | derived_replacement | /mnt/README.md, /mnt/STATUS.md, /mnt/NOT-CLAIMED.md | — |

## Preconditions

- lock absent, temp ports 8792/8797 free, active 8791 PID 9624 + GUI 31092 + warm 26260/qemu 9900 untouched
- python bin/active_guard.py --root C:/111/herness returns rc0
- bank sha256 50f7f4c43480a285c3124091cbdb01d5ea74ffd02e13308e0596ff689caff577; history sha256 e5c10f3714b3ed5c67ad612597262f5a10722868fd4bd89a4f82c7df23ee450e
- holdout snapshot equals T-288 frozen snapshot for all overlapping files; additional STATUS/NOT-CLAIMED match T-287 bank; only documented RECOVERY delta
- HEAD caa8fdd8 with T-290/T-291 BUG-024 host fix; questions-holdout.json has exactly six holdout prompts and no dev prompts

## Stop conditions

- lock present / temp port occupied / active guard blocked / snapshot or bank hash mismatch / runner aborts
- then do not rerun; save preconditions/partial logs, report honest stop
