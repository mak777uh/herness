# T-541: deterministic journal checkpoint hash chain (unwired helper)

`core/journal_checkpoint.py` provides pure `Checkpoint` (`seq`, `event_digest`, `prev_root`, `root`, `at`, optional `mac`) and `CheckpointLog` JSONL I/O. Formula: `root = sha256(prev_root + ":" + event_digest + ":" + seq)` as UTF-8 hex; `event_digest` is SHA-256 hex or bytes to SHA-256. First `prev_root` is 64 zeros. Caller chooses a monotonically increasing sequence (1..N); API refuses gaps or replay on append, and leaves torn/malformed tails intact while refusing further append. `verify()` catches mutations, internal gaps/reorder/corrupt lines, and valid-prefix truncation only with explicit `expected_seq`/`expected_root`; a check without the externally remembered head cannot distinguish an honestly shorter chain. **It is not a trusted independent witness.**

Optional `append_keyed(..., key: bytes)` and `verify_keyed(key, expected_seq=...)` add HMAC-SHA256 tags over the root; wrong key, mutation, mixed keyed/unkeyed log or missing tags fail verification. Key is caller-held synthetic/secret bytes; no key is persisted or logged and caller must not log arguments or output it. This primitive is not Ed25519/host-anchor identity, not a replacement of `_validate_checkpoint` or HSJ3 journal frames, not a rollback/replay-proof database. No runtime wiring; tests use temp files and synthetic keys. Offline result: `python -m unittest tests.test_journal_checkpoint -v`, 5 tests OK (`lab/tasks/T-541-evidence/unittest.log`).

## Public API examples (T-546 smoke)

Run from the repository root with `PYTHONPATH` including the repository root. `event` is synthetic data; callers provide the SHA-256 of their real event or event bytes. The example uses one explicit temporary directory, not a configured application journal. `save_to` on `pin` is a reserved/currently unused keyword: call `witness.save(...)` explicitly after verification to persist it. [Witness and CLI contracts](JOURNAL-CHECKPOINT-WITNESS-R0.md) describe the rest of the local-only boundary.

<!-- example checkpoint -->
```python
from pathlib import Path
import hashlib
import tempfile

from core.journal_checkpoint import CheckpointLog
from core.journal_anchor import Witness, pin, verify_against_pinned

with tempfile.TemporaryDirectory(prefix="journal-checkpoint-example-") as td:
    example_dir = Path(td)
    wfile = example_dir / "trusted-copy" / "published-witness.json"
    log_path = example_dir / "checkpoint.jsonl"
    log = CheckpointLog(log_path)
    for seq, event in enumerate((b"first example event", b"second example event"), start=1):
        row = log.append(event, seq=seq, at="sample-only")
        assert (row.seq, row.prev_root) == (seq, "0" * 64 if seq == 1 else previous.root)
        assert row.event_digest == hashlib.sha256(event).hexdigest()
        previous = row
    assert log.verify()
    first_seq, first_root = log.head().seq, log.head().root
    # A valid extension makes the earlier expected head obsolete; the caller decides
    # whether an extension is acceptable, not the self-consistent log alone.
    assert not log.verify(expected_seq=1)
    assert log.verify(expected_root=previous.root)
    print(first_seq, first_root)

    witness = pin(log, path=log_path)         # full structural verification, nonempty
    witness.save(wfile)                       # exclusive creation; fails if file already exists
    saved = Witness.load(wfile)               # re-read the separately retained local copy
    assert verify_against_pinned(log, saved, pinned_log=log_path)["ok"]
    assert verify_against_pinned(CheckpointLog(log_path), saved)["ok"]

    # An extension is reported explicitly; the prefix-only helper does not return ok.
    log.append(b"third example event", seq=3)
    extended = verify_against_pinned(log, Witness.load(wfile))
    assert extended["code"] == "seq-ahead-of-witness"
    print(extended["actual_seq"])

# Re-checking after an accepted append requires a newly published witness.
# Do not overwrite the saved trusted copy before verifying a change is expected.
```

The preceding block covers both the checkpoint and witness APIs in one explicit temporary directory. Its local checks are finished before the directory exits. To inspect the resulting log in a **separate CLI process**, keep an explicit private fixture path and retain the trusted witness independently; for example, create a unique `example_dir` under `tempfile.gettempdir()` and pass that directory as the explicit path below. Temporary directories are automatically removed when their context exits, and the local witness is not a host signature or a substitute for trusted external copies.
Preferred durable-writer path: for nonempty unkeyed logs, pin an exact snapshot `S` after verification; save it outside the writer's control; verify the live path against that saved `Witness`. If you accept and independently preserve a full longer extension `S'`, pin and save a new witness only then. `seq-ahead-of-witness` is deliberately not `ok`; it is not proof that an unexpected extension was authorized. The local self-sealing witness is not a host signature and does not protect against an attacker who can replace both the log and all trusted copies.

CLI example for a prepared explicit path (for instance, the retained private `example_dir` described above after its Python checks; empty/prefix input is not a complete example chain, unkeyed only):

```powershell
python -B bin/journal_checkpoint_cli.py append PATH --digest SHA256_HEX --seq N --at sample-only --json
python -B bin/journal_checkpoint_cli.py verify PATH --json
python -B bin/journal_checkpoint_cli.py head PATH --json
```

For exit codes, negative controls, and CLI-specific boundaries see [JOURNAL-CHECKPOINT-CLI.md](JOURNAL-CHECKPOINT-CLI.md). To run just the T-546 contract and T-541/T-542/T-544 regressions from the repository root:

```powershell
python -B -m unittest tests.test_journal_api_contract tests.test_journal_checkpoint tests.test_journal_anchor tests.test_journal_checkpoint_cli -v
```
