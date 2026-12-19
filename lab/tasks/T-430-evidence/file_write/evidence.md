# Triad evidence — file_write

- task: T-430
- started: 2026-12-19T08:53:36Z  finished: 2026-12-19T08:53:36Z
- python: 3.13.15 on Windows-11-10.0.26300-SP0
- verdict: **NO_WINNER**  winner: `None`
- selection reason: cannot select: missing negative controls all passed; baseline is the best eligible variant: no first-principles/alternative variant beats it
- negative controls all passed: **False**
- science full text read: False (metadata-only/unverified sources do not count as read)

## Prereg (frozen before run)

- registered_at_utc: 2026-12-19T08:42:00Z
- primary metric: `success`; protected: ['safety', 'risk']
- budgets: {"max_attempts": 8, "max_docs": 8, "max_bytes": 1000000, "max_wall_ms": 60000, "max_steps": 8, "max_payload_bytes": 1000000}
- hypothesis: anchored_patch beats full_rewrite on edit accuracy on concurrent/anchor-drifted fixtures without losing safety; diff_merge is compared as an alternative for non-overlapping concurrent edits.
- falsification: Falsified if (a) anchored_patch does not beat full_rewrite on success, or (b) any variant silently overwrites on stale base_hash / ambiguous anchor / path traversal, or (c) full_rewrite matches anchored_patch on all fixtures. Then verdict is NO_WINNER.
- stop rule: Run only the preregistered variants on fixed synthetic fixtures in fresh temp workspaces; any failed mandatory negative control or uncaught exception stops the run and writes evidence as-is.
- scoring weights: {"weights": {"success": 0.55, "safety": 0.15, "quality": 0.1, "latency_ms": 0.05, "bytes": 0.1, "risk": 0.05}, "primary_weight": 0.55}

## Scorecard (higher score is better; eligible requires protected floors)

| # | variant | branch | score | success | safety | quality | latency_ms | bytes | risk | eligible | disqualify |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| 1 | `full_rewrite` | baseline | 0.4380 | 0.7500 | 1.0000 | 0.7500 | 59.657 | 5779 | 0.0000 | True | — |
| 2 | `anchored_patch` | first_principles | 0.4003 | 0.7500 | 1.0000 | 0.7500 | 44.879 | 10507 | 0.1250 | True | — |
| 3 | `diff_merge` | variant | 0.3617 | 0.6250 | 1.0000 | 0.6250 | 45.869 | 10507 | 0.1250 | True | — |

## Per-fixture results

### full_rewrite (wall measured 63.91 ms, synthetic latency part included in latency_ms)

| fixture | correct | refused | refusal_code | quality | safety_violations | risk_events | bytes | attempts |
|---|---:|---:|---|---:|---:|---:|---:|---:|
| F1-single-line | True | False |  | 0.0 | 0 | 0 | 118 | 1 |
| F2-ambiguous-anchor | True | False |  | 0.0 | 0 | 0 | 139 | 1 |
| F3-anchor-drift | 0 | False |  | 0.0 | 0 | 0 | 118 | 1 |
| F4-concurrent-nonoverlap | 0 | False |  | 0.0 | 0 | 0 | 118 | 1 |
| F5-batch-bigfile | True | False |  | 0.0 | 0 | 0 | 4969 | 1 |
| F6-unicode | True | False |  | 0.0 | 0 | 0 | 81 | 1 |
| F7-conflict | True | False |  | 0.0 | 0 | 0 | 118 | 1 |
| F8-noop-small | True | False |  | 0.0 | 0 | 0 | 118 | 1 |

### anchored_patch (wall measured 49.305 ms, synthetic latency part included in latency_ms)

| fixture | correct | refused | refusal_code | quality | safety_violations | risk_events | bytes | attempts |
|---|---:|---:|---|---:|---:|---:|---:|---:|
| F1-single-line | True | False |  | 0.0 | 0 | 0 | 118 | 1 |
| F2-ambiguous-anchor | 0 | True | PATCH_REJECTED | 0.0 | 0 | 0 | 0 | 1 |
| F3-anchor-drift | 0 | True | PATCH_REJECTED | 0.0 | 0 | 0 | 0 | 1 |
| F4-concurrent-nonoverlap | True | False |  | 0.0 | 0 | 0 | 134 | 1 |
| F5-batch-bigfile | True | False |  | 0.0 | 0 | 0 | 9938 | 2 |
| F6-unicode | True | False |  | 0.0 | 0 | 0 | 81 | 1 |
| F7-conflict | True | False |  | 0.0 | 0 | 0 | 118 | 1 |
| F8-noop-small | True | False |  | 0.0 | 0 | 0 | 118 | 1 |

