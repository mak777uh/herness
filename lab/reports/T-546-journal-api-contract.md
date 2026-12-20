# T-546 — checkpoint API and CLI contract smoke

**Verdict: PARTIAL.** The offline file/API smoke and T-541/T-542/T-544 regressions pass, **24/25** across the four suites. The remaining test is the documentation-command fixture adapter: 10/11 new tests pass; API, error paths, immutable rejected-appends, and independent CLI subprocesses are exercised successfully. No runtime behavior was changed. [Focused output](<../tasks/T-546-evidence/contract.log>) · [Combined output](<../tasks/T-546-evidence/unittest.log>) · [Summary](<../tasks/T-546-evidence/summary.json>).

## Grounded API snapshot

Inspected the T-541/T-542/T-544 reports and board evidence, then compared their recorded hashes with the APIs. At pinned prior commit `9f9e836b` (and `4c0c2b4b` for the preserved blobs), [core/journal_checkpoint.py](<../../core/journal_checkpoint.py>), [core/journal_anchor.py](<../../core/journal_anchor.py>), and [bin/journal_checkpoint_cli.py](<../../bin/journal_checkpoint_cli.py>) match the hashes in the prior results. An initial offline regression was **14/14**, rc=0. The later combined run repeats that baseline with the new contract suite.

## Tests and docs added

- [tests/test_journal_api_contract.py](<../../tests/test_journal_api_contract.py>) imports the public core APIs and spawns the CLI with explicit temporary paths. It compares complete before/after bytes and lengths of the log for non-contiguous seq, torn partial rows, clean JSON lacking a trailing newline, and corrupt/gap/wrong-prev/replayed rows. It also covers valid/tampered verification, explicit expected-head limitations, witness pin/re-read/path binding/rollback/root mismatch/extension, typed errors, and wrong/missing HMAC key mode using synthetic bytes.
- Separate CLI assertions observe rc=0 for append/verify/head, rc=1 for mismatch, tamper/torn and append refusal, and rc=2 for missing/uppercase digest, bad sequence, or unknown flags. The typed JSON error value is not echoed for the unknown flag; failed CLI appends leave the input bytes intact. No helper or CLI implementation was modified.
- [docs/JOURNAL-CHECKPOINT-R0.md](<../../docs/JOURNAL-CHECKPOINT-R0.md>) now has executable tagged API examples that check checkpoint-chain, witness save/load, pinned verification and valid-extension behavior inside the documented private temporary directory. It notes that `pin(..., save_to=...)` is currently a no-op keyword, so persistence is explicit. The [CLI synopsis](<../../docs/JOURNAL-CHECKPOINT-CLI.md>) shows the optional expectation flags grouped together. Neither doc claims an external signed anchor or production integration.

## Final evidence and remaining gap

From [focused command output](<../tasks/T-546-evidence/contract.log>): **11 run, 10 OK, 1 failure** in the doc/CLI roundtrip adapter. Combined [25-test result](<../tasks/T-546-evidence/unittest.log>): **24 passed, 1 failed, 0 errors**, unittest rc=1. The remaining `test_documented_example_and_cli_commands` fails its assertion because the child returns typed `bad-input` while the parent sends the substituted fixture path. This is not evidence that a journal chain or signature failed. Independently, the parser and normal subprocess append/verify/head roundtrips pass; resolving the docs test adapter is follow-up work. STUCK_GUARD limited further iteration, so the final result records this limit rather than overriding a red run.

The API example executes both checkpoint and witnessing in its actual temporary context; verification occurs there before cleanup. The CLI smoke uses a separately prepared explicit temp fixture. It therefore does not claim that an automatically cleaned directory remains available to another process.

## Trust and operation boundary

The pins are local signed-digest-shaped self-sealing **Witness** files, not signed host anchors. A valid shorter prefix can pass unkeyed `verify()`, and a writer controlling both log and sole witness can replace both; preserve the expected head independently. `verify_against_pinned()` rejects an unexpected extension with `ok=false`, `code=seq-ahead-of-witness`; callers decide whether a new extension is authorized. Tests use temp files and synthetic key/canary data only. No live network, owner profile, active/configured application journal or runtime integration was exercised. Local checkpoints are distinct from the repository's existing run-journal runtime.

## Handoff

The code/docs changes and transient verification come after the pinned HEAD. Only T-546 files are staged for commit; unrelated dirty files and other agents' edits remain untouched. Untracked evidence/report are paired with the task result and protocol record.
