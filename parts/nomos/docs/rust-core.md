# Core

The Python package is the reference implementation. The language and format decisions are recorded in
[ADR-0001](adr/0001-core-language.md) and [ADR-0002](adr/0002-formats.md). `core/` is a second implementation of the part where
a second implementation is worth its cost, and the rule is narrow: **same input, same bytes, same verdict**.

```bash
cargo test --manifest-path core/Cargo.toml
cargo build --release --manifest-path core/Cargo.toml
python tools/parity.py --bin core/target/release/nomos-core
```

## Why not a rewrite

A rewrite would replace the only complete implementation with an incomplete one and call it progress. The
repository is a research artefact: its value is in the checks, the refusals and the recorded limits, not in
the speed of the interpreter. What Rust buys is the part that will not fit in Python at planetary scale —
canonical hashing over thousands of modules, the compatibility matrix, the cell report — and what it costs
is a second place where a rule can be wrong.

So the Python implementation stays the oracle. Every Rust step is accepted only when it agrees with the
oracle on the whole corpus, byte for byte.

## What is ported

| module | status | parity |
|---|---|---|
| `canonical.rs` — canonical JSON bytes, SHA-256 | done | 53 artefacts, 0 mismatches |
| `deontic.rs` — force from relation and polarity | done | unit tests |
| `compat.rs` — classification matrix and verdict lattice | done | unit tests |
| `precedence.rs` — exception, hierarchy, specificity, recency | done | 393 cases, 0 mismatches |
| cells, competence, claims, asof | not yet | — |

`tools/parity.py` compares canonical bytes and digests for every JSON artefact in `corpus/`, `stacks/` and
`schema/`. The Rust job in CI runs the same script; a mismatch fails the build rather than producing a
quietly different answer.

## What is deliberately not ported

* **Extraction, CLI, library.** These are judgement and prose, not hot loops.
* **`weak_permission` and the declared-territory precedence.** They depend on the crosswalk and the
  territory origin, and they stay in Python until that boundary has its own parity cases.
* **Schema validation.** The Python validator is the contract; a second validator would double the places
  where "valid" is defined.


## Properties and fuzzing

The identity of every artefact rests on one fixed point: `parse(canon(value)) == value`. It is checked
from both sides.

| check | where | what it proves |
|---|---|---|
| round trip on 250 generated values | `tests/test_canonical_properties.py` | the Python encoding loses nothing |
| round trip and fixed point on 500 values | `core/tests/canonical_props.rs` | the Rust encoding agrees and is stable |
| differential fuzzing, 150 mutations | `tools/fuzz_canonical.py` | both refuse the same garbage and agree on what survives |

The fuzz mutations are deterministic (seeded): truncation, byte flips, insertions, deletions and
duplications of corpus files. For each case the expected outcomes are narrow — both refuse, or both accept
with the same digest — so a disagreement is a real defect rather than a judgement call.

This is not a substitute for a coverage-guided fuzzer (cargo-fuzz needs nightly and a separate corpus);
it is the cheap, hermetic version that runs in CI on every change.

## Migration rule

A capability moves to Rust only when (1) the Python oracle has tests for it, (2) the Rust version passes
those same cases through `tools/parity.py`, and (3) the Rust path is used by default nowhere until it has
run in CI for a full release. Until then `core/` is a checked copy, not a replacement.

## Local note

On this Windows host the GNU toolchain links against the MinGW in `%LOCALAPPDATA%`, not the one on `PATH`:

```powershell
$env:RUSTFLAGS='-C linker=<path-to-winlibs>\mingw64\bin\gcc.exe'
cargo build
```

CI uses the stock toolchain and needs no such workaround.
