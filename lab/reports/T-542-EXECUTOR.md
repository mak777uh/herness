# T-542 — external checkpoint witness against rollback

**Verdict: PASS for pure local witness slice.** New `core/journal_anchor.py`: `Witness(expected_root, expected_seq, path)` JSON with a canonical self-digest, `pin(log[, key])` verified head, exclusive-fsync save/load (tampered digest rejected), `verify_against_pinned(log,witness[,key,pinned_log])` typed code. Detects shorter valid prefix after truncation, same-seq new/full-rehashed root, torn/corrupt logs, optional witness path mismatch. It intentionally treats valid longer chain as `seq-ahead-of-witness` (pinned prefix, not exact equality). Keyed logs use key-held HMAC. No T-541/checkpoint code changes, no runtime wiring, real keys or network.

Evidence: final `python -m unittest tests.test_journal_anchor tests.test_journal_checkpoint -v` → **10 tests OK rc0** (5 witness + 5 checkpoint original), `lab/tasks/T-542-evidence/unittest.log`. Docs `docs/JOURNAL-CHECKPOINT-WITNESS-R0.md`. Derivation iterations clarified keyed pin and optional path binding; final test log above is authoritative.

Limits: self-sealing witness is not trusted external signature/identity; operator must retain it outside untrusted-writer control. If attacker rewrites both files, no detection. Local-only, caller handles key and loading the right witness; no protected filesystem/ACL or generic durable anchor claim.
