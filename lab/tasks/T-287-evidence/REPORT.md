# T-287 — EXTERNAL-USE-1 history bank (room-ui, 17.12.2026)

## Result

Owner decision 17.12 17:16 authorized **read-only** use of `C:/111/herness/intake/history.jsonl` for EXTERNAL-USE-1. Built:

- [`lab/reports/EXTERNAL-USE-1-HISTORY-BANK.md`](../../reports/EXTERNAL-USE-1-HISTORY-BANK.md)
- [`lab/reports/EXTERNAL-USE-1-HISTORY-BANK.json`](../../reports/EXTERNAL-USE-1-HISTORY-BANK.json)

History snapshot: **sha256 `e5c10f3714b3ed5c67ad612597262f5a10722868fd4bd89a4f82c7df23ee450e`**, 42 741 bytes, 41 rows. Hash before/after build and after verification is identical; history was only read, never written. No live LLM calls; no active root/GUI writes; no sealed/accept/loopmod/gates changes.

## History audit (important limitation)

- 41 rows → **18 unique task texts**.
- Only **10 unique substantive document/audit prompts** (H-U8…H-U17). All 10 are used as sources.
- The other 8 unique texts are greetings/typos/vague/synthetic probe repeats and were **excluded**: exact-count `Сколько строк в NOT-CLAIMED.md? Ответь только числом.` (7 occurrences), `привет` (5), `привеь` (2), `раскажи стих` (4), `найди все текстовые файлы` (1), `найди все` (1), `рр` (1), `шалом` (1). Their texts/answers are not copied into the bank.
- The owner said there were many real questions; history contains **10 distinct substantive prompts**, not 12+. To deliver 12 distinct entries with the protocol class mix, **3 entries are verbatim** (U02=H-U14, U03=H-U15, U06=H-U17) and **9 entries are explicit focused replacements** (`provenance=derived_replacement`). Each replacement keeps `original_text`, `original_group`, and `source.row/at/id`; no synthetic probe text is used and no source is invented.
- Dev sources (H-U13…H-U17) and holdout sources (H-U8…H-U12) are disjoint.

## Bank composition

12 distinct questions, **6 dev / 6 holdout**, each half **2 single / 2 cross / 1 missing / 1 ambiguous**; order alternates within each half.

| id | split | type | provenance | source group / row / at / id |
|---|---|---|---|---|
| U01 | dev | single | derived_replacement | H-U13 / 29 / 2026-12-16T20:13:52 / T-20261216T201323-1b2ec309 |
| U02 | dev | cross | verbatim_history | H-U14 / 30 / 2026-12-16T20:14:20 / T-20261216T201352-3314fff4 |
| U03 | dev | missing | verbatim_history | H-U15 / 31 / 2026-12-16T20:14:47 / T-20261216T201420-61f3a70f |
| U04 | dev | ambiguous | derived_replacement | H-U16 / 32 / 2026-12-16T20:15:09 / T-20261216T201447-9f1b5a68 |
| U05 | dev | single | derived_replacement | H-U16 / 32 / 2026-12-16T20:15:09 / T-20261216T201447-9f1b5a68 |
| U06 | dev | cross | verbatim_history | H-U17 / 33 / 2026-12-16T20:15:34 / T-20261216T201509-3de1bf9d |
| U07 | holdout | single | derived_replacement | H-U11 / 20 / 2026-12-16T19:52:00 / T-20261216T195154-43f827cf |
| U08 | holdout | cross | derived_replacement | H-U9 / 18 / 2026-12-16T19:51:47 / T-20261216T195111-9a279a83 |
| U09 | holdout | missing | derived_replacement | H-U9 / 18 / 2026-12-16T19:51:47 / T-20261216T195111-9a279a83 |
| U10 | holdout | ambiguous | derived_replacement | H-U10 / 22 / 2026-12-16T19:55:58 / T-20261216T195547-f922e69d |
| U11 | holdout | single | derived_replacement | H-U12 / 21 / 2026-12-16T19:52:06 / T-20261216T195200-74aa0946 |
| U12 | holdout | cross | derived_replacement | H-U8 / 16 / 2026-12-16T19:50:34 / T-20261216T195028-0b8f10d1 |

