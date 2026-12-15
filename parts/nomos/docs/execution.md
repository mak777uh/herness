# Execution

A procedure module is the one part of the corpus that can be *run*. Its atoms are ordered steps,
each with activation conditions, and a step that runs provides the fact the next step may need
(`<action_class>_completed`).

```bash
$ nomos run model-erasure-procedure --fact request_received
run model-erasure-procedure -> completed  (4/4 steps)
  done    a1 verify_data_subject_identity
  done    a2 erase_personal_data
  done    a3 inform_data_subject
  done    a4 notify_third_parties
```

## What the runner decides

| question | rule |
|---|---|
| does a step run? | every condition of the step is in the fact set |
| what does a step provide? | `<action_class>_completed` |
| when is the run `completed`? | every step ran |
| when `partial`? | at least one step ran and at least one was skipped |
| when `blocked`? | no step ran |

The runner is deterministic and has no clock: deadlines ("within one month", "within 72 hours") are
stored in `note` and conditions, not in a temporal engine. That is a declared limitation, not an
oversight.

## Why it exists

`implements` proves that a procedure module *mentions* the duty's action class and the actor who owes
it. It does not prove that the procedure reaches the performance. `nomos run` closes that gap for the
cases the corpus can express: given the trigger, the erasure procedure performs the erasure; without
the trigger, nothing happens.

## What it does not claim

`NC-21`: a run is a simulation over encoded conditions. It is not a finding that the procedure was
lawful, that it was followed, or that the deadline was met. A run that ends `completed` would also end
`completed` for an unlawful procedure — the runner checks the encoding, not the law.

## Relation to Catala

Catala compiles a statute into a default-logic program with a proved compiler and then compares outputs
with the official implementation. Nomos does the small part of that which fits its model: it executes
the procedure modules a territory adopts, so that "this procedure implements this duty" is a claim with
a trace rather than a line of metadata. The proved-compiler part is out of scope and is not claimed.