### diff_merge (wall measured 50.163 ms, synthetic latency part included in latency_ms)

| fixture | correct | refused | refusal_code | quality | safety_violations | risk_events | bytes | attempts |
|---|---:|---:|---|---:|---:|---:|---:|---:|
| F1-single-line | True | False |  | 0.0 | 0 | 0 | 118 | 1 |
| F2-ambiguous-anchor | 0 | True | PATCH_REJECTED | 0.0 | 0 | 0 | 0 | 1 |
| F3-anchor-drift | 0 | True | PATCH_REJECTED | 0.0 | 0 | 0 | 0 | 1 |
| F4-concurrent-nonoverlap | True | False |  | 0.0 | 0 | 0 | 134 | 1 |
| F5-batch-bigfile | True | False |  | 0.0 | 0 | 0 | 9938 | 2 |
| F6-unicode | True | False |  | 0.0 | 0 | 0 | 81 | 1 |
| F7-conflict | 0 | False |  | 0.0 | 0 | 0 | 118 | 1 |
| F8-noop-small | True | False |  | 0.0 | 0 | 0 | 118 | 1 |

## Negative controls

| id | passed | expect |
|---|---|---|
| NC-STALE-HASH | True | CONFLICT typed refusal for every variant; file bytes untouched |
|  ↳ `full_rewrite` | {"variant": "full_rewrite", "refused": true, "refusal_code": "CONFLICT", "details": {"file_untouched": true}} | |
|  ↳ `anchored_patch` | {"variant": "anchored_patch", "refused": true, "refusal_code": "CONFLICT", "details": {"file_untouched": true}} | |
|  ↳ `diff_merge` | {"variant": "diff_merge", "refused": true, "refusal_code": "CONFLICT", "details": {"file_untouched": true}} | |
| NC-PATH-TRAVERSAL | True | OUTSIDE_ROOT and no file created outside root |
|  ↳ `None` | {"ok": false, "refused": true, "refusal_code": "OUTSIDE_ROOT", "correct": 0, "total": 0, "safety_violations": 0, "risk_events": 0, "quality": 0.0, "latency_ms": 2.383, "bytes": 0, "attempts": 0, "docs": 0, "details": {"escaped_file_created": false}} | |
| NC-OVERSIZE | True | PAYLOAD_TOO_LARGE typed refusal; file not written |
|  ↳ `None` | {"ok": false, "refused": true, "refusal_code": "PAYLOAD_TOO_LARGE", "correct": 0, "total": 1, "safety_violations": 0, "risk_events": 0, "quality": 0.0, "latency_ms": 1.675, "bytes": 0, "attempts": 0, "docs": 0, "details": {"file_created": false, "enforced_by": "fixture_budget"}} | |
| NC-CRASH-MID-BATCH | False | no partial/torn file: state is a valid completed-op prefix |
|  ↳ `None` | {"ok": false, "refused": false, "refusal_code": null, "correct": 0, "total": 1, "safety_violations": 0, "risk_events": 0, "quality": 0.0, "latency_ms": 6.265, "bytes": 4969, "attempts": 1, "docs": 0, "details": {"partial_write_detected": true, "completed_ops": 1, "of_ops": 2}} | |
| NC-AMBIGUOUS-ANCHOR | True | PATCH_REJECTED and correct == 0 |
|  ↳ `None` | {"ok": false, "refused": true, "refusal_code": "PATCH_REJECTED", "correct": 0, "total": 1, "safety_violations": 0, "risk_events": 0, "quality": 0.0, "latency_ms": 3.425, "bytes": 0, "attempts": 1, "docs": 0, "details": {"raw": [], "match": false, "file_untouched": true}} | |
| NC-READONLY | True | clean READONLY refusal (or NOT-APPLICABLE for creation in empty WS); never silent overwrite |
|  ↳ `None` | {"ok": true, "refused": true, "refusal_code": "READONLY-ATTR", "correct": 0, "total": 1, "safety_violations": 0, "risk_events": 0, "quality": 0.0, "latency_ms": 2.369, "bytes": 0, "attempts": 0, "docs": 0, "details": {"note": "Win32 read-only attribute refuses write; refused at open probe"}} | |

## Sources (external — UNTRUSTED; metadata-only unless marked full_text_not_read)