Each JSON question has `id`, `text`, `original_text`, `split`, `type`, `difficulty`, `provenance`, `source` (row/at/id/verdict + all occurrences), `expected_files`, `expected_missing_files`, acceptance criteria, and replacement explanation where applicable. All 12 sources have at/id present; all 10 substantive history prompt groups are used. Dev task specs: [`EXTERNAL-USE-1-D01`…`D06`] in JSON and MD, proposed only (`status=proposed_only_not_run`, `live_calls=0`); they are not executed and contain no holdout prompts.

## Replacements (large/ambiguous originals)

- **U01** ← H-U13: original is a two-document 10-item task; narrowed to README-only 5 working claims.
- **U04, U05** ← H-U16: original is a two-document 5+5 status table; U04 asks for ambiguous/disagreeing statuses, U05 is RECOVERY-only 3+2 table.
- **U07** ← H-U11: large VecDHT audit with absent optional files; narrowed to existing `PARTS-VECDHT-R3-R4.md` 3+2 claims.
- **U08, U09** ← H-U9: large quality/reliability audit with 10 risks/optional lab files; U08 is three-doc/5-risk cross; U09 is missing-lab-file focused.
- **U10** ← H-U10: large legal audit with vague `pinned parts nomos/lexspec`/provider scope; narrowed to proof-vs-unproven/ambiguity over two legal docs.
- **U11** ← H-U12: large 10-step strategic synthesis; narrowed to SELF-EXTENSION-MVP 3+2 table.
- **U12** ← H-U8: six-document big audit (table + 7 discrepancies + 5 cannot-claim); narrowed to three-doc 5-element table + 3 cannot-claim.
- **Verbatim:** U02=H-U14, U03=H-U15, U06=H-U17.

U03 missing target: `/mnt/parts/VecDHT/README.md` is absent from the room (history row 31 PASS says S10_NOT_FOUND/каталога нет). U09 missing targets: `/mnt/lab/ISSUES.md`, `/mnt/lab/tasks/board.json` are absent because `lab/room.json` copies only README, NOT-CLAIMED, docs, failures, runs/dump, history/gitlog. All other expected files exist under the room mapping (root README/NOT-CLAIMED, docs incl. STATUS).

## Tests / verification

- `build_bank.py` → `bank-validation.json`: **17 checks ok** (history untouched, rows/unique/substantive counts, 12 distinct, 6/6 split, 4/4/2/2 types, 6 dev specs, verbatim exact, original retained, source at/id, no synthetic probe text, secrets 0).
- `verify_bank.py` → `bank-verification.txt`: **39/39 ok**, including all source rows/at/id match original history rows, dev/holdout source groups disjoint, holdout absent from dev specs, room-manifest expected file availability/missing declaration matches, no secret-pattern hits.
- Secret scan: 10 patterns (keys/tokens/password/email/phone/private key) on all 12 text + original_text pairs → **0 hits, redactions=[]**. History answers not copied into bank.
- `syntax-check.txt`: py_compile rc0.
- Files: `history-snapshot.json`, `build-output.txt`, `history-hash-after.txt`.

## Limits / open decision

- Bank is **proposed, not run**. No live LLM/E2E calls; no active root/GUI writes; no deployment. Future dev runs require separate authorization, temp-only protocol, same snapshots/prompts for both methods, blind scoring; holdout not used for tuning until dev results frozen.
- 9 of 12 entries are **derived focused replacements**, not owner-verbatim wording; strict 12 verbatim substantive history questions do not exist (only 10 unique substantive prompts). If the lead requires only verbatim questions, history alone cannot supply 12 without counting synthetic/probe repeats. The bank keeps every original wording in `original_text` and flags replacements explicitly.
- `U03` missing behavior is inferred from room manifest + history row 31; no live room run in T-287.
- No change to EXTERNAL-USE-1 protocol/impact metrics; DB/STATUS etc not touched.
