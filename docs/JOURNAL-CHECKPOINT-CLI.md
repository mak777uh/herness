# T-544: local `journal_checkpoint_cli` (unwired helper CLI)

Run from the repo root with explicit file path (never default journal):
```
python -B bin/journal_checkpoint_cli.py append PATH --digest SHA256_HEX --seq N [--at LABEL] --json
python -B bin/journal_checkpoint_cli.py verify PATH [--expect-root ROOT --expect-seq N] --json
python -B bin/journal_checkpoint_cli.py head PATH --json
```
`append` takes the lowercase SHA-256 hex of an event—not raw event content, not HMAC key—and requires the explicit next contiguous positive sequence. `verify` prints `{ok,count,last_seq,last_root}` (empty valid log can have last_seq 0/null root); optional expected head detects truncation vs saved witness only when caller supplies that head. `head` returns the last verified checkpoint only. Torn/malformed/mutated/reordered logs return exit 1 typed `{"ok":false,"error":{"code":...,"message":...}}`; bad args or digest/seq fail with exit 2 and do not append. Unknown flags are rejected without echoing their values. The CLI is unkeyed: use Python API for HMAC, and head alone is not evidence against complete unkeyed rehash. No package/runtime wiring, no network, and path is taken only from explicit CLI input.
