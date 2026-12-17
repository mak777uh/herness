# T-264 — OPT-024 fix: strict-only-number prompt exception (system/DONE conflict)

**Verdict: PASS.** Commit 0f9c19fc. Before: T-263 RED 070815/071244 runtime PASS, calls1, answer `44\n\nDONE 44 — …`, strict false; 063253 exact 44 true. T-264 root cause: main system_for and loopmod compose_prompt demanded DONE with path/line/quote, while `/ask` sets HS_DIRECT_PLAIN=1 and loopmod accepts plain-after-tools reply as final raw answer; the model combined plain 44 + DONE explanation. No post-hoc number extraction was used.

**Fix:** explicit strict-only-number exception added to `system_for` (core-rs/src/main.rs) and `compose_prompt` (core-rs/src/loopmod.rs): for explicit «Ответь только числом»/«только число», final answer is exactly one integer — no DONE, path, citation, explanation or service markers; evidence (total_lines/sha256/read meta) remains in tool/result and journal. Other tasks keep DONE; E-0197 prompt/instruction/check unchanged; HS_DIRECT_PLAIN/plain handling unchanged; gates/accept/READ_OUTPUT untouched.

**After (3 fresh temp E2E, rebuilt musl, lock free, no retries):**

| stamp | runtime | calls | seconds | answer | strict |
|---|---|---:|---:|---|---|
| 20261217-071944 | PASS | 1 | 7.0 | `44` | PASS |
| 20261217-072139 | PASS | 1 | 8.3 | `44` | PASS |
| 20261217-072338 | PASS | 1 | 5.0 | `44` | PASS |

Each row also has strict_evidence complete (file_id NOT-CLAIMED.md, operation line_count, count 44, digest cfc9…, complete true), strict_summary passed=1/failed=0, and journal meta shown_range [1,35] next_line36 total_lines44 digest_scope full_file complete true. Strict projection (T-263) remained active; runtime verdict/kind/raw answer preserved.

**Tests/authorization:** t264 Python 6/6, Rust prompt test 1/1; old claims 8/8, T-262 3/3, T-257 2/2; test_contracts 81/81; W03 9/9 local+clone; W18 14/14 clean-clone at 0f9c19fc; T157 8/8 local+clone; callgraph 0; seal 0; pointers 0; prereg 208 experiments/197 sensitivity. Sealed successor R19 E-0207 + carrier E-0206; loopmod checkout 304894/5645 sha256 294763d5…, LF blob 299249 b3827331…, main prompt digest b27a10e9…; accept b5a7c2f0; historical R1..R18 intact.

**Coverage/OPT:** M2 PARTIAL→PASS after 3/3 strict count; live coverage notes/evidence updated (copies in evidence). OPT-024 fixed-verify T-264 in herness-lab ISSUES. No active/sealed old contract/gates/accept weakening. Evidence: lab/tasks/T-264-evidence/; CI pending at finalize.
