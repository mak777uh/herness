# Measured quantities

This is the only document allowed to state a measured quantity **without a command on the same line**.
Every other document links here, or prints a number together with the command that produces it.

Borrowed from `VecDHT/docs/METRICS.md`. The rule exists because a number without a command is a memory,
and a memory drifts.

## Corpus

| quantity | value | command | date |
|---|---|---|---|
| modules, atoms, sources | 51 / 60 / 13 | `nomos status` | 2026-11-06 |
| cell signatures, archetypes, candidates | 36 / 10 / 26 | `nomos cells --core` | 2026-11-06 |
| coverage, data protection | 15/16 | `nomos coverage --all` | 2026-11-06 |
| coverage, procedure | 8/8 | `nomos coverage --all` | 2026-11-06 |
| library sources | 109 | `nomos library check` | 2026-11-06 |

## Engine

| quantity | value | command | date |
|---|---|---|---|
| tests (Python) | 357 | `python -m unittest discover -s tests` | 2026-11-06 |
| tests (Rust) | 31 | `cargo test --manifest-path core/Cargo.toml` (needs `RUSTFLAGS=-C linker=<winlibs>/mingw64/bin/gcc.exe`) | 2026-11-06 |
| canonical parity | 67 artefacts, 0 mismatches | `python tools/parity.py` (after `cargo build --release`) | 2026-11-06 |
| precedence parity | 500 cases, 0 mismatches | `python tools/precedence_parity.py` | 2026-11-06 |
| canonical fuzzing | 200 mutations, 0 mismatches | `python tools/fuzz_canonical.py` | 2026-11-06 |
| readiness tier | T2 | `nomos readiness` | 2026-11-06 |

## Benchmarks

| quantity | value | threshold declared before the run | command |
|---|---|---|---|
| cell report at 1 000 modules | 0.08 s | 5 s | `python .cache/_bench.py` (local) |
| compatibility check at 1 000 modules | 0.42 s | 5 s | `python .cache/_bench.py` (local) |

Thresholds are declared before the run; a threshold invented after seeing the number is not a threshold.