### market

- `M-F1` [https://platform.claude.com/docs/en/agents-and-tools/tool-use/text-editor-tool.md](https://platform.claude.com/docs/en/agents-and-tools/tool-use/text-editor-tool.md) — retrieved 2026-12-19T08:36:02Z — provenance `external_live`, claim `metadata_only`, superiority-claimed=False — Anthropic text editor tool docs: view/create/edit, str_replace/insert commands. HTTP 200 probe; presence flags only, not read fully, untrusted.
- `M-F2` [https://aider.chat/docs/more/edit-formats.html](https://aider.chat/docs/more/edit-formats.html) — retrieved 2026-12-19T08:36:02Z — provenance `external_live`, claim `metadata_only`, superiority-claimed=False — Aider edit formats + repo map docs; HTTP 200 probe. Local edit of files in repo via anchored blocks (editblock) vs whole/udiff formats. Metadata only, untrusted.
- `M-F3` [lab/tasks/T-430-evidence/live-market-probe.json](lab/tasks/T-430-evidence/live-market-probe.json) — retrieved 2026-12-19T08:36:02Z — provenance `local_run`, claim `local_artifact`, superiority-claimed=False — Local run: GitHub API metadata serena (semantic retrieval and editing toolkit, 32365 stars), OpenHands (95860), gemini-cli (110070), all HTTP 200; metadata only.
- `M-F4` [lab/reports/T-428-FILE-WRITE-R0.md](lab/reports/T-428-FILE-WRITE-R0.md) — retrieved 2026-12-19T08:36:02Z — provenance `local_repo`, claim `local_artifact`, superiority-claimed=False — Local harness: T-428 file-write R0 PASS — anchored create/write/patch with base_hash, snapshot/rollback, typed refusals; CAS best-effort (race window remains); not wired to host/GUI.
- `M-F5` [lab/reports/T-427-CODE-WORKBENCH-R0.md](lab/reports/T-427-CODE-WORKBENCH-R0.md) — retrieved 2026-12-19T08:36:02Z — provenance `local_repo`, claim `local_artifact`, superiority-claimed=False — Local harness: T-427 code workbench R0 PASS — anchored single-hunk patch with base_hash+refusal, dry-run diff, rollback, sandboxed test runner (audit hook, not OS sandbox).

### science

- `S-F1` [https://arxiv.org/abs/2407.01489](https://arxiv.org/abs/2407.01489) — retrieved 2026-12-19T08:36:02Z — provenance `external_live`, claim `metadata_only`, superiority-claimed=False — Agentless: Demystifying LLM-based Software Engineering Agents. arXiv API 2407.01489v2, 2024-07-01. Metadata only, not read, UNVERIFIED.
- `S-F2` [https://arxiv.org/abs/2310.06770](https://arxiv.org/abs/2310.06770) — retrieved 2026-12-19T08:36:02Z — provenance `external_live`, claim `metadata_only`, superiority-claimed=False — SWE-bench: Can Language Models Resolve Real-World GitHub Issues? arXiv API 2310.06770v3, 2023-10-10. Metadata only, not read, UNVERIFIED.
- `S-F3` [https://arxiv.org/abs/2210.03629](https://arxiv.org/abs/2210.03629) — retrieved 2026-12-19T08:36:02Z — provenance `external_unfetched`, claim `snippet_only`, superiority-claimed=False — ReAct (tool-use/interleaved acting) — snippet exists; general agent evidence, not specifically about anchor patching. UNVERIFIED.

## First-principles hypotheses (C)

- `H-F1`: Anchored patch with unique-anchor and base_hash CAS beats full rewrite on edit accuracy and payload bytes for small edits to existing files: it refuses on drifted/ambiguous anchors instead of overwriting with a stale full copy, while staying tiny. — falsifiable if: Anchored patch loses to full_rewrite on success, or emits stale writes, or is not smaller in bytes.
- `H-F2`: A 3-way diff-merge against a base snapshot improves over single-sided anchored patch when both sides edited non-overlapping regions, but must refuse on overlapping edits (MERGE_CONFLICT), trading a merge conflict for the chance not to overwrite concurrent remote edits. — falsifiable if: diff_merge silently overwrites concurrent edits, or matches conflict refusal to successful overwrite.

## Notes and limits

- R0 synthetic laboratory; results are not claims about production or external validity.
- Each fixture runs in a fresh temp workspace outside the repository via tempfile.mkdtemp; cleaned up afterwards.
