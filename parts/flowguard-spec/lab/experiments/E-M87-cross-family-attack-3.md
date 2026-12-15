---
id: E-M87
hypothesis: H-M87
status: completed
base_commit: "991054d"
started: "2026-11-03T12:03:00+03:00"
finished: "2026-11-03T13:05:00+03:00"
environment: "Windows, CPython 3.13.11, rustc 1.99.1 (windows-gnu); five external model families on one provider"
command: "workflow with agent(prompt, {model}) over claude-haiku-5-5, gpt-6-luna, mimo-v2.6-flash, qwen3.8-flash, glm-5.3-flash; then the reproductions in lab/repro-*.py and python lab/e-m68-run.py"

# --- pre-registration: what was fixed before the run -----------------------------------------
sensitivity: |
  The question is "does the gate do what its page says", and the design can only answer it in one direction: a
  finding that reproduces is a defect, a family that returns nothing is indistinguishable from a family that
  found nothing. So the design detects defects that exist (a break either reproduces or it does not, mechanically)
  and cannot measure coverage — five families is a sample of models, not a sample of the attack surface. That
  asymmetry is stated here rather than in the result, because a "no findings" answer from two families must not
  be read as "no defects".
branches: |
  confirm:   at least one claimed finding reproduces under my own command, and its repair keeps the existing suite
             green — the gate was weaker than its page.
  refute:    every claimed finding fails to reproduce, or the repair of a reproduced one turns a must-pass control
             red (then the finding was a misunderstanding of intended behaviour).
  inconclusive: no family returns a finding at all. That is not "the gate is sound": it is a run that did not reach
             the effect, and it stays due for the next round.
stop_rule: |
  One round, one prompt, five families, no follow-up prompts. Stop when the findings are verified; a finding that
  does not reproduce is recorded as not reproduced and is not retried with a reformulated prompt.
analysis_plan: |
  `workflow` collects one structured answer per model; each claimed finding is re-run here as a command and kept
  only if the observed output differs from the page. The numbers in the card (20 claimed, 16 distinct, 9 closed,
  7 open) are counted from those answers and from `lab/repro-*.py` and `lab/e-m68-run.py`, not from prose.
threshold: "Pre-registered by the cadence gate (lab/cross-family-due.py): the files that decide verdicts changed, so one external attack is due. Every finding must be reproduced by me with a command before it is accepted; a break that reproduces is fixed and a guard keeps it closed. A finding that does not reproduce is recorded as not reproduced, never quietly dropped."
result: "Five families, three answered with findings, 20 claimed findings of which 16 were distinct and all 16 reproduced. Nine closed here: the role digest signed a different message than the page describes (non-ASCII text split the two cores, and floats too); separation of duties compared PEM text, so re-wrapping one key made one party two; a present-but-corrupt object was reported as MISSING_EVIDENCE where §5 says REPORT_BUNDLE_INCONSISTENT; a non-map `objects` crashed the tool with a traceback instead of refusing; inventory_digest and subjects were never checked against the objects map in the Rust core; trust was decided by PEM bytes, so a re-wrapped trusted key became untrusted; a claim declaring PROVEN could ride on a provenance signature with no consistency_verdict at all; and the exit codes contradicted docs/37 in both cores. Seven stay open with reproductions: the bundle verifier never compares claim.target_lock with the bundled inventory's target (both cores), `objects.<digest>.bytes` and `residual_risk` accept a wrong type and skip their checks (both), and fg_map's MAP_BASIS_STALE never runs the gate on the basis bundle. Verdict: supports — the gate was materially weaker than its own page, and the attack found it in an hour."
verdict: supports
---

# E-M87 — five families attack the gate; nine breaks closed, seven open with reproductions

The cadence gate (`lab/cross-family-due.py`) said an attack was due because the files that decide verdicts had
changed — mine, this week: the address anchor, the four role rules, the acceptance date, the Rust parity work. The
gate exists because those are exactly the changes that can quietly loosen a check.

One prompt, five families, no code visible except what a stranger would read: the fixture page, the refusal
catalogue, the correspondence page, and the tools. Claude-haiku and gpt-6-luna returned no findings; qwen returned
none; mimo returned 11 and glm 9, all 20 claimed as reproduced.

