# ADR-0001: Rust for the serving core, Python as the reference

**Status:** accepted, 2026-11-02

## Forces

* The artefacts are long-lived: a norm encoded today is read in ten years, and the check that produced a
  verdict must still be runnable and must still produce the same verdict.
* A verdict must be deterministic: same input, same output, on any machine, in any order, without a
  runtime that changes underneath.
* Third parties will run their own modules and possibly their own rules; the boundary has to be a sandbox,
  not trust.
* The team already ships Rust in production, so operational familiarity is not a cost — it is the reason
  the option is real.
* Availability matters more than raw throughput, but a garbage collector pause during an assembly check is
  an outage that looks like a wrong answer.

## Options

| option | strengths | why not (or why) |
|---|---|---|
| **Rust** | no GC, exhaustive enums, `Result` everywhere, single static binary, WASM target, strong fuzzing story | slower iteration; two implementations while Python remains the oracle |
| Go | simple, fast to build, good concurrency | GC pauses; weaker type-level modelling of the verdict lattice; less of a sandbox story for untrusted code |
| JVM (Kotlin/Java) | mature, great observability, strong libraries | heavier runtime; GC tuning becomes part of correctness; slower cold start |
| TypeScript | fastest iteration, huge ecosystem | dynamic typing at the core of a correctness-critical engine is the wrong trade |
| Python only | already the reference, unmatched for research | too slow at scale, and packaging a deterministic binary is awkward |

## Decision

* **Rust** is the serving core: canonicalisation, hashing, the deontic algebra, the compatibility matrix,
  assembly, and the HTTP/gRPC surface.
* **Python stays** as the reference implementation and the oracle: extraction experiments, the research
  CLI, and the source of truth for every rule until the Rust version agrees on the whole corpus.
* **Untrusted extensions** run as WASM modules with an explicit host interface, not as dynamic libraries.
* `#![forbid(unsafe_code)]` at the crate root. If an unsafe block is ever needed, it is a separate crate
  with its own tests and a written justification.

## Consequences

* Two implementations exist until parity is complete. That is a cost paid deliberately: it is the only
  way to know that a ported rule is right, and the only way to keep the research loop fast.
* A capability moves to Rust only when the Python oracle has tests, the Rust version passes the same
  cases, and a release has run in CI (see `docs/rust-core.md`).
* Determinism becomes a testable property: no floating point in verdict paths, no hash-map iteration
  order, no locale-dependent formatting, no wall-clock time in pure functions.

## Reliability measures this decision commits us to

| measure | why |
|---|---|
| differential testing against the oracle | a second implementation is only useful if disagreement is loud |
| property tests on canonicalisation | `parse(canon(x)) == x` is the fixed point the whole identity rests on |
| fuzzing the parser and the matrix | inputs are hostile; the engine must refuse, not crash |
| exhaustive enums, no `unwrap` on external input | a crash is a wrong answer with a stack trace |
| signed releases, reproducible builds | the binary that produced a verdict must be identifiable |
| append-only audit log of verdicts | a decision must be explainable after the fact |
