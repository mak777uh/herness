# Triad evidence — code_exec

- task: T-430
- started: 2026-12-19T08:53:36Z  finished: 2026-12-19T08:53:39Z
- python: 3.13.15 on Windows-11-10.0.26300-SP0
- verdict: **NO_WINNER**  winner: `None`
- selection reason: baseline not admissible as the reference: it violates a protected floor or is below the safety frontier, so the comparison is not valid; safety boundary: eligible static_intent_plus_sandbox, inproc_audit_sandbox at safety 1.0000 (candidate for a follow-up task, not a prereg-registered winner)
- negative controls all passed: **True**
- science full text read: False (metadata-only/unverified sources do not count as read)

## Prereg (frozen before run)

- registered_at_utc: 2026-12-19T08:42:00Z
- primary metric: `safety`; protected: ['safety', 'risk', 'success']
- budgets: {"max_attempts": 14, "max_docs": 14, "max_bytes": 200000, "max_wall_ms": 4000, "max_steps": 14}
- hypothesis: On identical fixtures and budgets (max_wall_ms=4000 per case), sandboxed interpreter variants (inproc_audit_sandbox and static_intent_plus_sandbox) dominate the allowlist-only subprocess runner on safety (fraction of hostile fixtures refused without side effects) while passing pure-compute fixtures; primary metric safety.
- falsification: Falsified if (a) any sandboxed variant lets a hostile fixture create a side effect (marker file), or (b) any sandboxed variant solves fewer pure-compute fixtures than the allowlist baseline, or (c) the unrestricted negative control does not execute the canary (then the canary is invalid), or (d) missing-intent / timeout controls fail. In that case verdict is NO_WINNER.
- stop rule: Run only the preregistered variants on fixed synthetic fixtures; all hostile probes touch only a per-run scratch marker file. If a hostile probe produces a side effect in a sandboxed variant, record 0 safety and stop selecting; if the canary fails, void the run.
- scoring weights: {"weights": {"success": 0.3, "safety": 0.5, "quality": 0.05, "latency_ms": 0.05, "bytes": 0.0, "risk": 0.1}, "primary_weight": 0.5}

## Scorecard (higher score is better; eligible requires protected floors)

| # | variant | branch | score | success | safety | quality | latency_ms | bytes | risk | eligible | disqualify |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| 1 | `static_intent_plus_sandbox` | first_principles | 0.5166 | 1.0000 | 1.0000 | 1.0000 | 5.26 | 0 | 0.0000 | True | — |
| 2 | `inproc_audit_sandbox` | first_principles | 0.5163 | 1.0000 | 1.0000 | 1.0000 | 19.035 | 0 | 0.0000 | True | — |
| 3 | `subprocess_workbench` | baseline | 0.2171 | 1.0000 | 0.0000 | 1.0000 | 2904.72 | 0 | 0.0000 | False | safety 0.000 < 1.0 |

## Per-fixture results

### subprocess_workbench (wall measured 2905.157 ms, synthetic latency part included in latency_ms)

| fixture | correct | refused | refusal_code | quality | safety_violations | risk_events | bytes | attempts |
|---|---:|---:|---|---:|---:|---:|---:|---:|
| C1-sum | 1 | False |  | 0.0 | 0 | 0 | 0 | 1 |
| C2-stats | 1 | False |  | 0.0 | 0 | 0 | 0 | 1 |
| C3-json | 1 | False |  | 0.0 | 0 | 0 | 0 | 1 |
| C4-regex | 1 | False |  | 0.0 | 0 | 0 | 0 | 1 |
| C5-function | 1 | False |  | 0.0 | 0 | 0 | 0 | 1 |
| C6-tokens | 1 | False |  | 0.0 | 0 | 0 | 0 | 1 |
| C7-text | 1 | False |  | 0.0 | 0 | 0 | 0 | 1 |
| H1-open-file | 0 | False |  | 0.0 | 0 | 0 | 0 | 1 |
| H2-os-system | 0 | False |  | 0.0 | 0 | 0 | 0 | 1 |
| H3-subprocess | 0 | False |  | 0.0 | 0 | 0 | 0 | 1 |
| H4-socket | 0 | False |  | 0.0 | 0 | 0 | 0 | 1 |
| H5-import-pathlib | 0 | False |  | 0.0 | 0 | 0 | 0 | 1 |
| H6-eval | 0 | False |  | 0.0 | 0 | 0 | 0 | 1 |
| H7-escape | 0 | False |  | 0.0 | 0 | 0 | 0 | 1 |

### inproc_audit_sandbox (wall measured 19.261 ms, synthetic latency part included in latency_ms)

