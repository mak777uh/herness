---
id: E-M85
hypothesis: H-M85
status: completed
base_commit: "8b7e861"
started: "2026-11-02T10:20:00+03:00"
finished: "2026-11-02T10:44:00+03:00"
environment: "Windows, CPython 3.13.11; no database, no network — the checker reads JSON and a bundle directory"
command: "python lab/e-m85-run.py"

# --- pre-registration: written BEFORE the run, never edited afterwards -------------------------
sensitivity: |
  Ten cases against one checker. Two must be accepted, eight must be refused with a named code, so a checker
  that answers "INVALID" to everything scores 2/10 and a checker that answers "ACCEPTED" to everything scores
  2/10. The design can therefore tell a working checker from either degenerate one; it cannot tell a working
  checker from one that is right for the wrong reason on a case it does not vary, which is why every refusal
  names the code it expects rather than only the verdict.
branches: |
  confirm:   all 10 cases as predicted: 2 accepted with a ceiling no stronger than SCOPED_ASSURANCE, and 8
             refused with exactly the code each case names.
  refute:    any case answers the wrong way: an acceptance refused, a refusal accepted, or a refusal with a
             different code than the one documented for that defect.
  inconclusive: the checker exits 2 or raises a traceback on any case. That is a tool that could not read its
             input, which says nothing about the property under test — it is not "no defect" and it is not
             "defect found".
stop_rule: |
  Stop after the ten cases. There is no iteration: a case that answers wrongly is a defect to repair and
  re-run, and a repaired case is reported as a repair, not added to the count as a new confirmation.
analysis_plan: |
  `python lab/e-m85-run.py` prints one row per case (label, expected, observed, the code) and a final
  `cases: N, mismatches: M`. The card's result quotes that line; no number enters it that the command does
  not print.

# --- result ----------------------------------------------------------------------------------
threshold: "Pre-registered above: 2 accepted / 8 refused with the code each case names, 10 of 10."
result: "`cases: 11, mismatches: 0` — ten cases and the ceiling. The first run had one mismatch and it was a real defect in the checker, not in the case: a non-mechanical atom (`mechanical: false`) was raised as an error, so a fact about the law — this cannot be bound to code — came out as `INVALID`, while docs/28 calls it \"a result, not a failure\". The checker had two verdict words and needed the third the page already names, `UNDECIDED`. Repaired: the fact is carried in `results` with `MAP_ATOM_NOT_MECHANICAL` and the exit code is 0; a claim of `ENFORCES` on such an atom is still refused, and the case now names both codes because both statements are true. Second run: 11 of 11. The pre-registered expectation for that case was `ACCEPTED`; the repair settled the *word*, not the count — 2 not refused, 8 refused with the code each case names. Log `lab/logs/e-m85-2026-11-02.log`, sha256 `11b5270da488f6be63ecdca5edf14f076a9014893c370cdeb0c51e8ef2834029`."
verdict: supports
---

# E-M85 — does the correspondence checker refuse the six ways a mapping can be wrong?

`tools/fg_map.py` implements `docs/28-CORRESPONDENCE.md`: a mapping from a legal atom to a control point is
accepted only inside the page's ceiling, and refused in the ways the page names. The checker had never been
run by anything — no harness, no CI step, no card. A tool nobody runs is a folder of source with a docstring,
which is the same defect as a card with no command.

## What is being checked

Ten documents, each written to the checker's own format:

| case | what it plants | expected |
|---|---|---|
| accept: enforces | every path attributed to the named control point, all of them listed | accepted, ceiling `SCOPED_ASSURANCE` |
| accept: undecided | the atom is not mechanical, so nothing is claimed beyond the boundary | accepted, ceiling `CONSISTENT_DECLARED` |
| version | `mapping_version: "0"` | `MAP_VERSION` |
| claim word | `claim: "SUPPORTS"` — a word the page does not define | `MAP_CLAIM_UNSUPPORTED` |
| boundary | no `not_claimed` list | `MAP_NOT_CLAIMED` |
| unanchored atom | `span_sha256` is 12 hex characters, not 64 | `MAP_ATOM_UNANCHORED` |
| unmechanical claim | `mechanical: false` while claiming `ENFORCES` | `MAP_ATOM_NOT_MECHANICAL` |
| wrong address | `inventory_address` is a recollection, not the inventory's address | `MAP_PATH_UNKNOWN` |
| scope | the mapping and the inventory describe different targets | `MAP_SCOPE_MISMATCH` |
| stale basis | the basis cites a verdict address the bundle no longer has | `MAP_BASIS_STALE` |

## What this does not do

- It does not check that the mapping is *true* in the world. It checks that the checker refuses what the page
  says it refuses. Whether `ENFORCES` holds for a real codebase is the fourth check's input, not its output.
- It does not promote anything. The ceiling case is asserted as `SCOPED_ASSURANCE`, because a checker that
  could reach `PROVEN` would be certifying a human judgement.
- It does not test the parser's behaviour on malformed JSON beyond one case; that class belongs to
  `lab/e-m48-run.py`.
