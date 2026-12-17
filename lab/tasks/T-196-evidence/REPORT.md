# T-196 — adopt E-0197 for canonical count question h-count-not-claimed

**Canonical change:** `канонический банк в herness-lab (вне repo)` question `h-count-not-claimed` adds `instruction` (exact E-0197 suffix) and `instruction_prereg: E-0197`; prompt and check (`number_file`, `file: NOT-CLAIMED.md`, `strict_only_number: true`) unchanged. `e2e-headless.ps1` appends the field for -Suite and default/hourly exact-prompt match; `lead E2E runner в herness-lab (вне repo)` uses `build_prompts()`; repo helper `lab/e2e_instruction.py` validates only count has instruction, suffix once, no `44` leak, criteria unchanged. Tests `t196_count_instruction_cases.py` 14/14 incl negatives + test_contracts case; canonical bank validates.

**Small before/after (default 3 tasks, temp 8792/8797+lock, boot 4254 vs 4385 normal, profile):**
| run | привеь | стих | count | count calls | count tools |
|---|---|---|---|---|---|
| before | PASS 3.5s | PASS 4.1s | PASS 12.0s | 4 | list, read1, read36, read43 |
| after | PASS 4.3s | PASS 4.8s | PASS 10.3s | 3 | read1, read36, read43 |

Before count answer `44`; after `44 — …` (number present; number_file result ok, strict_only_number flag false in this sample — existing check unchanged, same explanation pattern as T-195 candidate; no gate weakened). Controls PASS both. Suffix appears in after task prompt once.

**Result:** E-0197 adopted; count 4→3 tool calls, 12.0→10.3s PASS/44; remaining 3 read chunks inherent to 8KiB READ_OUTPUT (`loopmod.rs`); further reduction needs loopmod/read (out of scope). OPT-023 remains OPEN for further work; M1 NOT MET; G2 E-0195 unchanged. CI 895f2cd run 49941858898 success; 43645a1 success; T-196 CI pending. Root guard false, lock free; only active room 8791; no 8792/8797/qemu; active GUI 31092 untouched; no sealed/room/W03/W18/accept/gates changes.
