# T-262 — E-0202 read digest scope/full EOF scan: implementation plan

Prereg E-0202: lab/prereg/READ-DIGEST-SCOPE-R1.json (sealed before T-262).
T-261 RED: lab/tasks/T-261-evidence/ (visible 1–35 digest covered 1–36 etc.).
Scope: loopmod read + tests; W03 R18/carrier E-0203+E-0204 + W18/T157 pins for the loopmod change; no accept/gates/READ_OUTPUT changes; no active.

## Contract implemented

- Keep the 8 KiB READ_OUTPUT window and the shown line format (`N: text\n`); after the first line that would not fit, stop formatting/appending, but continue reading the already-opened bounded stream (BufReader on the read_beneath-granted file, MAX_FILE bound) until EOF.
- Validate UTF-8 for every scanned line; on read/UTF-8 error return an error (`не прочитать` / `S12_ENCODING`) — no success, no full_file/complete claim.
- Hash every raw line chunk (`hasher.update(&bytes)`) through EOF, including trailing CR/LF and a final line without LF; count physical lines through EOF (`total_lines`), including lines before `from` and lines after the shown window.
- Long line: if it is the first line and has nothing shown, keep the existing K4_RESOURCE_LIMIT error; if a non-empty prefix is shown, never emit the long line, set next_line to its number, continue scanning tail for total/digest.
- Metadata footer (separate from shown text, compact JSON after `meta:`):
  `shown_range` [first,last] actual shown lines or null; `next_line` first unshown line or null when shown through EOF; `total_lines` through EOF or null on error (successful path only); `digest_scope` `"full_file"` only after a clean EOF scan of every byte; `complete` `true` only for clean EOF scan/digest+total completion, NOT a claim that the model saw all lines.
- Existing `sha256:16hex` remains (derived from full-file digest now); footer remains compact so old output-length test (`<= READ_OUTPUT+200`) passes. No "файл прочитан целиком" message when from>1; for from>1 use shown range/`начало файла не показано`.
- T-261 golden target for NOT-CLAIMED.md (17105 bytes, 44 lines): from 1 shown 1–35, next 36, total 44, full digest cfc9b03cbe0dc30f; from 36 shown 36–42, next 43, total 44, same full digest; from 43 shown 43–44, next null, total 44, same digest, no whole-file claim. Third invisible line (38) change must change digest.
- Boundary tests: no trailing LF, CRLF raw bytes, empty total 0 + empty sha, start past EOF, long line first/after prefix, invalid UTF-8 after window, large no-LF tail; cost probe 1 MiB/16384 lines measured.
- Preserve old read/claim/S15 tests; no prompt/gates/accept/loopmod unrelated changes.
- W03 successor R18 (E-0204) + carrier E-0203 authorize only this loopmod change; old R1..R17 and accept.py remain unchanged; W18 pins/T157 helper/docs/callgraph updated; CI green.
