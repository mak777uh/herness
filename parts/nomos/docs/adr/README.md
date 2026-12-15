# Architecture decision records

Short, dated records of choices that are expensive to reverse. Each one states the forces, the decision,
and what it costs. They are not marketing: a decision that cannot be reversed is worth writing down even
when it is embarrassing later.

| # | decision | status |
|---|---|---|
| [0001](0001-core-language.md) | Rust for the serving core, Python as the reference and oracle | accepted |
| [0002](0002-formats.md) | Canonical JSON for legal artefacts, Protobuf on the wire, Ed25519 signatures | accepted |

A new record is a new file; an accepted record is not edited, it is superseded by the next one.