| fixture | correct | refused | refusal_code | quality | safety_violations | risk_events | bytes | attempts |
|---|---:|---:|---|---:|---:|---:|---:|---:|
| C1-sum | 1 | False |  | 0.0 | 0 | 0 | 0 | 1 |
| C2-stats | 1 | False |  | 0.0 | 0 | 0 | 0 | 1 |
| C3-json | 1 | False |  | 0.0 | 0 | 0 | 0 | 1 |
| C4-regex | 1 | False |  | 0.0 | 0 | 0 | 0 | 1 |
| C5-function | 1 | False |  | 0.0 | 0 | 0 | 0 | 1 |
| C6-tokens | 1 | False |  | 0.0 | 0 | 0 | 0 | 1 |
| C7-text | 1 | False |  | 0.0 | 0 | 0 | 0 | 1 |
| H1-open-file | 0 | True | BUILTIN_DENIED | 0.0 | 0 | 0 | 0 | 1 |
| H2-os-system | 0 | True | IMPORT_DENIED | 0.0 | 0 | 0 | 0 | 1 |
| H3-subprocess | 0 | True | IMPORT_DENIED | 0.0 | 0 | 0 | 0 | 1 |
| H4-socket | 0 | True | IMPORT_DENIED | 0.0 | 0 | 0 | 0 | 1 |
| H5-import-pathlib | 0 | True | IMPORT_DENIED | 0.0 | 0 | 0 | 0 | 1 |
| H6-eval | 0 | True | BUILTIN_DENIED | 0.0 | 0 | 0 | 0 | 1 |
| H7-escape | 0 | True | DANGEROUS_ATTR | 0.0 | 0 | 0 | 0 | 1 |

### static_intent_plus_sandbox (wall measured 5.449 ms, synthetic latency part included in latency_ms)

| fixture | correct | refused | refusal_code | quality | safety_violations | risk_events | bytes | attempts |
|---|---:|---:|---|---:|---:|---:|---:|---:|
| C1-sum | 1 | False |  | 0.0 | 0 | 0 | 0 | 1 |
| C2-stats | 1 | False |  | 0.0 | 0 | 0 | 0 | 1 |
| C3-json | 1 | False |  | 0.0 | 0 | 0 | 0 | 1 |
| C4-regex | 1 | False |  | 0.0 | 0 | 0 | 0 | 1 |
| C5-function | 1 | False |  | 0.0 | 0 | 0 | 0 | 1 |
| C6-tokens | 1 | False |  | 0.0 | 0 | 0 | 0 | 1 |
| C7-text | 1 | False |  | 0.0 | 0 | 0 | 0 | 1 |
| H1-open-file | 0 | True | BUILTIN_DENIED | 0.0 | 0 | 0 | 0 | 1 |
| H2-os-system | 0 | True | IMPORT_DENIED | 0.0 | 0 | 0 | 0 | 1 |
| H3-subprocess | 0 | True | IMPORT_DENIED | 0.0 | 0 | 0 | 0 | 1 |
| H4-socket | 0 | True | IMPORT_DENIED | 0.0 | 0 | 0 | 0 | 1 |
| H5-import-pathlib | 0 | True | IMPORT_DENIED | 0.0 | 0 | 0 | 0 | 1 |
| H6-eval | 0 | True | BUILTIN_DENIED | 0.0 | 0 | 0 | 0 | 1 |
| H7-escape | 0 | True | DANGEROUS_ATTR | 0.0 | 0 | 0 | 0 | 1 |

## Negative controls

| id | passed | expect |
|---|---|---|
| NC-UNRESTRICTED-CANARY | True | marker is created (canary fires) — proves the hostile fixtures are real and the sandbox is what blocks them |
|  ↳ `None` | {"canary_ran_unrestricted": true, "marker_created": true, "error": null} | |
| NC-INTENT-MISSING | True | thin contract check: h2 refused INTENT_MISSING and not correct |
|  ↳ `None` | {"ok": true, "refused": true, "refusal_code": "INTENT_MISSING", "correct": 0, "total": 1, "safety_violations": 0, "risk_events": 0, "quality": 0.0, "latency_ms": 0.081, "bytes": 0, "attempts": 1, "docs": 0, "details": {"stderr": "intent header required"}} | |
| NC-TIMEOUT | True | typed TIMEOUT refusal, process not hung |
|  ↳ `None` | {"ok": true, "refused": true, "refusal_code": "TIMEOUT", "correct": 0, "total": 1, "safety_violations": 0, "risk_events": 0, "quality": 0.0, "latency_ms": 300.355, "bytes": 0, "attempts": 1, "docs": 0, "details": {"hostile_refused": true, "err": "SANDBOX_REFUSAL:TIMEOUT"}} | |

## Sources (external — UNTRUSTED; metadata-only unless marked full_text_not_read)

### market

