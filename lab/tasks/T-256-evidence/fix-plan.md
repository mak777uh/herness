# T-256 — claim_citation path ambiguity: RED facts, fix plan, successor requirements

Status: **review / RED confirmed; no loopmod/main/accept/gates edits in T-256.**
Prereg: **E-0198** `lab/prereg/CLAIM-CITATION-PATH-R1.json` (sealed). Evidence: this directory.

## Current code facts (verified independently)

- Current HEAD at repro: `85407142bb3c58bc2fb406ef4c4692fcfcf8fd20`.
- `core-rs/src/loopmod.rs` sha256: `40341ac486ddc759474ec9bbaced12d60bab8612fa0afedc51bfb7d96fede1e7`.
- Audit file sha256: `43b1e2ec05b36c76fbd461f9de64f06b72d74c7cf7fe6761baf26f4cdc1aaf02`.
- Harness source `citation_harness.rs` sha256: `00395c7ceda5fbb3ccdadf4b969b5202c3d8dcb7385c256c167139f7f35336c5`.
- Harness is the exact current fragment extracted from loopmod.rs (Citation, guillemet_quotes, parse_citations, stem_of, stem_match, citation_touched, citation_verified_in, CiteOutcome, claim_citation) plus case driver; compiled with `rustc --edition 2021 -O`; no loopmod edit.
- RED outcome facts are in `RED-outcomes.txt` (16 cases). Key observed false-positive facts:
  - pair `read /mnt/a/report.md → 1: real text`; citation `a/report.txt:1 «real text»` → **Verified** (wrong extension);
  - citation `b/report.md:1 «real text»` → **Verified** (wrong directory);
  - citation `b/report.txt:1 «real text»` against `search /mnt report.md → /mnt/a/report.md:1: real text` → **Verified** (search too);
  - two sources `a/report.md` (real text) and `b/report.md` (other text): bare `report.md:1` → **Verified**, not ambiguous; explicit `b/report.md:1 «real text»` → **Verified** though quote belongs to `a/report.md`;
  - true + unanchored / unanchored + true / true + misquoted → **Verified** overall (first clean match ends; no per-citation outcomes);
  - wrong extension first plus misquoted second → **Verified** (first match hides second);
  - `other.md` → None; exact/relative/unique bare basename and bare stem aliases → Verified (allowed only under the unique/no-conflict rule in the plan).
- Causes in current code: `stem_of(path)` = basename before first dot; `stem_match` compares only stems; `citation_touched`/`citation_verified_in` use stem match; `claim_citation` returns on first verified clean candidate; detail formats the citation path, not a canonical path from the operation result.

## Required successor behavior (non-negotiable)

1. **Canonical path from the operation result.** Each candidate must carry the canonical path obtained from the tool operation (read/search result metadata or resolved from the call's normalized workspace path); do not derive identity from the model's cited spelling. `read` currently lacks path in result text; successor must record the canonical resource/path (for example in the pair's operation metadata) or resolve from normalized call + room root, without changing evidence semantics. Search already includes paths, normalize them under the room root too.
2. **Full normalized path comparison.** Normalize absolute/relative under the room root; compare the full canonical path. Explicit directory or extension conflict means wrong source (e.g. `report.txt` ≠ `report.md`; `b/report.md` ≠ `/mnt/a/report.md`). Abbreviation (basename/stem, e.g. p01↔p01.md) is allowed only when exactly one candidate matches and there is no conflicting explicit component. No first-match shortcut.
3. **Ambiguity.** Multiple matching canonical sources for an under-specified citation, or an explicit path that contradicts the citation, produces `ambiguous`/`wrong_source`/`misquoted`; never `verified`. A correct explicit `b/report.md` still verifies against b's result.
4. **Per-citation outcomes.** Return an outcome for every citation (`verified`, `misquoted`, `unanchored`, `ambiguous`, `wrong_source`, plus existing `partial` S15 semantics). `done_verdict`/claim closure requires every required citation verified: `10 пунктов с источниками` requires 10 independently verified citations; partial/misquoted/ambiguous/unanchored/wrong_source never make done. Keep old `any_anchored` only as a clearly separated legacy compatibility surface; do not use it for the new all-required decision.
5. **Independent expectations.** Successor tests must be hand-authored from the table in E-0198 (cases 01–16), not computed by the same helper; include true+false order both ways, explicit b with quote from a, wrong extension/dir, search wrong extension, and an all-required multi-citation positive/negative. Preserve all old tests; no gates/thresholds/allowlist/accept weakening.
6. **Partial S15.** Existing partial-scan semantics stay partial, never done; per-citation outcomes must keep the partial distinction.

## T-256 scope / next decision

- T-256 does **not** edit `core-rs/src/loopmod.rs`, main, accept, or gates. No successor implementation is attempted here.
- Lead to assign a separate successor task/process with E-0198 prereg; successor must first keep the independent RED harness reproducible, then implement canonical-path capture + per-citation outcomes + focused tests, and obtain independent review before gates/accept integration.
- No active/sealed changes in T-256; only lab evidence/prereg and task/issue bookkeeping.
