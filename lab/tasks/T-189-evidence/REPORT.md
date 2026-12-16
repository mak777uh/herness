# T-189 — host round 3: in-process stream start (pre-ask)

**Candidate (one):** write the two stream-start JSONL lines (`run_start`, `phase thinking`) in-process in `core-rs/accept-run.ps1` via `WriteAllLines` (respect HERNESS_STREAM_FILE), instead of spawning `stream_base.py start`. Same contract; first_feedback measured after; no accept/gates/sealed/room changes.

**Tests:** `tests/t189_stream_start_cases.py` 3/3 (no Python start subprocess, WriteAllLines markers, stream_base start contract); test_contracts T-189 case; t188 15/15; py_compile.

**Same 4 rough cases temp 8792/8797+lock, before → after:** 4/4 PASS calls=1 both; seconds 4.2/4.1/3.5/4.8 → **3.5/3.2/3.5/3.6** (1/4 → 4/4 ≤4s); stream_start 153.5→40.5ms median (−113ms); first_feedback 143→31.5ms (−111.5ms); pre+post 942.5→767.5ms (−175ms); enq ~536→511 (noise); room ~200→202 (noise); provider also lower 1616–2952→1451–1847ms (variance/confound; not normalized). M1 overall NOT MET (rough-10 not rerun; T-186 5/10); G2 E-0195 unchanged.

**CI blocker fixed a3dfd57:** aa2f665 gates failed C-0082 + prereg missing sensitivity; added sensitivity to E-0196 prereg, resealed sidecar, registry note; prereg check 186/186 rc0; no gate weakening. CI aa2f665 red; a3dfd57 run 49930532957 in_progress; T-189 final CI pending.

**Root/active:** guard false, lock free, fast rc0 cached 01:53:10; active GUI 31092 untouched; temp-only; no docs/root rebuild; no sealed/loopmod/main/room image/W03/W18/accept/gates changes; no active deploy/restart.
