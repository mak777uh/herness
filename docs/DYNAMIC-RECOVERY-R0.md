# T-407 / F-11 — Dynamic Recovery R0 (prereg + honest failed prototype)

**Date:** 2026-12-19. **Status:** PARTIAL / FAIL — not a recovery proof and not a
production acceptance. The primary test command returned **rc=1, 2 passed, 12 failed**
on its one completed local probe (see [raw probe log](../lab/tasks/T-407-evidence-probe/probe.log)).
The later focused batch returned rc=0 but records only limited negative/one-shot controls;
it is **not** a substitute full-suite PASS. STUCK_GUARD interrupted repeated edits of the
same primary test; further measurement is isolated in [recovery_proof](../recovery_proof/).

## Preregistered falsifiable claims

| ID | Hypothesis to test | Kill criterion / not a pass |
|---|---|---|
| R1 | A real abrupt writer exit can leave a journal suffix that is not a committed final status; reads must not infer success. | tc/tool_result alone or existing chain `ok` maps to PASS; raw tail disappears without explicit quarantine. |
| R2 | Mutating a committed record, recomputing hashes, or replacing evidence bytes produces a typed refusal or a visible non-PASS state. | Corruption passes as trusted evidence without an independent witness. |
| R3 | Explicit recovery can restore a projection and preserve the entire committed evidence prefix/bytes from a verified backup. | Missing prefix, newly fabricated result, or replay repeatedly executes effects. |
| R4 | Ownership is explicit: SELF_REPAIRED, OWNER_REPAIRED and EXTERNAL_RESCUE have distinct principals and evidence. | Self can silently mint OWNER or EXTERNAL certificates. |

## Measured scope (what is actually supported)

`tests/t407_dynamic_recovery.py` uses actual `core.journal.Journal`, existing
`bin.verify_journal.verify_run`, `bin.host_journal`, `bin.evidence.load/record` and
the frozen `tests/vectors/journal_frame.json` on new `TemporaryDirectory` fixtures.
No real run, root, registry, active production, history, GUI, loopmod or gates are
modified. The focused [batch](../recovery_proof/t407_batch.py) also runs a real
separate child Python process in a temporary repository subdirectory.

- **R1 partial, not full PASS.** The child writes an acknowledged 3-event prefix,
  then `os._exit(33)` during a buffered append. The file ends at 1074 bytes with an
  incomplete `run/end` JSON prefix. `verify_run` returns chain `ok`, **3** events and
  `оборванный хвост в карантине`; this is a prefix result, not a completed run.
  After copying the tail into a named quarantine file and writing back only the
  three complete lines, partial JSON is no longer present; the run remains
  `NO_PASS` (no completed/attested final state). This is **manual**, not an
  automatic production recovery. The earlier host-anchor mid-append child exited
  35 in the batch after writing `probe.jsonl`, but **did not produce a torn anchor**
  (`anchor_bytes: null`); that attempt is a failed injection, not evidence for
  anchor-tail recovery.
- **R2 mixed.** The frozen HSJ3 vector parses 3 records; flipping `kind` fails
  `bin.accept.parse_journal` with problems (unfinished/corrupt frame rejected).
  In the primary suite, `tamper/corrupt_middle` and
  `missing_backup/no_silent_repair` gave the expected **typed refusals** and kept
  byte hashes intact. Meanwhile `tamper/hash_and_receipt`, `modes/...`, and
  `wrong_signer_and_lease_fencing` hit `POST_JOURNAL_CHAIN_INVALID` during their
  intended signed recovery; this is a prototype failure, **not** a refusal to
  relabel as PASS. The focused tamper attempt also failed to produce a whole
  rehashed chain accepted by the real verifier; it is not counted as R2 success.
  A real `bin.evidence` partial index child (rc=34) yields malformed rows; the
  intact index was not restored in the batch (`verdict: NO_PASS`).
- **R3 unproven.** Native Windows `taskkill /F /T` terminated the exact spawned
  child (native rc=0, child rc=1) while the temp projection still held version 1.
  This shows a child dies and old projection survives **before rename**, not
  crash atomicity of rename or a successful restored run. The primary suite
  recorded failed stage/partial-state cases. No standalone positive recovery result is counted as evidence here; an
  independent implementation of pre/post conditions and test-owned MAC would
  not satisfy a production root-of-trust criterion.
- **R4 unproven.** Entry points and negative checks are modeled, but successful
  end-to-end SELF/OWNER/EXTERNAL runs were not established. No production
  credential, seam or command is authorized by this prototype.

## Known failures / limitations

The 12 of 14 primary cases that failed include scaffold/assertion defects (child
CLI parsing, event-hash canonicalization, fixture field expectations, crash-point
placement) and real integration gaps in the R0 state machine. They remain
failures until retested against a verified prereg; they are not evidence of
production correctness. The complete per-case state is
[the primary probe log](../lab/tasks/T-407-evidence-probe/probe.log). The
[focus batch JSON](../lab/tasks/T-407-evidence-r0/dynamic-slice.json) lists only
the limited checks it ran and does not erase the primary rc=1.

Synthetic keyed MAC is a **fixture-local integrity witness**, not owner
authentication or an independent trust root. The Windows environment returns no
directory fsync; a rename surviving a real hardware power cycle is not shown.
The batch does not establish mid-write host-anchor truncation or time-to-restore
of a production system. SELF versus OWNER versus EXTERNAL and exactly-once effects
remain prototype requirements. No finite kill count proves universal safety.

## Next preregistered slice (not performed)

Recapture baseline hashes, run the primary suite once in a fresh Python 3.13
process with UTF-8, classify every case by recorded refusal vs exception, and fix
only scaffold defects first. Then repeat actual anchor-tail truncation using
`host_journal`'s real second-append write boundary and a native process death
point, requiring the observed prefix/torn bytes. Only after these pass should a
production implementation be proposed with a separate owner decision and
independent verifier.
