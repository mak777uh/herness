# T-545 — external witness store chain (lead-completed PARTIAL after executor-code STUCK_GUARD)

`core/journal_witness_store.py`: `WitnessStore(path, journal_path)` — witness log MUST be outside the journal file's parent directory (symlink-resolved containment; not equal to journal path, not a symlink/irregular when existing); sibling lock + append-only JSONL with fsync; entries `{schema,root,seq,witness_seq,at,prev_digest,digest}` self-digested chain from GENESIS; `publish(root,seq, expected_prev_digest=, allow_repin=)` — monotonic by default, CAS optional, repin only explicit; `pin(log)` verifies journal chain then publishes head; `latest()/rows()` validate chain (witness_seq contiguous from 1, prev_digest linkage, digest match). `verify_against_witness(journal, store)` returns ok only when verified journal head root+seq equals latest witness; codes: no-witness, invalid-or-unreadable-input (witness chain tampered/torn/rolled), invalid-or-empty-journal, truncated-or-rollback, journal-ahead-of-witness, root-mismatch.

## Lead fixes after executor-code STUCK_GUARD (report incomplete work)
- `_read_rows` was already present + substantial prototype; lead fixed: publication with `allow_repin=True` (equal checkpoint seq appended as new witness_seq) must validate: non-decreasing seq along witness chain; `verify_against_witness` catches invalid witness chain as typed dict `invalid-or-unreadable-input` instead of raising.
- Tests authored by executor had three flawed expectations against the module's own documented design: (a) truncating witness file to a valid older prefix is indistinguishable from loss without retained anchor → verification refuses current journal (`journal-ahead-of-witness`), but pinning after explicit new witness is allowed (documented limit); (b) `publish(seq=9)` after witness seq 4 is allowed by design (checkpoint seq can advance across multiple witnesses); (c) pin on valid-prefix truncated witness is allowed; corrected test expectations, not weakened negative controls for root-mutation/reorder/torn-tail/bad-json (all still refuse pin/publish).

## Verification
- `tests/test_journal_witness_store.py`: 6 tests run, 5 OK + 1 skipped (symlink creation privilege unavailable on this host; junction/containment path checks passed) — rc0; evidence `lab/tasks/T-545-evidence/unittest-t545.log`.
- Regression `tests/test_journal_checkpoint.py` 5/5 OK (`regression-t541.log`).

## Honest limits
- Self-sealing chain, NOT signer-authenticated; privileged adversary rewriting BOTH journal and witness keeps them consistent; lost/truncated witness valid prefix can be re-pinned without a retained outside anchor (by design limitation, not silent pass of existing head). Placement refusal is filesystem path containment only (no ACLs). No runtime wiring/network/real keys. Pure helper slice PARTIAL.

## API examples and T-550 contract

```python
from pathlib import Path
from core.journal_checkpoint import CheckpointLog
from core.journal_witness_store import WitnessStore, verify_against_witness
log = CheckpointLog(folder / "j" / "journal.jsonl")
store = WitnessStore(folder / "outside" / "witness.jsonl", log.path)  # outside jdir
# log.append(digest, seq=n, at="..."); store.pin(log); store.pin(log, allow_repin=True)
result = verify_against_witness(log, store)  # {"ok": True, "code": "ok", ...} only exact verified head
```

`WitnessStore(journal_file)` / path inside journal directory raises `WitnessStoreError`; existing symlinks resolve against this check. `publish` refuses equal/lower checkpoint seq unless explicit `allow_repin=True` (priority overrides default guard; it is an operator action, not auto blessing); a repin appends a new `witness_seq`, preserves the old line and chain link. `verify_against_witness` returns typed dictionary `ok:false` with codes `no-witness`, `invalid-or-empty-journal`, `truncated-or-rollback`, `journal-ahead-of-witness`, `root-mismatch`, and `invalid-or-unreadable-input` for malformed or tampered witness/journal rather than raising. `pin` on missing journal raises underlying `CheckpointError`; it publishes only checked nonempty log head. Docs examples are schematic only.

**Limit:** self-sealing, not signer-authenticated. An attacker who can rewrite BOTH files (journal and witness) can produce consistent forgeries. Rolling witness back to a valid prefix can also evade the current-latest comparison and be re-pinned without a retained external anchor. Path discipline is not an ACL/permissions guarantee. No runtime/network/real keys.

T-550 contract evidence: `tests/test_journal_witness_api_contract.py` 5 tests; combined T-541+T-545+T-550 regression **15 tests OK, 1 skipped** (existing symlink test where privilege unavailable), see `lab/tasks/T-550-evidence/`.


## T-551: trusted external expected head against coordinated rewrite

```python
from core.journal_witness_store import make_trusted_anchor, write_trusted_anchor, read_trusted_anchor, verify_against_trusted_anchor
anchor = make_trusted_anchor(trusted_root, trusted_seq)  # obtain values independently first
write_trusted_anchor(anchor_path_outside_journal_and_witness, anchor)  # exclusive create, fsync
verified = verify_against_trusted_anchor(log, witness_store, expected_root, expected_seq)
# ok only with verified witness chain + journal exact head match AND external trusted anchor match
```

The trusted anchor is supplied separately from the witness store (not loaded automatically from a path). If an attacker consistently replaces both checkpoint journal and witness chain at a new root, the basic witness comparison can still see a matching local pair, but the anchored verification returns `root-not-trusted-anchor` for unchanged seq or `seq-not-trusted-anchor` for a rewritten higher seq. A valid rollback prefix (journal and even witness rolled back) returns `trusted-rollback-or-prefix` if a truncated pair happens to agree, or existing per-file `truncated-or-rollback`/`journal-ahead-of-witness` code. Legitimate growth needs explicit owner re-pinning/advance of the external trusted anchor; the checker never adopts the new head automatically. Malformed anchors refuse; malformed archive/worm files or unreadable witness return non-ok typed results (malformed expected args may raise `WitnessStoreError`).

`write_trusted_anchor(path, obj, exclusive=True)` writes one canonical self-digested anchor (default refuses overwrite, `exclusive=False` is explicit replacement). `read_trusted_anchor(path)` rejects malformed or digest-tampered JSON. These are **self-digest integrity checks, not cryptographic signatures**. An attacker able to recompute/rewrite this anchor file too can still forge; keep the trusted root/seq in a genuinely independent location or signer/custody boundary outside journal and witness. No runtime/network/real keys. Evidence: `tests/test_journal_trusted_anchor.py` **5 tests OK**; T-541/T-545/T-550/T-551 combo **21 tests OK, 1 skipped** (`lab/tasks/T-551-evidence/`).
