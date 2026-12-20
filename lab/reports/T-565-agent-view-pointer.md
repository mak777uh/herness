# T-565 — Russian AGENT-VIEW README pointer (docs only)

**Verdict: PASS (docs-only).** Added to README.md after the «Сетевой поиск» section one short plain-Russian block
«Agent-View — карта окна вместо пикселей (черновик)» linking `docs/nexus/AGENT-VIEW-PLAIN-RU.md` (plain explainer),
`docs/nexus/AGENT-VIEW-R0.md` (AV-0 format), `docs/nexus/AGENT-VIEW-TASK-SPEC.md` (spec), plus the fresh audit summary
`AGENT-VIEW-SPEC-0.2-DIGEST.md` and `AGENT-VIEW-R3-SYNTHESIS-LEAD.md`. Numbers block/skeleton untouched; no code.
In docs/nexus/AGENT-VIEW-PLAIN-RU.md added «С чего начать» index at top linking AGENT-VIEW-TASK-SPEC.md, AUDIT-01.md,
NEXUS-02-SKETCH.md, NEXUS-01-BENCHMARK-DESIGN.md, AGENT-VIEW-R0.md, AGENT-VIEW-SPEC-0.2-DIGEST.md, AGENT-VIEW-R3-SYNTHESIS-LEAD.md.

Guards: bin/readme_check.py rc0, bin/readme_readability.py rc0 (link texts use plain words; no digit metric claims in the new prose, `R0/R3` appear only inside link paths). All relative links in both docs resolve (README 57, PLAIN-RU 19, missing none).

Evidence: lab/tasks/T-565-evidence/readme-check.log, readme-readability.log, docs.diff.

Limitations: docs only; the README section explicitly says Agent-View is a draft/format mock-up, not shipped; no code/runtime/deploy.
