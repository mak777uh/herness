# T-341 / D-136 — automatic UI-impact gate (18.12.2026 ~19:05 MSK)

**Owner ask:** shell is the main human-agent layer; everything built/discussed should land in the shell and be tested there; main agent is human proxy. Check automatically whether a task affects the interface at add, acceptance/claim, completion.

## Implemented

- `core/task_protocol.py`: Task fields `ui_impact` (`yes`/`no`; `unknown` new omission; `legacy` old task), `ui_note` (mandatory for yes/no), `ui_evidence` (mandatory for yes when closing PASS/PARTIAL). `finish()` reads ui fields from result and rolls them back with other closing fields on validation failure.
- `core/task_dispatch.py`: only classified (`yes`/`no`) open tasks are claimable; prompt contains UI-impact line; for yes requires updating shell and human-proxy live test + ui_evidence; result lists `unclassified_open`.
- `bin/lead_cycle.py`: new `ui-impact` check (10th) fails with list of unknown tasks, info when classified; `ui-impact-suspect` warns when a `no` build/fix task text has UI words.
- `tests/test_contracts.py`: dispatch fixtures classified `no`; suite 95/95 pass.
- `docs/UI-IMPACT-POLICY.md`: source policy, three lifecycle checkpoints, what counts as UI, human-proxy procedure, examples. D-136 in lab OWNER-DIRECTIVES; plan v26 §38.
- Board: 235 old tasks loaded as `legacy`; T-341 (`ui_impact=no`, meta-protocol, no visible surface change).

## Verification

- `python tests/test_contracts.py` → контракты 95/95 ok.
- Negative: temp board with `ui_impact=unknown` → `_check_ui_impact` returns fail `не оценено ... T-990`; classified `no` → ok info.
- Negative: yes+done PASS without ui_evidence → TaskProtocolError `ui_impact=yes требует ui_evidence...`.
- `task_dispatch` reported 0 assignments, 0 open, 0 unclassified_open after classification.
- Lead cycle after root rebuild to include docs: see LEAD-CYCLE report (expected 10 checks OK once image refreshed).

## Limitations

`ui_impact=no` is a human/agent judgement; keyword warning only covers obvious build/fix tasks. Dispatch manual CLI can still claim unknown directly (lead_cycle fails next pulse). No UI surface changed by T-341; actual UI work (GTD R2/R3) is subject to yes + live CUA evidence. No new powers/network.
