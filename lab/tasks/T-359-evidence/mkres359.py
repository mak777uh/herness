import hashlib, json, os, subprocess
ev=r'C:\111\herness\lab\tasks\T-359-evidence'; repo=r'C:\111\herness'
commit=subprocess.check_output(['git','-C',repo,'rev-parse','--short','HEAD']).decode().strip()
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
report=f'''# T-359 — Two-contour principle D-141: agent_impact gate/checklist (slice 1)

**Verdict: PARTIAL** (herness commit `{commit}`, `core/task_protocol.py`). Done: additive `agent_impact` field/gate in Task model (`legacy|unknown|yes|no`), `agent_note`, `agent_evidence`, rules for yes/no, pre-T-359 legacy compat, unknown blocked at finish domain helper; 4/4 unittests incl. real board load. NOT done: policy doc adoption section, `agent_impact` prompt/checklist generator in subagent_executor, forcing yes/non-legacy at task add for new tasks, claim/assign gate calls, agent_tests suite enforcement, merged T-373 INBOX-R2 naturalness exam.

## Implemented (core/task_protocol.py)
- Constants `AGENT_IMPACTS=("legacy","unknown","yes","no")`, `AGENT_IMPACT_POLICY_AT` (2026-12-19T00:00Z), `_created_before_agent_policy`.
- Task dataclass fields: `agent_impact: str = "unknown"`, `agent_note: str|None`, `agent_evidence: list[str]|None` — separate from ui_impact; from_dict defaults legacy for tasks created before policy, unknown otherwise; as_dict emits keys only when non-default (byte-compatible for legacy tasks).
- Validation: invalid value rejected; `legacy` only for pre-policy created_at; yes/no require `agent_note`; `agent_note`/`agent_evidence` type checks; `no` note must contain reason words (ui-only/не влияет/agent_impact=no/…) and is rejected as «suspect» if it mentions agent surface (api/schema/cli/exit code/context pack/protocol); done/submitted/verified/accepted + yes + PASS/PARTIAL requires non-empty `agent_evidence` (contract/schema + positive+negative tests).
- Domain gate `_require_agent_classified(task, action)` blocks `unknown` at finish (called in TaskBoard.finish before mutation); generic validate does not block historical records so board/archive load stays compatible (143 tasks load OK, log board-load-compat.log).
- No change to existing sealed gates/ui_impact logic.

## Evidence (lab/tasks/T-359-evidence)
- `unittest-t359-agent-impact.log` — `test_t359_agent_impact.py`: **4 passed** (legacy pre-policy defaults legacy; new unknown allowed at open; yes requires note + evidence at close (rejected without evidence, accepted with agent_evidence); no requires reason; unknown blocked by `_require_agent_classified` at finish «agent_impact=unknown запрещает finish»; real `TaskBoard.load(board.json)` backward compatible >100 tasks).
- `board-load-compat.log` — board load ok 143.

## Limitations
- Gate call wired only in `finish`; claim/assign/submit paths not yet calling `_require_agent_classified` (new unknown task can still be claimed if created without agent_impact — fail-closed not yet complete).
- No policy doc section added to docs; no prompt/checklist integration in subagent_executor; no suspect-detector test asserting TaskProtocolError (suspect logic exists but not exercised via validate in test beyond note presence).
- T-373 naturalness exam (fresh executor receives state/unread/legal_moves) not implemented — this slice is only machine-checkable impact field/notes contract.
- Tests run with system python; no live CUA needed (non-UI protocol).
'''
rep=r'C:\111\herness\lab\reports\T-359-EXECUTOR.md'; open(rep,'w',encoding='utf-8').write(report)
evid=[{"kind":"test","ref":"lab/tasks/T-359-evidence/unittest-t359-agent-impact.log","rc":0,"sha256":sha(os.path.join(ev,'unittest-t359-agent-impact.log'))},{"kind":"command","ref":"lab/tasks/T-359-evidence/board-load-compat.log","rc":0,"sha256":sha(os.path.join(ev,'board-load-compat.log'))},{"kind":"file","ref":repo+"\\core\\task_protocol.py","sha256":sha(repo+"\\core\\task_protocol.py")},{"kind":"report","ref":"lab/reports/T-359-EXECUTOR.md","sha256":sha(rep)}]
res={"verdict":"PARTIAL","reason":"Slice 1: agent_impact additive field/gate in Task (legacy/unknown/yes/no) + agent_note/agent_evidence rules, pre-policy legacy compat, finish gate blocks unknown/yes-without-evidence; unittest 4/4 incl. real board load. Not done: policy doc, checklist/prompt integration, claim/assign gating, T-373 naturalness exam.","evidence":evid,"limitations":"Gate wired only in finish; no docs/prompt checklist; T-373 exam not implemented; no UI changes.","ui_evidence":"Non-UI protocol slice: unittests lab/tasks/T-359-evidence/unittest-t359-agent-impact.log (4/4) and board-load-compat.log; report lab/reports/T-359-EXECUTOR.md; source C:/111/herness/core/task_protocol.py.","commit":commit}
open(r'C:\111\herness\lab\tasks\T-359-result.json','w',encoding='utf-8').write(json.dumps(res,ensure_ascii=False,indent=2))
print('written',commit)

