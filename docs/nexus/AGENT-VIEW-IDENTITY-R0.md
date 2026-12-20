# Agent-View identity R0 — T-574 note, PARTIAL

**Assignment is deterministic; object equivalence is still a hypothesis.** See [T-574 report](../../lab/reports/T-574-IDENTITY.md). Pure stdlib `core/agent_view_identity.py` now uses sparse primal-dual one-to-one matching with threshold-gated edges. Signatures are sorted canonically; the same input set does not depend on dictionary order. New IDs keep content-derived seeding. Assignment arithmetic must not be mistaken for semantically certified identity.

Fixtures and limits: original greedy and Hungarian assignment received the same serialized v2 signatures. Current core and draft regressions: 58/58; new identity guards: 13/14, with a remaining own-test similarity assumption (see evidence). Twice observing `OK` twins after positions swap preserves two geometry-anchored IDs but cannot establish which anonymous logical twin moved where without extra evidence. `identity_split` is an explicit hypothesis on some eligible mismatch; it is not proof of relocation or actual storage merge. Never promise perfect realism or perfect tracking from one snapshot.

References: [T-574 evidence](../../lab/tasks/T-574-evidence/direct-before-after.json), [cross-suite logs](../../lab/tasks/T-574-evidence/unittest-t574.log), [final identity test run](../../lab/tasks/T-574-evidence/identity14-final.log).
