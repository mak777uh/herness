# T-288 — EXTERNAL-USE-1 dev batch plan (pre-registered)

- Created: 2026-12-17T14:53:05.223587+00:00
- Frozen snapshot sha256: `e405fcde26c72827772edd551ff0cc81cf3d1031645255089bde6ad7ca06d823`
- Bank sha256: `50f7f4c43480a285c3124091cbdb01d5ea74ffd02e13308e0596ff689caff577`; history sha256: `e5c10f3714b3ed5c67ad612597262f5a10722868fd4bd89a4f82c7df23ee450e`; HEAD: `ac4bdfe3c0a5fc284f85e8dd88dd6f0ad4644cbc`
- Scope: **only dev U01..U06** (EXTERNAL-USE-1-D01..D06); holdout U07..U12 not selected; no tuning.
- Order: U01, U02, U03, U04, U05, U06 — one invocation, exactly six `/ask`, no retries/reruns.
- Temp stand: room_ui **8792**, warm **8797**, single-flight lock `C:/111/herness-lab/ops/harness.lock`, temp root `temp-e2e-<stamp>`. Active 8791/GUI 31092 untouched.
- Budget: max_steps 24 / timeout 420s per question; tools allowed list/read/search, write forbidden; shell not in tool set.
- Frozen docs: see `sources-snapshot.json`. Bank observed snapshot delta: `/mnt/docs/RECOVERY.md` changed by T-286 §11 after T-287; current HEAD `ac4bdfe3` snapshot is frozen for all six tasks.
- Preserve: raw result, per-question streams/journals/logs, telemetry, raw answers; no retries if failed/truncated — stop and report honestly.
- Evaluation/adjudication: **separate**; no acceptance/impact claim in T-288.

| id | type | provenance | expected files | missing expected |
|---|---|---|---|---|
| U01 | single | derived_replacement | /mnt/README.md | — |
| U02 | cross | verbatim_history | /mnt/docs/LAW-AND-CELLS.md, /mnt/docs/API-PROVIDER-LAW.md | — |
| U03 | missing | verbatim_history | /mnt/docs/PARTS-VECDHT-R3-R4.md, /mnt/parts/VecDHT/README.md | /mnt/parts/VecDHT/README.md |
| U04 | ambiguous | derived_replacement | /mnt/docs/RECOVERY.md, /mnt/docs/SELF-EXTENSION-MVP.md | — |
| U05 | single | derived_replacement | /mnt/docs/RECOVERY.md | — |
| U06 | cross | verbatim_history | /mnt/docs/UNION-LAYER.md, /mnt/docs/COMPATIBILITY-GAS.md | — |

## Preconditions

- lock absent, temp ports 8792/8797 free, only active 8791/GUI 31092 untouched
- python bin/active_guard.py --root C:/111/herness returns rc0
- T-287 bank hash 50f7f4c43480a285c3124091cbdb01d5ea74ffd02e13308e0596ff689caff577; history hash e5c10f3714b3ed5c67ad612597262f5a10722868fd4bd89a4f82c7df23ee450e
- frozen docs snapshot recorded; bank snapshot delta only RECOVERY.md (T-286 §11), current HEAD snapshot used for all six
- no other temp runner/lock; e2e-headless.ps1 syntax parse ok; questions-dev.json has exactly six dev prompts and no holdout

## Stop conditions

- lock present / temp port occupied / active guard blocked / snapshot or bank hash mismatch / runner aborts
- then do not rerun; save preconditions/partial logs, report honest stop
