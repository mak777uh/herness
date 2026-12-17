# T-256 — citation path ambiguity: independent RED + successor prereg (no loopmod edit)

**Scope / hashes:** current HEAD `85407142bb3c58bc2fb406ef4c4692fcfcf8fd20`; `core-rs/src/loopmod.rs` sha256 `40341ac486ddc759474ec9bbaced12d60bab8612fa0afedc51bfb7d96fede1e7`; audit(3).md sha256 `43b1e2ec05b36c76fbd461f9de64f06b72d74c7cf7fe6761baf26f4cdc1aaf02`; harness source sha256 `00395c7ceda5fbb3ccdadf4b969b5202c3d8dcb7385c256c167139f7f35336c5`. Harness = exact extracted current loopmod.rs fragment + case driver, `rustc 1.99.1 --edition 2021 -O`. `scope-check.txt`: `git diff` loopmod/main/accept/accept_finish/accept-run empty — **no edits**.

**RED facts (`RED-outcomes.txt`, 16 cases):**

| case | citation | current outcome |
|---|---|---|
| 01 unique exact abs | `/mnt/a/report.md:1 «real text»` | Verified |
| 02 unique relative | `a/report.md:1 «real text»` | Verified |
| 03 unique bare md | `report.md:1 «real text»` | Verified |
| **04 wrong extension** | `a/report.txt:1 «real text»` | **Verified (false source)** |
| **05 wrong directory** | `b/report.md:1 «real text»` | **Verified (false source)** |
| 06 other.md | `other.md:1 «real text»` | None |
| 07 bare stem alias | `report:1 «real text»` | Verified (unique alias) |
| **08 ambiguous two same stems** | `report.md:1 «real text»` | **Verified (should be ambiguous)** |
| **09 explicit b, quote from a** | `b/report.md:1 «real text»` | **Verified (wrong source)** |
| 10 explicit b correct quote | `b/report.md:1 «other text»` | Verified |
| 11 true then unanchored | `a/report.md:1 …` + `other.md:1 …` | Verified only (first match) |
| 12 unanchored then true | `other.md:1 …` + `a/report.md:1 …` | Verified only (first match) |
| 13 true + misquoted same path | `a/report.md:1 «real text»` + `… «wrong quote»` | Verified only |
| **14 wrong ext then misquoted** | `a/report.txt:1 …` + `a/report.md:1 «wrong quote»` | **Verified (first match hides misquote)** |
| **15 search wrong ext** | `b/report.txt:1 …` against search `/mnt/a/report.md:1: real text` | **Verified (false source)** |
| 16 two exact citations | `a/report.md:1 …` + `b/report.md:1 …` | Verified only (first only) |

**Cause:** `stem_of`/`stem_match` compare basename before first dot; `citation_touched`/`citation_verified_in` use stem match; `claim_citation` returns on first clean match; detail formats the cited path, no canonical result path.

**Prereg E-0198** `lab/prereg/CLAIM-CITATION-PATH-R1.json` (sealed; registry 199; 188/188 sensitivity rc0): hand-authored independent expectation table 01–16; canonical path from operation result; full normalized path compare; p01↔p01.md only unique/no-conflict; ambiguous/wrong_source/misquoted/unanchored/partial never verified; per-citation outcomes; all-required verified for done (10 points → 10); independent tests; no gate changes. **Plan & successor requirements** in `fix-plan.md`.

**Decision:** T-256 is review/RED/prep only; no loopmod/main/accept/gates edit. Lead should assign a separate successor task/process with E-0198; successor must keep RED reproducible and add canonical path capture + per-citation outcomes + independent tests + review before integration. No active/sealed changes.
