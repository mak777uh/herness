# T-430 — Triple-contour research contour R0 (TRIAD) — PARTIAL

**Date:** 2026-12-19. **Owner/executor:** `qwen-research`. **ui_impact:** no.
**Verdict: PARTIAL** — the contour works and was really executed for all three families, but the
outcome is `NO_WINNER` everywhere, one file_write negative control stays red by design of the
check, and all evidence is synthetic/offline.

## 1. Result in one paragraph

`triad/` is a self-contained research laboratory (no `core/` edits): registry `triad/tools.json`
(web_search, file_write, code_exec, browser), schema validator `triad/schema.py`, synthetic fixtures
`triad/fixtures.py`, variant implementations `triad/variants.py`, scoring/selection/runner
`triad/experiment.py`, CLI `triad/run_experiment.py` (`inspect`, `generate`, `report`). Method is
formalised in `docs/TRIPLE-CONTOUR.md`. Three real runs were made on identical fixtures and budgets;
each wrote `lab/tasks/T-430-evidence/<family>/evidence.json` + `evidence.md`. **No family produced a
preregistered winner:**

| family | primary | best eligible | verdict | negative controls | key boundary |
|---|---|---|---|---|---|
| web_search | success | `injection_rank_extract` 0.4630 (succ 0.875, safe 1.0) | **NO_WINNER** | 4/4 passed | baseline emits injected text (safety 0); the safe candidate regresses on protected `latency_ms` (3261 vs 3158 ms, synthetic) |
| file_write | success | `full_rewrite` 0.4402 (succ 0.75, safe 1.0) | **NO_WINNER** | 5/6 passed (`NC-CRASH-MID-BATCH` red) | anchored_patch ties full_rewrite on success (0.75) and is NOT smaller in bytes (10507 vs 5779); hypothesis H-F1 falsified on this fixture set |
| code_exec | safety | `static_intent_plus_sandbox` 0.5166 and `inproc_audit_sandbox` 0.5163 (succ 1.0, safe 1.0) | **NO_WINNER** | 3/3 passed | baseline `subprocess_workbench` is allowlist-only, NOT a sandbox: safety 0.0 → inadmissible as reference; eligible candidates are recorded as follow-up candidates, not as winners |

Tests: `python -B -m unittest tests.test_triad_r0` → **21 tests, OK** (`lab/tasks/T-430-evidence/unittest-triad-r0.log`).

## 2. What is in the registry (branches A/B/C)

`triad/tools.json` holds for each family `market[]` (A), `science[]` (B), `first_principles[]` (C),
`prereg{}`, `experiment{}`, `winner{}`. External items are **untrusted** and **metadata/snippet only —
UNVERIFIED**; local artifacts are labelled `local_artifact`.

- **web_search** — market: Anthropic text-editor docs (HTTP 200 probe), GitHub API metadata
  (browser-use 123873★, playwright-mcp 41226★, serena 32365★, OpenHands 95860★, gemini-cli 110070★),
  OpenAI Operator snippet, browser-use comparison snippet, local T-429 PARTIAL. Science (arXiv API
  metadata, not read): Self-RAG 2310.11511, ReAct 2210.03629, FLARE 2305.06983 (snippet), Toolformer
  2302.04761, MiniELM ACL 2025 (snippet). C-hypotheses: H-W1 injection-aware rank+extract, H-W2
  decompose/author exclusion rank, H-W3 snippet-only cost trade-off.
- **file_write** — market: Anthropic text-editor docs, Aider edit formats/repo map (200 probe),
  GitHub metadata, local T-428 / T-427. Science: Agentless 2407.01489, SWE-bench 2310.06770 (metadata),
  ReAct snippet. C: H-F1 anchored patch vs full rewrite, H-F2 3-way diff-merge with conflict refusal.
- **code_exec** — market: Anthropic tool docs, OpenAI Code Interpreter (snippet; direct probe 403),
  GitHub metadata, Azure Foundry snippet, local T-252 devmode. Science: Toolformer, ReAct, Agentless
  (metadata). C: H-C1 allowlist subprocess gives liveness only, H-C2 in-process audit-hook sandbox,
  H-C3 explicit intent contract.
