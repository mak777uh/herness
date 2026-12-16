# T-171 — OPT-021 architecture decision (evidence pack)

Decision: **B first** — host-side task decomposition/scope guard outside sealed; **A/R17 sealed successor** only as fallback after explicit owner/lead decision and full successor process.

Evidence (live temp 8792/8797, 2 tasks each):
- T-162: B1 10 calls/51.3s/stall; B5 7/29.9s/stall; new text accepted but real repeated reads later.
- T-164: stronger prompt — B1 22/103.0s/stall; B5 7/55.0s/truncated (honest H2).
- T-167: unsealed ReadOnceLink — B1 24/126.6s/steps_exhausted; B5 19/88.0s/stall; guard reverted, no improvement.

Why B: minimal safe, no sealed code/pin changes, reversible, testable on temp; addresses task size/scope at host boundary. A: only code path that can enforce read dedup in loopmod, but high risk and requires new prereg/carrier/R17 successor, W03/W18 pins, Rust tests, live rerun, and owner/lead approval — not started.

Design/criteria/prereg: docs/OPT-021-ARCH-DECISION.md; lab/prereg/OPT-021-DECOMPOSITION-R1.json (E-0194); primary 2/2 B1/B5 complete with citations, zero stall/steps/truncated, calls<=24 and seconds<=300 per original, provenance and negative controls.

T-171 is a decision, not a live experiment; B prototype not implemented; no sealed/active changes; T-162/T-164/T-167 evidence preserved.
