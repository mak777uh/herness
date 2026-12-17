# T-261 — truncated read digest: independent RED + successor plan

Status: **review / RED confirmed; no loopmod/main/accept/gates edits in T-261.**
Prereg: **E-0202** lab/prereg/READ-DIGEST-SCOPE-R1.json (sealed). Evidence: lab/tasks/T-261-evidence/.

## RED facts (current HEAD f9b3e43d, loopmod after T-257)

- HEAD at RED: `f9b3e43d1261f17dda86c76a0f596c18e83aa1e6`.
- `core-rs/src/loopmod.rs` sha256: `02c58bdb87e9a75219f08c0e3726f7fed9e358ae72b7d7f25bd12ec832d0dcf9` (same T-257 loopmod; no edits in T-261).
- `NOT-CLAIMED.md`: 17105 bytes, 44 LF lines (no CRLF); full sha256 first 16 = `cfc9b03cbe0dc30f`.
- Independent Python model in `read_digest_model.py` mirrors the current read loop: line hash update happens **before** the `out.len()+rendered.len()>READ_OUTPUT` check and `break`; `total` counts only bytes/lines read through the break; `from>1` reaching EOF sets the same "файл прочитан целиком" message even though prior lines were not shown.

| read from | shown_range (model) | lines hashed | digest first 16 | current claim |
|---:|---|---:|---|---|
| 1 | 1–35 | 1–36 | `82e8b3baec99cd15` | truncated; digest covers unshown line 36 |
| 36 | 36–42 | 1–43 | `155cd9638849edb9` | truncated; digest covers unshown line 43 |
| 43 | 43–44 | 1–44 | `cfc9b03cbe0dc30f` | says "файл прочитан целиком" though lines 1–42 not shown |

All three match the audit table. Additional RED cases in `RED-read-digest.json`:

- **Third invisible line changed:** changing only line 38 (third line after shown 1–35) leaves current digest `82e8b3baec99cd15` unchanged, while the full file digest changes to `81cc5a12ff5156f0` — current digest is not a full-file identifier.
- **No trailing LF:** from=1 still shows 1–35 and hashes 1–36 with `82e8…`; last line has no LF and total is only 36 at break.
- **CRLF:** from=1 shows 1–35, hashes raw CRLF bytes through line 36; digest `5e8e032dc848daa4`; displayed line strips CR.
- **Empty:** total_seen 0, no shown range/digest/metadata; current message only.
- **Tail read error before fit (line 20):** returns error, no output/digest.
- **Tail read error after break (line 37):** current loop breaks at line 36 and **never reads** line 37; returns truncated success and misses the error.
- **Long line first:** hashes line 1 then returns `K4_RESOURCE_LIMIT` error; no output.
- **Long line after prefix (lines 1–2 shown):** shows 1–2, hashes long line 3 before failing fit and sets next=3; digest includes unshown long line.
- **Different start (2):** shows 2–35; digest still prefix `82e8…` if break.
- `scope-check.txt`: `git diff` for loopmod/main/accept/accept_finish/accept-run is empty (no edits).

## Required successor behavior / plan (E-0202)

1. **Window vs scan separate.** Keep READ_OUTPUT and formatting unchanged (8 KiB); when the next rendered line would exceed it, do not append it; set `shown_range` to lines actually emitted and `next_line` to the first unshown line. Then continue reading the already opened bounded stream to EOF **without formatting/allocating line content**, updating `total_lines` and the digest for every raw byte. On a read/UTF-8 error before or after window, return an error and never mark complete/full digest.
2. **Fields (all separate, explicit):**
   - `shown_range`: `[first, last]` actual visible lines, `null` if none. Never imply lines before `from` were shown.
   - `next_line`: first unshown line after the shown window (`36` for 1–35, `43` for 36–42), `null` (or total+1) when shown through EOF.
   - `total_lines`: physical line count through EOF (no trailing LF last line counts; CRLF counts one line per LF; empty=0; long line counts; if tail read error, unknown/null rather than partial count claimed as total).
   - `digest_scope`: `full_file` only when every file byte through clean EOF was hashed; `none`/`prefix_1..N` for error/partial; never label prefix as full. Full digest must equal sha256 of file bytes (NOT-CLAIMED first16 `cfc9b03cbe0dc30f`) regardless of window/start.
   - `complete`: true only for clean EOF scan/digest+total completion; it does **not** mean the model saw all text. Presentation must say shown lines (`shown_range`) and must not say "файл прочитан целиком"/"модель видела весь текст" unless `shown_range == [1,total_lines]`.
3. **Boundary cases required:** third invisible line changes full digest; no trailing LF; CRLF raw bytes in digest; empty file total 0; tail read error before fit and after window both surfaced; long line never emitted/hashed as shown (error if first line too long, else stop formatting at that line and scan tail); different start 1/2/36/43; full digest same for unchanged file. Add independent golden tests, not computed by same implementation; keep old read/claim/S15 tests; no gates/accept changes.
4. **Cost/security:** use existing opened stream and MAX_FILE bound; no out growth beyond READ_OUTPUT, no new permissions/tools; measure large-file/tail cost in successor; report cost separately. Do not materialize the whole file in memory.
5. **T-261 scope:** no loopmod/main/accept/gates edits; no active/sealed changes; only RED/prereg/plan/evidence. Successor needs separate task/process and must not treat E-0202 as authority for unrelated changes.