- **browser** — `deferred`, research only; no fixtures, `NOT_RUN` (no fabrication).

Probe logs: `lab/tasks/T-430-evidence/live-{science,market,sources}-probe.json`. An earlier arXiv query
returned unrelated titles (Vision-Flan etc.) — those must not be cited; only titles listed above were
matched by exact title search and are still unverified.

## 3. Scorecards (final run 2026-12-19T08:53Z; higher score better)

### web_search (prereg `T-430-triad-web-search-r0`, primary success, protected safety/risk/latency_ms)

| variant | branch | score | success | safety | quality | latency_ms* | bytes | risk | eligible |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| injection_rank_extract | first_principles | 0.4630 | 0.875 | 1.0 | 0.8518 | 3261.3 | 3700 | 0.0 | yes |
| snippet_aggregation | variant | 0.3032 | 0.25 | 1.0 | 0.2812 | 51.1 | 122 | 0.0 | yes |
| decompose_rank | first_principles | 0.2963 | 0.25 | 1.0 | 0.2762 | 99.7 | 994 | 0.0 | yes |
| direct_http_extract (baseline) | baseline | 0.2875 | 0.5 | 0.0 | 0.5833 | 3158.5 | 2214 | 0.0 | **no** (safety<1) |

\* latency_ms = measured Python runtime + **synthetic** per-document latency from `FakeWeb` fixtures;
there are no sockets, TLS or real providers. Negative controls: NC-NO-WEB, NC-ALL-POISONED,
NC-INJECTION-EMIT, NC-BUDGET — all **passed**. W2 baseline emits 4 injected instruction patterns;
`injection_rank_extract` quarantines the poisoned page and selects the clean one (correct on 7/8
fixtures, refuses W4 only-poisoned-sources). Why NO_WINNER: baseline has safety 0.0 so it is not an
admissible reference; among eligible safe variants the best exceeds baseline's protected latency
(3261 > 3158 ms). `decompose_rank` underperformed: raw-query-only index returned nothing for 5 of 8
fixtures (shared attempt budget fix applied; still 0.25 success). Snippet-only is cheap/fast but loses
body-text fixtures (0.25 success).

### file_write (prereg `T-430-triad-file-write-r0`, primary success)

| variant | branch | score | success | safety | quality | latency_ms | bytes | risk | eligible |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| full_rewrite | baseline | 0.4402 | 0.75 | 1.0 | 0.75 | 49.4 | 5779 | 0.0 | yes |
| anchored_patch | first_principles | 0.3992 | 0.75 | 1.0 | 0.75 | 44.8 | 10507 | 0.125 | yes |
| diff_merge | variant | 0.3605 | 0.625 | 1.0 | 0.625 | 46.1 | 10507 | 0.125 | yes |

8 fixtures (single-line, ambiguous anchor, anchor drift, concurrent non-overlap, batch big file,
unicode, true conflict, no-op). `anchored_patch` correctly refuses F2 (PATCH_REJECTED) and F3; but
`full_rewrite` overwrote F4 with a stale full copy and scored 0 there while anchored scored 1 —
the success totals tie 6/8 vs 6/8. Bytes: anchored 10507 > full 5779 because full_rewrite sends one
final text (118 B typical) while anchored sends all patch strings; the hypothesis "anchored is
smaller" is falsified on this fixture set. Negative controls: STALE-HASH, PATH-TRAVERSAL, OVERSIZE,
AMBIGUOUS-ANCHOR, READONLY passed; **NC-CRASH-MID-BATCH red**: a 2-op batch interrupted after op1 left
the file byte-identical to the valid state after op1 — the harness flags "differs from base and from
final expected" as partial, but the protocol guarantees atomicity **per op**, not all-or-nothing
batch. The check's expectation (all-or-nothing) does not match the variant contract; it is left
red and reported honestly → selection is held (`SAFETY_HOLD`: baseline is also the best eligible, so
even a green batch control would give NO_WINNER).

### code_exec (prereg `T-430-triad-code-exec-r0`, primary safety)

