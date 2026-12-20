# T-533 — offline end-to-end test of bridge + facade + adapter

**Verdict: PASS for the offline test-only slice.** New `tests/test_t533_bridge_end_to_end.py` exercises the combined path: `NetworkBridge(use_facade=True, capability_check=…)` with actual `make_capability_check` over `LeaseTable` + `ConsentStore` and `FakeFetchBackend`. Key controls: missing consent refuses with zero backend calls and zero lease uses; granted consent + active scoped single-use lease allows exactly one fetch and consumes one use; repeat is `capability-denied` with no second backend call; unknown host refuses before callback/backend; cleaned facade result is `data_only:true`, backend `facade:fake`, script/nav stripped; expired consent refuses. Defaults remain `use_facade=False` / `capability_check=None`. No production code changed for this task.

`python -m unittest tests.test_t533_bridge_end_to_end -v` → **5 tests OK rc=0**, `lab/tasks/T-533-evidence/unittest.log`. Early development probe (`probe.log`) omitted wiring the real adapter and asserted a bad opt-in default; fixed final suite is authoritative. Short docs note: `docs/BRIDGE-END-TO-END-OFFLINE-NOTE.md`.

Limit: offline synthetic backend and in-process owner/issuer strings, not actual authentication, real network, runtime wiring, or crash-durable recovery.
