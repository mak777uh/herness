# 020 — Running a procedure: the trace behind "implements"

**Claim.** A procedure module can be executed against facts, and the run either reaches the performance
or reports exactly which condition blocked which step. `implements` says the procedure is about the
duty; `nomos run` shows that it gets there.

**Evidence.**

```
$ nomos run model-erasure-procedure --fact request_received
run model-erasure-procedure -> completed  (4/4 steps)
  done    a1 verify_data_subject_identity
  done    a2 erase_personal_data
  done    a3 inform_data_subject
  done    a4 notify_third_parties

$ nomos run model-breach-procedure --fact breach_known
run model-breach-procedure -> partial  (2/3 steps)
  skipped a3 inform_data_subject  missing: high_risk
```

`tests/test_run.py` (7 tests): the trigger runs the procedure to the end; no trigger blocks every step;
a step provides the fact the next step needs; a missing downstream condition makes the run `partial`; the
`implements` link stays visible in the report; `NC-21` is present; the run is deterministic.

**A detail the build forced.** The erasure steps 3 and 4 originally required `erasure_completed`, while
step 2 provides `erase_personal_data_completed`. The runner made the mismatch visible immediately — the
first run skipped two steps that should have run. The condition was renamed, and the rule "a step
provides `<action_class>_completed`" is now documented rather than implied.

**Verdict.** Confirmed that the runner separates `completed`, `partial` and `blocked`, and that the
trace names the blocking condition.

**Limits.** No clock: deadlines live in prose. Discretion, evidence and appeal are not modelled. A
`completed` run says nothing about lawfulness (`NC-21`). The runner executes authored procedure modules
only; no official statute in the corpus is executable.
