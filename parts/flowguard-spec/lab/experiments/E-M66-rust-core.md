---
id: E-M66
hypothesis: H-M66
status: completed
base_commit: "d2108e6"
started: "2026-10-28T15:50:00+03:00"
finished: "2026-10-28T17:05:00+03:00"
environment: "Windows, rustc 1.99.1 (windows-gnu) + WinLibs UCRT 16.2.0, CPython 3.13.11"
command: "cargo test --offline && cargo build --offline in core-rs/ && python lab/e-m66-run.py"
threshold: "Pre-registered: the Rust core must build, pass its unit tests, reproduce the sample address 5336c02a… and both signatures, and then agree with the Python core on every mutation of the sample bundle. A disagreement is a defect in one of them and is fixed before the card is written."
result: "Built and adopted. The port: canonical JSON with recursive code-point ordering, the address, both message forms (v2 and the two v1 forms), Ed25519 verification, the level ladder as an enum, floors keyed to the printed level, and distinct-path counting over identifiers. Sixteen unit tests pass now (six at the time of this card), including the two that encode past defects: a level string with a trailing space is not a level, and one row relabelled eight times is one row. Against the sample: address 5336c02a… recomputed and matched, both signatures verified as v2. The differential found TWO REAL RUST BUGS on its first run - the port never hashed objects against their names, and it did not require a signature for every role - both closed. It also found a defect in the ARTIFACT: the sample was fg-bundle/2 while its acceptance was signed under the v1 message, so Python and Rust agreed on a reading that should never have been publishable. A rule now refuses a v1-bound acceptance inside a v2 artifact, and the sample was re-signed under v2."
verdict: supports
---

# E-M66 — the Rust core, and what the differential found on its first run

## What was installed

The Rust toolchain was present but unusable: the `windows-gnu` host could not link (`collect2.exe: error: ld
returned 1`), and cargo's own download path failed over schannel while the same URL worked from PowerShell.
`WinLibs UCRT 16.2.0` via winget fixed the linker; the 390 crates already cached made the offline build possible.

## What was written

`core-rs/`, ~600 lines, no dependency it does not use:

- **canonical JSON** with recursive code-point ordering, `,`/`:` separators, no trailing newline, UTF-8;
- **the address**, recomputed and compared with the manifest, which must be exactly 65 bytes;
- **two message forms** — v2 (`sha256("fg-bundle/2|" + address + "|" + role_digest + "|" + scope)`) and the
  two v1 forms — with the binding used reported, never substituted silently;
- **Ed25519** verification, PEM parsed by hand (SPKI's last 32 bytes) so the core has one fewer dependency;
- **the level ladder as an enum**, floors keyed to the printed level, and distinct paths counted by identifier.

Sixteen unit tests pass now (six at the time of this card, ten added by later rounds), two of which encode past defects as assertions: `"PROVEN "` is not `PROVEN`, and one row
relabelled eight times is one row.

## The two Rust bugs the differential found immediately

```
object byte flipped      python=False  rust=True     ← the port never hashed objects against their names
a signature deleted      python=False  rust=True     ← a role with no signature was not refused
```

Both are exactly the class the port was supposed to eliminate, which is the honest lesson: a language makes some
defects unrepresentable, not all of them. Both closed before the card was written; ten of ten mutations agree.

## The artifact defect it found

The sample bundle is `fg-bundle/2`, and its acceptance was signed with the **v1** message — the one that excludes
`accepted_scope`. Python and Rust agreed on that reading, which is why neither had flagged it: the artifact was
internally inconsistent in a way both implementations were willing to accept.

Now: a `risk_acceptance` bound under a v1 form inside a `fg-bundle/2` artifact is refused, and the sample was
re-signed under v2. Both cores report `{"demo": "v2", "owner": "v2"}` and `SIGNED_AND_CONSISTENT`.

## What this does not do

- It does not make the Rust core the only one. Two implementations that disagree are the cheapest oracle we
  have; the Python core stays as the reference and the differential stays in the ritual.
- It does not prove anything. `hax`/`Aeneas` remain a path, not a deliverable: "the core is in Rust" is a
  statement about affordances, not about theorems.
- It does not move the ceiling. A faster verifier of a claimant's document is still a verifier of that document.

## Revisited 2026-11-02 — the differential was comparing booleans, and that hid a split

Three repairs, all found by external audit findings M6 and M12 rather than by this experiment:

1. **The comparison is now over verdict strings.** It compared `verdict == "SIGNED_AND_CONSISTENT"`, a boolean,
   so it could see "accepted" versus "not accepted" and nothing else. The two cores had meanwhile grown two
   refusal words for one decision: Rust said `REFUSED`, Python said `INVALID`. Twelve of twelve cases passed
   while that was true, because a boolean cannot see a vocabulary.
2. **Both sides are asked the same question.** Python was called with `--expect-target` and Rust was not, so
   "signed and anchored" was being compared with "signed".
3. **The binary is resolved per platform.** `fg-core.exe` was written out in full, so this harness could not run
   on the Linux runner where the rest of the ritual is green; it printed `SKIPPED` there instead. A skip that
   reads as a pass is the defect class this project keeps finding (`docs/46-STACK.md`, "skipped is never
   reported as proven").

The bar is unchanged from the pre-registration above — *agree with the Python core on every case* — because the
bar was always "every case". What changed is the number of cases (10 → 12) and what a case may look at
(verdicts, not booleans). The two new cases are the anchors themselves: the Rust core gained `--expect-target`
and `--expect-address`, and a wrong target or a wrong artifact must be refused by both cores. It was not
pre-registered because it is a repair check made while fixing an audit finding, not a prediction; the log is
`lab/logs/e-m66-2026-11-02.log` and it is cited as a test, not as a discovery.

Both cores now say `INVALID` (see `docs/37-REFUSAL-CODES.md`, "Verdict words"), and the returning number follows
the exit-code table on the same page: 1 is a refusal, 2 is a tool that could not read its input.

## Second revisit, 2026-11-03 — two more questions, and a clock that is an input

Audit finding M10 said the acceptance's `valid_until` was decoration: `create` filled in a date, no verifier compared
it, and no code said "expired". Reading the clock inside `verify` would have repaired the symptom and broken the
property the artifact exists for, so `ADR-0020` made the date an input instead: `--as-of` on both cores, an
`acceptance` block reporting `{valid_until, checked, as_of}`, and `ACCEPTANCE_EXPIRED` when the caller's date is
after the acceptance's.

The differential grew the two cases that keep the cores equal on it — relied on before the expiry, relied on after —
so it is now fourteen cases, and the bar is unchanged: both cores, same verdict, same code. Fourteen of fourteen.