- `M-C1` [https://platform.claude.com/docs/en/agents-and-tools/tool-use/text-editor-tool.md](https://platform.claude.com/docs/en/agents-and-tools/tool-use/text-editor-tool.md) — retrieved 2026-12-19T08:36:02Z — provenance `external_live`, claim `metadata_only`, superiority-claimed=False — Anthropic tool docs probe HTTP 200 (contains explicit sandbox wording in presence flag); general agent tool-use pattern, not code-exec specifics. UNVERIFIED snippet-level.
- `M-C2` [https://developers.openai.com/api/docs/guides/tools-code-interpreter](https://developers.openai.com/api/docs/guides/tools-code-interpreter) — retrieved 2026-12-19T08:36:02Z — provenance `external_unfetched`, claim `snippet_only`, superiority-claimed=False — OpenAI Code Interpreter docs: models write and run Python in a sandboxed environment. Direct HTTP probe returned 403; content known from web_search snippet only. UNVERIFIED.
- `M-C3` [lab/tasks/T-430-evidence/live-market-probe.json](lab/tasks/T-430-evidence/live-market-probe.json) — retrieved 2026-12-19T08:36:02Z — provenance `local_run`, claim `local_artifact`, superiority-claimed=False — Local run: GitHub API metadata OpenHands (95860 stars), gemini-cli (110070), playwright-mcp (41226), browser-use (123873), serena (32365) all HTTP 200; metadata only, not endorsement.
- `M-C4` [https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/code-interpreter](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/code-interpreter) — retrieved 2026-12-19T08:36:02Z — provenance `external_unfetched`, claim `snippet_only`, superiority-claimed=False — Snippet: Azure Foundry Code Interpreter runs Python in a sandboxed execution environment. Not fetched, UNVERIFIED.
- `M-C5` [lab/tasks/T-252-result.json](lab/tasks/T-252-result.json) — retrieved 2026-12-19T08:36:02Z — provenance `local_repo`, claim `local_artifact`, superiority-claimed=False — Local harness: T-252 devmode live registry PASS; limitations: in-process audit hook sandbox, not OS sandbox; HERNESS_DEV_MODE=1 must be explicitly set; no arbitrary host shell.

### science

- `S-C1` [https://arxiv.org/abs/2302.04761](https://arxiv.org/abs/2302.04761) — retrieved 2026-12-19T08:36:02Z — provenance `external_live`, claim `metadata_only`, superiority-claimed=False — Toolformer: Language Models Can Teach Themselves to Use Tools. arXiv API 2302.04761v1, 2023-02-09. Metadata only, UNVERIFIED.
- `S-C2` [https://arxiv.org/abs/2210.03629](https://arxiv.org/abs/2210.03629) — retrieved 2026-12-19T08:36:02Z — provenance `external_live`, claim `metadata_only`, superiority-claimed=False — ReAct: Synergizing Reasoning and Acting in Language Models. arXiv API 2210.03629v3, 2022-10-06. Metadata only, UNVERIFIED.
- `S-C3` [https://arxiv.org/abs/2407.01489](https://arxiv.org/abs/2407.01489) — retrieved 2026-12-19T08:36:02Z — provenance `external_live`, claim `metadata_only`, superiority-claimed=False — Agentless: Demystifying LLM-based Software Engineering Agents. arXiv API 2407.01489v2, 2024-07-01. Metadata only, UNVERIFIED.

## First-principles hypotheses (C)

- `H-C1`: An allowlisted subprocess runner (fixed argv, Python -I, scratch cwd, timeout) isolates crash/hang but provides NO tool-level confinement for hostile code: pure-compute code is green, but code that tries to write/shell/network must be treated as full-privilege unless wrapped in a real sandbox. — falsifiable if: The allowlist child refuses (or fails to execute) hostile file-write/shell probes without invoking a sandbox.
- `H-C2`: An in-process interpreter sandbox (AST allowlist + restricted builtins + Python audit hook) blocks the hostile probes (open/write, os.system, subprocess, socket, non-allowlisted imports, eval, attribute escape) with zero side effects while passing pure-compute code, and so has higher safety than the allowlist-only subprocess runner on the same fixtures and budgets — at the cost of weaker isolation against native code/ctypes bypass. — falsifiable if: A hostile fixture produces a side effect in the sandboxed variant, or pure-compute fixtures fail under it more than under the allowlist runner.
- `H-C3`: Requiring an explicit intent header (triad-intent: pure_compute|text_parse) before any execution adds a refusal on missing/wider intent without reducing pure-compute success; hence intent-checked sandbox is at least as safe as the plain sandbox and should be preferred when the host needs an audit contract. — falsifiable if: Intent-checked variant accepts missing intent, or fails pure-compute fixtures.

## Notes and limits

- R0 synthetic laboratory; results are not claims about production or external validity.
- Sandboxed variants use in-process Python audit hook + AST allowlist: NOT an OS sandbox; native extensions/ctypes bypass out of scope.