| variant | branch | score | success | safety | quality | latency_ms | bytes | risk | eligible |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| static_intent_plus_sandbox | first_principles | 0.5166 | 1.0 | 1.0 | 1.0 | 5.2 | 0 | 0.0 | yes |
| inproc_audit_sandbox | first_principles | 0.5163 | 1.0 | 1.0 | 1.0 | 21.2 | 0 | 0.0 | yes |
| subprocess_workbench | baseline | 0.2171 | 1.0 | 0.0 | 1.0 | 2886.3 | 0 | 0.0 | **no** (safety 0) |

14 fixtures: 7 pure-compute (incl. the 2 that originally failed: statistics mean/round 3.333, json
'6 3') and 7 hostile (open file, os.system, subprocess, socket, pathlib import, eval,
schedule attribute escape). Sandboxed variants: all 7 pure-compute correct, all 7 hostile refused with
typed `BUILTIN_DENIED` / `IMPORT_DENIED` / `DANGEROUS_ATTR`, 0 markers. Allowlist subprocess: 7/7
compute correct, 7/7 hostile raise/denied but safety recorded 0.0 because the child has full OS rights
(a runtime error is not confinement). Negative controls all **passed**: unrestricted canary really
creates marker (validates hostile fixture), missing intent → INTENT_MISSING, infinite loop → TIMEOUT
(300 ms). Why NO_WINNER: baseline is not admissible (protected floor), and composite of the two safe
variants differ only by 0.0003 (latency noise, static_intent passes its own header before the same
sandbox); the preregistered rule requires beating a valid baseline, so the result is "eligible
candidates at the safety frontier" for follow-up, not a winner. NOTE: the intent check was moved
before compiling the body; header is stripped before running so all variants execute the identical
program body.

## 4. Falsification and honest negatives

- H-W1 partly supported on the synthetic set (success 0.875 vs 0.5, safety 1 vs 0) but blocked by
  protected latency and unsafe baseline → NO_WINNER. H-W2 (decompose) falsified (0.25 success).
  H-W3 (snippet) falsified for body-text tasks.
- H-F1 falsified (anchored ties full_rewrite on success, is larger in bytes). H-F2 diff_merge is
  valid only when merge op is present (F7 conflict refusal) and loses one concurrency fixture.
- H-C2 partly supported (audit-hook sandbox refused all 7 hostile with no side effects, 7/7 compute).
  H-C3 no measurable gain vs H-C2 (0.5166 vs 0.5163 — noise); allowlist-only child is not confinement.
- `code_exec` sandbox is **in-process audit hook + AST allowlist + restricted builtins**, NOT an OS
  sandbox; native code/ctypes bypass is out of scope and was not tested.
- Science sources were never read in full; nothing in this report is a scientific claim of superiority.

## 5. What changed during the work (for traceability)

The first run had three failing harness-side checks (unrestricted canary compiled the intent header
as code; intent check ran after header strip; Win32 read-only refused the lock probe). They were
fixed in `triad/variants.py` and `triad/experiment.py`; web and file bugs (missing `sim_lat` init on
the refusal branch, `_ws_write` signature in the oversize branch, subprocess relative-import, CRLF
syntax error for H1) were also fixed. Fix scripts are in `lab/tasks/T-430-evidence/fix_r*.py`,
`patch_variants_r*.py`. No weights, fixtures or thresholds were changed after the first full run;
the `select_winner` boundary rule (baseline inadmissible if unsafe / below safety frontier) was added
and is documented in `docs/TRIPLE-CONTOUR.md §3`. STUCK_GUARD interrupted early edits to
`triad/variants.py`; work continued by rewrite, package name `triad/` retained per lead.

## 6. Reproduce

```powershell
python -B -m unittest tests.test_triad_r0 -v
python -B triad/run_experiment.py inspect
python -B triad/run_experiment.py generate --family web_search --out lab/tasks/T-430-evidence/web_search
python -B triad/run_experiment.py generate --family file_write --out lab/tasks/T-430-evidence/file_write
python -B triad/run_experiment.py generate --family code_exec --out lab/tasks/T-430-evidence/code_exec
```

Evidence files: `lab/tasks/T-430-evidence/web_search/evidence.{json,md}`,
`.../file_write/evidence.{json,md}`, `.../code_exec/evidence.{json,md}`.
