# CLAIMS — typed claim registry

Every claim Nomos makes carries an **evidence type**. The type fixes the strongest wording that may be used —
in the README, in a report, in a conversation. A claim worded above its type is a defect, not a marketing
decision.

Borrowed from `herness/CLAIMS.md` and `flowguard-spec/docs/CLAIMS.md`; the rule that matters:

> A claim may not be worded more strongly than its evidence type permits.

## Types

| type | what it is | strongest permitted wording |
|---|---|---|
| `proof` | machine-checked statement about a model | "proved for the model of version X" |
| `test` | deterministic run with an oracle | "holds on this input in this build" |
| `statistics` | counts over a declared corpus | "observed k of n; does not generalise beyond the corpus" |
| `observation` | a single run, or one not reproduced | "observed once" — never a guarantee word |
| `judgment` | a reasoned position without measurement | "our position is" — never in an attestation |

Reserved words — `PROVEN`, `guarantee`, `model-checked`, `verified` — may appear only with `proof` or `test`.
`nomos claims-lint` enforces this over the documents listed below.

## Registry

| id | claim | type | command | expectation |
|---|---|---|---|---|
| N-0001 | The corpus validates against its schemas | test | `nomos validate` | `clean` |
| N-0002 | Every atom's quote occurs exactly once in its pinned text | test | `nomos sources verify --offline` | `clean` |
| N-0003 | The gates catch planted defects | test | `nomos selftest` | `selftest: ok` |
| N-0004 | The Rust core produces the same canonical bytes as the Python reference | test | `python tools/parity.py` | `0 mismatch` |
| N-0005 | The Rust resolver agrees with the Python oracle on every case | test | `python tools/precedence_parity.py` | `0 mismatch` |
| N-0006 | The canonicaliser and its Rust twin agree on mutated input | test | `python tools/fuzz_canonical.py` | `0 mismatch` |
| N-0007 | Coverage of the declared universes | statistics | `nomos coverage --all` | printed per sphere |
| N-0008 | Cell archetypes across orders | statistics | `nomos cells --core` | printed counts |
| N-0009 | The documents' numbers match the artifacts | test | `nomos docs check` | `docs: clean` |
| N-0010 | A signed manifest verifies offline | test | `nomos verify` | `verify: ok` |
| N-0011 | The sandbox refuses imports, loops and garbage | test | `python -m unittest discover -s tests -p "test_sandbox.py"` | `OK` |
| N-0012 | No module was reviewed by a second person | observation | `nomos status` | `reviewed 0%` |
| N-0013 | The engine is a research prototype, not a legal authority | judgment | — | stated in `docs/limits.md` |
| N-0014 | Every extracted atom is a judgement until a second person reads it | judgment | — | `reviewed 0%` in `nomos status` |

## Rules

1. A new claim needs a command, an expectation and a date — or it is a `judgment`, and it says so.
2. A refuted claim is not deleted: it moves to `docs/eliminations.md` with what would revive it.
3. A claim whose command is not in the repository is not a claim; it is a sentence.