## What the attack found that I had not

The pattern is uncomfortable and worth stating plainly: **every finding is a place where the page is stricter than
the code, or where the two cores disagree while both look green on the ASCII-only fixture.** The fixture page is
normative, and it describes checks that were never implemented:

| finding | why it mattered |
|---|---|
| **The role digest was signed with `json.dumps`, not the canonical form** | The page §4 says the digest is over §2's bytes (`ensure_ascii=False`, ADR-0018 numbers). Any role statement with a non-ASCII character — a Russian acceptance — was signed over escaped bytes and verified by the Rust core over raw ones: Python accepted its own artifact, Rust refused it. Invisible on a bundle whose strings are all ASCII |
| **Separation of duties compared PEM text** | §6b says identity is the raw 32 bytes. Re-wrapping the same key at a different column count made one party two, so the party that verified a claim could also accept its risk. Both attackers wrote a negative control that does refuse, proving the rule works only when the files happen to be byte-identical |
| **A present-but-corrupt object was `MISSING_EVIDENCE`** | §5 reserves that code for absence; the corrupt case is `REPORT_BUNDLE_INCONSISTENT`. An agent reading `MISSING_EVIDENCE` fetches evidence that is already there and corrupt |
| **A non-map `objects` crashed the tool** | `AttributeError` with a traceback and no verdict. docs/37: "a failed check must produce a refusal with a code — never an omission". A crash and a refusal are the same exit code to a machine caller |
| **`inventory_digest` and `subjects` were unchecked in the Rust core** | §5: both must be keys in `objects`. The Rust core certified bundles whose declared evidence payload was absent |
| **Trust was decided by PEM bytes** | The mirror of the SoD bug: a trusted key re-wrapped by the claimant became untrusted — a false alarm, which is the other way a gate dies |
| **A `PROVEN` claim needed no `consistency_verdict` signature** | §3. The strongest level could ride on a provenance signature alone. Neither core read `claim.declared_level` during verification |
| **Exit codes contradicted docs/37 in both cores** | Refusals returned 2 and unreadable input returned 1 — the caller routes backwards in both directions, and the page claimed that exact defect had been fixed a day earlier |

## The three that were still open when this card was first written — now closed

They were recorded here rather than fixed in the same hour, because each needed a decision about the format rather
than a local patch. The decisions are in the code now, and each has a case that keeps it:

1. **The bundle verifier never compared `claim.target_lock` with the bundled inventory's `target_lock`** (§8b
   calls it "checked"; it needed no caller anchor). Both cores read the inventory object now and refuse with
   `TARGET_MISMATCH` — the one cross-file equality that is supposed to work without an out-of-band anchor.
2. **A wrong `type` deleted a check instead of triggering it**: `objects.<digest>.bytes` as a string skipped the
   size comparison, `residual_risk` as a string skipped the §8b set comparison, in both cores. Both refuse now,
   and the reason is stated as a type in the refusal.
3. **`fg_map`'s `MAP_BASIS_STALE` compared two hex strings and never asked the gate.** It runs
   `fg_bundle.py verify` on the basis bundle as a subprocess — a subprocess rather than an import, because the
   fourth check exists precisely so it is not the same code as the third. `E-M85` gained the case: a mapping over
   a corrupted bundle is `INVALID` with `MAP_BASIS_STALE`.

Closing (1) exposed a fourth thing worth naming: the refusal cap of three was applied in *insertion order*, so a
signature that fails because the address changed pushed the real cause out of the window. Blocking codes come
first now, in both cores — the page says "three errors, in the first blocking ring", and a ring is an order.

## What this does not do

- It does not make the gate trustworthy. Nine breaks closed in an hour means the surface is larger than the
  suite: the honest reading is that the page describes more than the code implements, and the differential only
  covers what it is given.
- It does not close the two-core divergence class. Every finding above was invisible to `E-M66`/`E-M68` because
  the sample fixture is ASCII, has no floats in role documents, and uses one key per role.
- It does not evaluate the models. Two families said nothing; whether that is thoroughness or vacancy is not
  measured, and the cost of a silent family is exactly a false negative.
