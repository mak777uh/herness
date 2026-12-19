# Triage аудита будущих планов Herness, 2026-12-19

## 1. Publication identity и evidence boundary

| Field | Value |
|---|---|
| Report repo path | docs/external-audits/AUDIT-FUTURE-PLANS-2026-12-19-HERNESS.md |
| Triage repo path | docs/AGENT-ENV-HERNESS-FUTURE-PLANS-AUDIT-TRIAGE-20261219.md |
| Report SHA-256 | `052179376e94f680a9012cb83884c465232b5a21a9248d74fb740ea5dfb6e448` |
| Report bytes | 946279 |
| Publication HEAD | `6aaf38a051d14a3e576d42e77888b15bc50dd5ac` |
| Research pin | `0de5e9d4a58b458ffa8239684267df1856357da5` |
| Document scan pin | `0de5e9d4a58b458ffa8239684267df1856357da5` |
| Inventory SHA-256 | `695b6a2f3a3b301c8d693ececcbcb4e8da6bbf4b958d07d1528366f3c95c16cc` |
| Source-pack SHA-256 | `3f8d534c13da9a6d6351995f6346077008027905ccc0ac2c05575b41581ae1c9` |
| Final script review | PASS 182/182; receipt `future-audit-two-pin-9279bfc59b8f-final` |
| Reviewed draft SHA-256 | `9279bfc59b8fb7901083f1ef0e9627e91ed70b1265b4bc60d88e53d4265e48c5` |
| Zone A sanitation | PASS; 6202 raw substrings checked, 0 matches |
| Generated at | `2026-12-19T12:52:08.396947+00:00` |

Zone A only. Raw goals, prompts, provider/quota details, schedules, owner-policy text, marker contents, absolute paths, IP, local account names, node names и credential-file paths не воспроизводятся. Секреты не читались, compromise не оценивался.

Это docs-only triage. Code fixes, live board mutation, claim, dispatch, production activation и merge не выполнялись и этим документом не разрешаются. Все 295 action cards остаются `dispatchable_now=false`; 49 non-action records имеют `n/a`.

**Merge gate:** do not merge until full gates and required CI are green on clean repository.

## 2. Required gates и NOT_RUN

| Check | Status | Required handling |
|---|---|---|
| Full local gates: `python bin/hs.py gates` | NOT_RUN | Должен быть фактически зелёным на clean repository перед merge. |
| Required clean repository CI | NOT_RUN | Нужен полученный CI result; docs-only diff не даёт waiver. |
| Secret, claims и link gates | NOT_RUN as full repository gates | Независимый Zone A scan не заменяет repository gates. |
| Rust runtime | NOT_RUN | Нет основания заявлять runtime verification. |
| Live network, UI, CUA и production activation | NOT_RUN | Не выполнялись и не разрешаются этим triage. |
| Independent rerun result batches | NOT_RUN | Fetched records не являются повторным исполнением. |
| Independent human или external review | NOT_RUN | Script review и editorial readback не являются внешней экспертизой. |
| Full post-pin semantic document rescan | NOT_RUN | При новом HEAD обновить delta, evidence, report и triage. |

## 3. Disposition rules

| Disposition | IDs | Handling |
|---|---|---|
| ALIAS_DO_NOT_DISPATCH | 6 | Не dispatch alias; работать через canonical IDs. |
| BLOCKED_OWNER_OR_DEPENDENCY | 56 | Сначала зависимости и вопросы владельца; новый prereg только после снятия gates. |
| CLAIMED_ACTIVE | 3 | Проверить lease и evidence; claim не доказывает завершение. |
| CLOSED_SCOPE | 1 | Закрыто только в записанном узком scope; limitations сохраняются. |
| CLOSED_SCOPE_HISTORICAL | 42 | Закрыто только в записанном узком scope; limitations сохраняются. |
| FOLLOW_UP_REQUIRED | 40 | Action card сохранена; dispatch запрещён до gates и fresh evidence. |
| FOLLOW_UP_REQUIRED_HISTORICAL | 129 | Исторический follow-up; не менять прошлый verdict молча. |
| PARTIAL | 31 | Остаток scope открыт; PARTIAL не равен full acceptance. |
| PARTIAL_HISTORICAL | 16 | Исторический PARTIAL; остаток scope не закрыт автоматически. |
| PROPOSED_NOT_ON_BOARD | 14 | Предложение аудита, не board item; нужны crosswalk и owner acceptance. |
| STALE_QUESTION | 3 | Сначала обновить вопрос и сверить с поздними evidence. |
| VERDICT_SCOPE_CONTRADICTION_REVIEW | 3 | Нужен clause-level review; исторический verdict не переписывается автоматически. |

First-principles варианты являются гипотезами, не доказанной оптимальностью или всемирной новизной. Перед работой нужны duplicate crosswalk, prereg, metric, kill criterion, negative controls, rollback и independent acceptance.

## 4. Приоритетные находки и owner decisions

| ID или area | Finding | Disposition |
|---|---|---|
| N-014 | Clause ledger и verdict compiler предложены для проверки parent acceptance по отдельным clauses. | PROPOSED_NOT_ON_BOARD; сначала N-010 crosswalk и owner acceptance. |
| T-433, T-434, T-436 | Done/PASS конфликтует с residual clauses и фактическим slice coverage. | VERDICT_SCOPE_CONTRADICTION_REVIEW; исторические verdicts не переписаны. |
| T-435 | PARTIAL slice 1/3; остальные slices не закрыты. | Сохранить PARTIAL и residual action card. |
| T-419 | Known RED сохранён в evidence. | Не считать fail-closed поведение accepted capability. |
| T-424 | Disclosed v2 regression сохранена. | Нужны fresh baseline и independent oracle перед integration. |
| T-432 | Identifier collision между board intake и document autodispatch. | N-010 должен создать canonical crosswalk или новый ID через owner decision. |
| Dispatch | Stale: board `2026-12-19T11:49:48Z`, open=0; dispatch `2026-12-19T07:41:10Z`, remaining_open=44, assignments=0, unclassified_open=1. | N-010 должен пересобрать projection от stamped source revision. |
| T-317 / T-318 | Предыдущий dependency cycle устранён; reverse edge находится только в blocked_by у T-318. | Graph check: no self refs, invalid refs или cycles. |
| Post-pin documents | 40 commits, 381 file instances, 288 unique paths; только 4 documents explicitly fetched. | Остальной post-pin document content UNKNOWN; полный rescan NOT_RUN. |
| Previous audit | Draft PR #5 является отдельной публикацией и не merged. | Этот triage относится только к future-plans audit; новая T-430/triad работа NOT_RUN. |

## 5. Post-pin delta и coverage

| Measure | Value | Boundary |
|---|---|---|
| Current + archive + proposed IDs | 143 + 187 + 14 = 344 | Все IDs получили disposition в разделе 6. |
| Active unique board tasks | 59 | Alias и closed records не считаются новыми independent tasks. |
| Action cards | 295 | Current 136, archive 145, proposed 14; все dispatchable_now=false. |
| Post-pin commits | 40 | Полный список в report section 3.1. |
| Changed existing tasks | 39 | Полный transition crosswalk в report section 3.2. |
| New post-pin IDs | `T-432`, `T-433`, `T-434`, `T-435`, `T-436` | Новые records добавлены в current inventory. |
| Review cues | 70 | Cue не является автоматическим verdict reversal. |
| Added text paths absent from old scan | 169 | Content coverage UNKNOWN до semantic rescan. |
| Questions | 53 | Stale 3; report section 9.1. |
| Registry records | 213 | Nonclosed 33; report section 9.2. |
| Adoptions | 45 | Planned 18; report section 9.3. |
| Deferred lanes | 22 | Report section 9.4; re-entry только через owner decision. |
| Legacy aliases | 53 | Report section 9.5. |
| Document instances | 494 | Unique paths 430; report section 10. |
| Documents with future markers | 300 | Marker count 2885; raw marker contents не воспроизводятся. |

Ни одна задача и ни одна приоритетная находка не отброшены молча. Raw question/answer, registry hypothesis, adoption text, deferred reason и document marker contents остаются вне Zone A; их sanitized metadata и canonical refs сохранены в report.

## 6. Disposition всех 344 IDs

`Canonical` содержит canonical refs, не разрешение на dispatch. `Action=no` означает non-action record. `Dispatch=n/a` применяется только к non-action records.

| ID | Origin | Status | Verdict | Domain | Disposition | Canonical | Action | Dispatch |
|---|---|---|---|---|---|---|---|---|
| T-201 | current | blocked | - | coordination_organization | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-202 | current | blocked | - | ui_hci_accessibility | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-203 | current | blocked | - | inference_performance_small_models | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-204 | current | blocked | - | memory_knowledge_context | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-205 | current | blocked | - | p2p_interoperability | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-206 | current | blocked | - | research_evaluation | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-207 | current | blocked | - | formal_verification_policy | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-208 | current | blocked | - | p2p_interoperability | BLOCKED_OWNER_OR_DEPENDENCY | `N-011` | yes | false |
| T-209 | current | blocked | - | sandbox_security_identity | BLOCKED_OWNER_OR_DEPENDENCY | `N-011` | yes | false |
| T-210 | current | blocked | - | ui_hci_accessibility | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-211 | current | blocked | - | ui_hci_accessibility | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-212 | current | blocked | - | formal_verification_policy | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-213 | current | blocked | - | coordination_organization | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-214 | current | blocked | - | p2p_interoperability | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-215 | current | blocked | - | coordination_organization | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-216 | current | blocked | - | coordination_organization | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-217 | current | blocked | - | coordination_organization | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-218 | current | blocked | - | ui_hci_accessibility | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-219 | current | blocked | - | memory_knowledge_context | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-220 | current | blocked | - | research_evaluation | BLOCKED_OWNER_OR_DEPENDENCY | `N-007` | yes | false |
| T-221 | current | blocked | - | sandbox_security_identity | BLOCKED_OWNER_OR_DEPENDENCY | `N-007` | yes | false |
| T-222 | current | blocked | - | coordination_organization | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-223 | current | blocked | - | inference_performance_small_models | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-224 | current | blocked | - | sandbox_security_identity | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-225 | current | blocked | - | ui_hci_accessibility | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-226 | current | blocked | - | ui_hci_accessibility | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-227 | current | blocked | - | coordination_organization | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-228 | current | blocked | - | research_evaluation | BLOCKED_OWNER_OR_DEPENDENCY | `N-004` | yes | false |
| T-229 | current | blocked | - | governance_planning | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-230 | current | blocked | - | sandbox_security_identity | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-231 | current | blocked | - | ui_hci_accessibility | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-232 | current | blocked | - | coordination_organization | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-233 | current | blocked | - | inference_performance_small_models | BLOCKED_OWNER_OR_DEPENDENCY | `N-007` | yes | false |
| T-234 | current | blocked | - | inference_performance_small_models | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-235 | current | done | PASS | durable_state_recovery | STALE_QUESTION | `N-001`, `N-010` | yes | false |
| T-236 | current | blocked | - | release_supply_chain_provenance | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-237 | current | blocked | - | memory_knowledge_context | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-238 | current | blocked | - | durable_state_recovery | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-239 | current | blocked | - | durable_state_recovery | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-240 | current | done | PASS | sandbox_security_identity | STALE_QUESTION | `T-226`, `T-227`, `T-241`, `T-242`, `N-010` | yes | false |
| T-241 | current | blocked | - | formal_verification_policy | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-242 | current | blocked | - | formal_verification_policy | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-243 | current | blocked | - | inference_performance_small_models | BLOCKED_OWNER_OR_DEPENDENCY | `N-007` | yes | false |
| T-244 | current | blocked | - | storage_logging_observability | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-245 | current | blocked | - | formal_verification_policy | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-246 | current | blocked | - | ui_hci_accessibility | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-247 | current | blocked | - | coordination_organization | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-248 | current | blocked | - | storage_logging_observability | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-249 | current | blocked | - | formal_verification_policy | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-250 | current | blocked | - | formal_verification_policy | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-251 | current | blocked | - | sandbox_security_identity | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-252 | current | done | PASS | coding_workbench | STALE_QUESTION | `N-005`, `T-414`, `T-420`, `N-010` | yes | false |
| T-253 | current | blocked | - | coding_workbench | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-137 | current | done | PASS | research_evaluation | FOLLOW_UP_REQUIRED | `T-245`, `T-250`, `T-251` | yes | false |
| T-138 | current | done | PASS | sandbox_security_identity | FOLLOW_UP_REQUIRED | `N-002`, `T-419` | yes | false |
| T-139 | current | blocked | - | sandbox_security_identity | BLOCKED_OWNER_OR_DEPENDENCY | `T-137`, `T-240`, `T-235`, `T-141`, `T-138`, `T-140`, `T-142` | yes | false |
| T-140 | current | done | PASS | formal_verification_policy | FOLLOW_UP_REQUIRED | `T-205`, `T-208`, `T-249` | yes | false |
| T-141 | current | done | PASS | p2p_interoperability | FOLLOW_UP_REQUIRED | `T-205`, `T-209`, `T-249` | yes | false |
| T-142 | current | done | PASS | formal_verification_policy | FOLLOW_UP_REQUIRED | `T-242`, `T-249` | yes | false |
| T-143 | current | done | PASS | p2p_interoperability | FOLLOW_UP_REQUIRED | `T-205`, `T-249` | yes | false |
| T-144 | current | done | PASS | p2p_interoperability | FOLLOW_UP_REQUIRED | `T-249` | yes | false |
| T-146 | current | blocked | - | coordination_organization | BLOCKED_OWNER_OR_DEPENDENCY | `T-141`, `T-142`, `T-143`, `T-144` | yes | false |
| T-149 | current | blocked | - | ui_hci_accessibility | BLOCKED_OWNER_OR_DEPENDENCY | - | yes | false |
| T-316 | current | blocked | - | coding_workbench | BLOCKED_OWNER_OR_DEPENDENCY | `N-005` | yes | false |
| T-317 | current | done | PASS | truth_evidence | FOLLOW_UP_REQUIRED | `N-013`, `N-014` | yes | false |
| T-318 | current | blocked | - | formal_verification_policy | BLOCKED_OWNER_OR_DEPENDENCY | `T-317` | yes | false |
| T-356 | current | done | PARTIAL | memory_knowledge_context | PARTIAL | `N-010`, `N-014`, `T-364`, `T-376` | yes | false |
| T-358 | current | blocked | - | ui_hci_accessibility | ALIAS_DO_NOT_DISPATCH | `T-383` | no | n/a |
| T-359 | current | done | PARTIAL | truth_evidence | PARTIAL | `N-013`, `N-014`, `T-399` | yes | false |
| T-361 | current | claimed | - | coordination_organization | CLAIMED_ACTIVE | - | yes | false |
| T-363 | current | done | PASS | durable_state_recovery | FOLLOW_UP_REQUIRED | `T-364`, `T-377`, `N-009` | yes | false |
| T-364 | current | done | PARTIAL | durable_state_recovery | PARTIAL | `N-001`, `N-010`, `N-014`, `T-416` | yes | false |
| T-365 | current | done | PASS | coordination_organization | FOLLOW_UP_REQUIRED | `T-367`, `T-421` | yes | false |
| T-366 | current | done | PASS | memory_knowledge_context | FOLLOW_UP_REQUIRED | `T-367`, `T-376`, `T-421` | yes | false |
| T-367 | current | done | PARTIAL | durable_state_recovery | PARTIAL | `N-001`, `N-014`, `T-364` | yes | false |
| T-368 | current | done | PARTIAL | ui_hci_accessibility | PARTIAL | `N-009`, `N-014`, `T-364`, `T-376` | yes | false |
| T-369 | current | blocked | - | release_supply_chain_provenance | ALIAS_DO_NOT_DISPATCH | `T-390` | no | n/a |
| T-370 | current | done | PARTIAL | research_evaluation | PARTIAL | `N-007`, `N-013`, `N-014`, `T-365` | yes | false |
| T-371 | current | done | PASS | truth_evidence | FOLLOW_UP_REQUIRED | `T-368`, `T-372`, `T-376` | yes | false |
| T-372 | current | done | PARTIAL | ui_hci_accessibility | PARTIAL | `N-009`, `N-014`, `T-370`, `T-368` | yes | false |
| T-373 | current | blocked | - | research_evaluation | ALIAS_DO_NOT_DISPATCH | `T-359` | no | n/a |
| T-374 | current | done | PARTIAL | ui_hci_accessibility | PARTIAL | `N-009`, `N-014`, `T-377` | yes | false |
| T-375 | current | blocked | - | ui_hci_accessibility | ALIAS_DO_NOT_DISPATCH | `T-381`, `N-010` | no | n/a |
| T-376 | current | done | PARTIAL | ui_hci_accessibility | PARTIAL | `N-009`, `N-010`, `N-014`, `T-364` | yes | false |
| T-377 | current | done | PARTIAL | ui_hci_accessibility | PARTIAL | `N-009`, `N-013`, `N-014` | yes | false |
| T-378 | current | done | PARTIAL | ui_hci_accessibility | PARTIAL | `N-009`, `N-014`, `T-377` | yes | false |
| T-379 | current | done | PASS | storage_logging_observability | FOLLOW_UP_REQUIRED | `T-421`, `N-013` | yes | false |
| T-380 | current | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED | `T-382`, `T-377` | yes | false |
| T-381 | current | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED | `N-010`, `T-374`, `T-377` | yes | false |
| T-382 | current | done | PARTIAL | ui_hci_accessibility | PARTIAL | `N-009`, `N-013`, `N-014`, `T-378` | yes | false |
| T-383 | current | done | PARTIAL | ui_hci_accessibility | PARTIAL | `N-009`, `N-014`, `T-382` | yes | false |
| T-384 | current | done | PARTIAL | ui_hci_accessibility | PARTIAL | `N-009`, `N-014`, `T-383` | yes | false |
| T-386 | current | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED | `N-009`, `N-014`, `T-374`, `T-377` | yes | false |
| T-387 | current | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED | `N-009`, `N-014`, `T-374`, `T-378` | yes | false |
| T-388 | current | blocked | - | ui_hci_accessibility | ALIAS_DO_NOT_DISPATCH | `T-378` | no | n/a |
| T-389 | current | blocked | - | ui_hci_accessibility | ALIAS_DO_NOT_DISPATCH | `T-377` | no | n/a |
| T-390 | current | done | PASS | release_supply_chain_provenance | FOLLOW_UP_REQUIRED | `T-422`, `T-425`, `N-010` | yes | false |
| T-391 | current | done | PASS | durable_state_recovery | FOLLOW_UP_REQUIRED | `N-001`, `N-009`, `N-014`, `T-407` | yes | false |
| T-392 | current | done | PASS | durable_state_recovery | FOLLOW_UP_REQUIRED | `N-001`, `N-009`, `N-014`, `T-391` | yes | false |
| T-393 | current | done | PASS | durable_state_recovery | FOLLOW_UP_REQUIRED | `N-001`, `N-009`, `N-014`, `T-392` | yes | false |
| T-394 | current | done | PASS | durable_state_recovery | FOLLOW_UP_REQUIRED | `N-001`, `N-014`, `T-393`, `T-416` | yes | false |
| T-395 | current | done | PASS | web_browser_network | FOLLOW_UP_REQUIRED | `T-429`, `T-414`, `T-396` | yes | false |
| T-396 | current | done | PARTIAL | sandbox_security_identity | PARTIAL | `N-002`, `N-005`, `N-014` | yes | false |
| T-397 | current | done | PARTIAL | coding_workbench | PARTIAL | `N-003`, `N-005`, `N-014` | yes | false |
| T-398 | current | done | PARTIAL | memory_knowledge_context | PARTIAL | `N-010`, `N-014`, `T-397` | yes | false |
| T-399 | current | done | PARTIAL | truth_evidence | PARTIAL | `N-013`, `N-014`, `T-424` | yes | false |
| T-400 | current | done | PASS | research_evaluation | FOLLOW_UP_REQUIRED | `N-007`, `N-013`, `N-014`, `T-370` | yes | false |
| T-401 | current | done | PASS | sandbox_security_identity | FOLLOW_UP_REQUIRED | `T-242`, `T-398`, `N-005` | yes | false |
| T-402 | current | done | PASS | time_transparency_identity | FOLLOW_UP_REQUIRED | `N-001`, `N-002`, `T-407`, `T-424` | yes | false |
| T-403 | current | done | PASS | web_browser_network | FOLLOW_UP_REQUIRED | `N-008`, `N-012`, `T-429` | yes | false |
| T-405 | current | done | PARTIAL | formal_verification_policy | PARTIAL | `N-013`, `N-014`, `T-242` | yes | false |
| T-406 | current | done | PARTIAL | formal_verification_policy | PARTIAL | `N-013`, `N-014`, `T-405` | yes | false |
| T-407 | current | done | PARTIAL | durable_state_recovery | PARTIAL | `N-001`, `N-014`, `T-416`, `T-424` | yes | false |
| T-408 | current | done | PARTIAL | governance_planning | PARTIAL | `N-010`, `N-014`, `T-398` | yes | false |
| T-409 | current | done | PARTIAL | release_supply_chain_provenance | PARTIAL | `N-009`, `N-014`, `T-425` | yes | false |
| T-410 | current | done | PARTIAL | research_evaluation | PARTIAL | `N-007`, `N-013`, `N-014`, `T-405` | yes | false |
| T-152 | current | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED | `N-003` | yes | false |
| T-411 | current | done | PASS | governance_planning | FOLLOW_UP_REQUIRED | `T-382`, `T-377` | yes | false |
| T-412 | current | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED | `T-382`, `T-377` | yes | false |
| T-413 | current | done | PASS | coding_workbench | FOLLOW_UP_REQUIRED | `T-414`, `T-396` | yes | false |
| T-414 | current | done | PASS | sandbox_security_identity | FOLLOW_UP_REQUIRED | `N-005`, `N-008`, `N-014`, `T-420` | yes | false |
| T-415 | current | done | PASS | durable_state_recovery | FOLLOW_UP_REQUIRED | `T-416`, `T-421` | yes | false |
| T-416 | current | claimed | - | durable_state_recovery | CLAIMED_ACTIVE | - | yes | false |
| T-417 | current | done | PASS | truth_evidence | FOLLOW_UP_REQUIRED | `T-416`, `T-421`, `N-013` | yes | false |
| T-418 | current | blocked | - | sandbox_security_identity | BLOCKED_OWNER_OR_DEPENDENCY | `N-012` | yes | false |
| T-419 | current | done | PARTIAL | sandbox_security_identity | PARTIAL | `N-002`, `N-012`, `N-014`, `T-418` | yes | false |
| T-420 | current | done | PARTIAL | coding_workbench | PARTIAL | `N-005`, `N-014`, `T-419` | yes | false |
| T-421 | current | claimed | - | governance_planning | CLAIMED_ACTIVE | - | yes | false |
| T-422 | current | done | PASS | truth_evidence | FOLLOW_UP_REQUIRED | `N-009`, `N-013`, `N-014`, `T-421` | yes | false |
| T-423 | current | done | PASS | research_evaluation | FOLLOW_UP_REQUIRED | `N-003`, `N-013`, `N-014`, `T-397` | yes | false |
| T-424 | current | done | PARTIAL | truth_evidence | PARTIAL | `N-013`, `N-014`, `T-422` | yes | false |
| T-425 | current | done | PASS | release_supply_chain_provenance | FOLLOW_UP_REQUIRED | `N-009`, `N-013`, `N-014`, `T-422` | yes | false |
| T-426 | current | done | PASS | governance_planning | FOLLOW_UP_REQUIRED | `T-422`, `T-431` | yes | false |
| T-427 | current | done | PASS | coding_workbench | FOLLOW_UP_REQUIRED | `N-005` | yes | false |
| T-428 | current | done | PASS | coding_workbench | FOLLOW_UP_REQUIRED | `N-005` | yes | false |
| T-429 | current | done | PARTIAL | web_browser_network | PARTIAL | `N-008`, `N-012`, `N-014`, `T-414` | yes | false |
| T-430 | current | done | PARTIAL | research_evaluation | PARTIAL | `N-007`, `N-013`, `N-014`, `T-220`, `T-400` | yes | false |
| T-431 | current | done | PARTIAL | coordination_organization | PARTIAL | `N-001`, `N-010`, `N-014`, `T-361`, `T-416`, `T-421` | yes | false |
| T-432 | current | done | PASS | truth_evidence | CLOSED_SCOPE | `T-433`, `T-434`, `T-435`, `T-436`, `N-010` | no | n/a |
| T-433 | current | done | PASS | sandbox_security_identity | VERDICT_SCOPE_CONTRADICTION_REVIEW | `N-014`, `N-005`, `T-427` | yes | false |
| T-434 | current | done | PASS | truth_evidence | VERDICT_SCOPE_CONTRADICTION_REVIEW | `N-014`, `N-013`, `T-424`, `T-421` | yes | false |
| T-435 | current | done | PARTIAL | ui_hci_accessibility | PARTIAL | `N-009`, `N-014`, `T-394` | yes | false |
| T-436 | current | done | PASS | coding_workbench | VERDICT_SCOPE_CONTRADICTION_REVIEW | `N-014`, `T-434`, `T-424` | yes | false |
| T-101 | archive | done | PASS | truth_evidence | FOLLOW_UP_REQUIRED_HISTORICAL | `T-420`, `T-425`, `T-424` | yes | false |
| T-102 | archive | done | PASS | governance_planning | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-103 | archive | done | PASS | governance_planning | FOLLOW_UP_REQUIRED_HISTORICAL | `T-421`, `T-431` | yes | false |
| T-104 | archive | done | PASS | coordination_organization | FOLLOW_UP_REQUIRED_HISTORICAL | `T-421`, `T-431` | yes | false |
| T-105 | archive | done | PASS | durable_state_recovery | FOLLOW_UP_REQUIRED_HISTORICAL | `N-001` | yes | false |
| T-106 | archive | done | PASS | durable_state_recovery | FOLLOW_UP_REQUIRED_HISTORICAL | `N-001` | yes | false |
| T-107 | archive | done | PASS | durable_state_recovery | FOLLOW_UP_REQUIRED_HISTORICAL | `N-001` | yes | false |
| T-108 | archive | done | PASS | durable_state_recovery | FOLLOW_UP_REQUIRED_HISTORICAL | `N-001` | yes | false |
| T-109 | archive | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED_HISTORICAL | `T-226`, `T-240` | yes | false |
| T-110 | archive | done | PASS | storage_logging_observability | FOLLOW_UP_REQUIRED_HISTORICAL | `T-226`, `T-419` | yes | false |
| T-111 | archive | done | PASS | sandbox_security_identity | FOLLOW_UP_REQUIRED_HISTORICAL | `T-226`, `T-419` | yes | false |
| T-112 | archive | done | PARTIAL | inference_performance_small_models | PARTIAL_HISTORICAL | `T-243`, `T-233` | yes | false |
| T-113 | archive | done | PARTIAL | inference_performance_small_models | PARTIAL_HISTORICAL | `T-243`, `T-233` | yes | false |
| T-114 | archive | done | PASS | research_evaluation | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-115 | archive | done | PASS | durable_state_recovery | FOLLOW_UP_REQUIRED_HISTORICAL | `N-001`, `T-226` | yes | false |
| T-116 | archive | done | PASS | sandbox_security_identity | FOLLOW_UP_REQUIRED_HISTORICAL | `T-419`, `N-002` | yes | false |
| T-117 | archive | done | PARTIAL | durable_state_recovery | PARTIAL_HISTORICAL | `N-001`, `T-235` | yes | false |
| T-118 | archive | done | PASS | sandbox_security_identity | FOLLOW_UP_REQUIRED_HISTORICAL | `N-002`, `T-419` | yes | false |
| T-119 | archive | done | PASS | durable_state_recovery | FOLLOW_UP_REQUIRED_HISTORICAL | `N-001` | yes | false |
| T-120 | archive | done | PASS | durable_state_recovery | FOLLOW_UP_REQUIRED_HISTORICAL | `N-001` | yes | false |
| T-121 | archive | done | PASS | sandbox_security_identity | FOLLOW_UP_REQUIRED_HISTORICAL | `N-001`, `N-002` | yes | false |
| T-122 | archive | done | PASS | durable_state_recovery | FOLLOW_UP_REQUIRED_HISTORICAL | `N-001` | yes | false |
| T-123 | archive | done | PASS | sandbox_security_identity | FOLLOW_UP_REQUIRED_HISTORICAL | `N-001`, `T-226` | yes | false |
| T-124 | archive | done | PASS | sandbox_security_identity | FOLLOW_UP_REQUIRED_HISTORICAL | `T-227`, `T-224` | yes | false |
| T-125 | archive | done | PASS | coordination_organization | FOLLOW_UP_REQUIRED_HISTORICAL | `T-421`, `T-431` | yes | false |
| T-126 | archive | done | PASS | sandbox_security_identity | FOLLOW_UP_REQUIRED_HISTORICAL | `T-227`, `N-005` | yes | false |
| T-127 | archive | done | PASS | storage_logging_observability | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-128 | archive | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED_HISTORICAL | `T-201`, `T-419` | yes | false |
| T-129 | archive | done | PASS | release_supply_chain_provenance | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-130 | archive | done | PASS | coordination_organization | FOLLOW_UP_REQUIRED_HISTORICAL | `T-201`, `T-419` | yes | false |
| T-131 | archive | done | PASS | governance_planning | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-132 | archive | done | PASS | release_supply_chain_provenance | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-133 | archive | done | PASS | coordination_organization | FOLLOW_UP_REQUIRED_HISTORICAL | `T-201`, `T-419` | yes | false |
| T-134 | archive | done | PASS | coordination_organization | FOLLOW_UP_REQUIRED_HISTORICAL | `T-201`, `T-382` | yes | false |
| T-135 | archive | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED_HISTORICAL | `T-382`, `T-394` | yes | false |
| T-136 | archive | done | PASS | truth_evidence | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-145 | archive | done | PASS | p2p_interoperability | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-147 | archive | done | PASS | coordination_organization | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-148 | archive | done | PASS | p2p_interoperability | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-150 | archive | done | PASS | p2p_interoperability | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-151 | archive | done | PASS | ui_hci_accessibility | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-153 | archive | done | PASS | release_supply_chain_provenance | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-155 | archive | done | PARTIAL | research_evaluation | PARTIAL_HISTORICAL | `T-374`, `T-377`, `N-007` | yes | false |
| T-156 | archive | done | PASS | truth_evidence | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-157 | archive | done | PASS | research_evaluation | FOLLOW_UP_REQUIRED_HISTORICAL | `N-004` | yes | false |
| T-158 | archive | done | PASS | coding_workbench | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-159 | archive | done | PASS | governance_planning | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-160 | archive | done | PASS | ui_hci_accessibility | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-161 | archive | done | PASS | ui_hci_accessibility | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-162 | archive | done | PARTIAL | research_evaluation | PARTIAL_HISTORICAL | `N-004` | yes | false |
| T-163 | archive | done | PASS | release_supply_chain_provenance | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-164 | archive | done | PARTIAL | research_evaluation | PARTIAL_HISTORICAL | `N-004` | yes | false |
| T-165 | archive | done | PASS | release_supply_chain_provenance | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-166 | archive | done | PASS | release_supply_chain_provenance | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-167 | archive | done | PARTIAL | research_evaluation | PARTIAL_HISTORICAL | `N-004` | yes | false |
| T-168 | archive | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED_HISTORICAL | `T-377`, `T-378` | yes | false |
| T-169 | archive | done | PASS | release_supply_chain_provenance | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-170 | archive | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED_HISTORICAL | `T-377`, `T-378` | yes | false |
| T-171 | archive | done | PASS | research_evaluation | FOLLOW_UP_REQUIRED_HISTORICAL | `N-004` | yes | false |
| T-172 | archive | done | PARTIAL | truth_evidence | PARTIAL_HISTORICAL | `N-004`, `N-006` | yes | false |
| T-173 | archive | done | PASS | release_supply_chain_provenance | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-174 | archive | done | PASS | release_supply_chain_provenance | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-175 | archive | done | PARTIAL | inference_performance_small_models | PARTIAL_HISTORICAL | `T-243`, `T-233` | yes | false |
| T-176 | archive | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED_HISTORICAL | `T-377`, `T-378` | yes | false |
| T-177 | archive | done | PASS | release_supply_chain_provenance | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-178 | archive | done | PASS | release_supply_chain_provenance | FOLLOW_UP_REQUIRED_HISTORICAL | `T-243`, `T-233` | yes | false |
| T-179 | archive | done | PASS | ui_hci_accessibility | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-180 | archive | done | PARTIAL | inference_performance_small_models | PARTIAL_HISTORICAL | `T-243`, `T-233`, `N-001` | yes | false |
| T-181 | archive | done | PARTIAL | ui_hci_accessibility | PARTIAL_HISTORICAL | `T-374`, `T-377` | yes | false |
| T-182 | archive | done | PARTIAL | inference_performance_small_models | PARTIAL_HISTORICAL | `T-243`, `T-233` | yes | false |
| T-183 | archive | done | PARTIAL | inference_performance_small_models | PARTIAL_HISTORICAL | `T-243`, `T-233` | yes | false |
| T-184 | archive | done | PASS | ui_hci_accessibility | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-185 | archive | done | PARTIAL | inference_performance_small_models | PARTIAL_HISTORICAL | `T-243`, `T-233` | yes | false |
| T-186 | archive | done | PASS | release_supply_chain_provenance | FOLLOW_UP_REQUIRED_HISTORICAL | `T-243`, `T-220` | yes | false |
| T-187 | archive | done | PASS | truth_evidence | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-188 | archive | done | PASS | research_evaluation | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-189 | archive | done | PASS | inference_performance_small_models | FOLLOW_UP_REQUIRED_HISTORICAL | `T-243`, `T-233` | yes | false |
| T-190 | archive | done | PASS | release_supply_chain_provenance | FOLLOW_UP_REQUIRED_HISTORICAL | `T-243`, `T-233` | yes | false |
| T-191 | archive | done | PASS | ui_hci_accessibility | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-192 | archive | done | PASS | inference_performance_small_models | FOLLOW_UP_REQUIRED_HISTORICAL | `T-243`, `T-233` | yes | false |
| T-193 | archive | done | PASS | inference_performance_small_models | FOLLOW_UP_REQUIRED_HISTORICAL | `T-243`, `T-233` | yes | false |
| T-194 | archive | done | PASS | inference_performance_small_models | FOLLOW_UP_REQUIRED_HISTORICAL | `T-243`, `T-233` | yes | false |
| T-195 | archive | done | PARTIAL | inference_performance_small_models | PARTIAL_HISTORICAL | `N-004`, `N-013` | yes | false |
| T-196 | archive | done | PARTIAL | truth_evidence | PARTIAL_HISTORICAL | `N-013`, `T-220` | yes | false |
| T-254 | archive | done | PASS | durable_state_recovery | FOLLOW_UP_REQUIRED_HISTORICAL | `T-407`, `T-422` | yes | false |
| T-255 | archive | done | PASS | truth_evidence | FOLLOW_UP_REQUIRED_HISTORICAL | `T-382`, `T-422` | yes | false |
| T-256 | archive | done | PASS | truth_evidence | FOLLOW_UP_REQUIRED_HISTORICAL | `T-424` | yes | false |
| T-257 | archive | done | PASS | truth_evidence | FOLLOW_UP_REQUIRED_HISTORICAL | `T-424`, `T-422` | yes | false |
| T-258 | archive | done | PASS | release_supply_chain_provenance | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-259 | archive | done | PASS | truth_evidence | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-260 | archive | done | PASS | durable_state_recovery | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-261 | archive | done | PASS | truth_evidence | FOLLOW_UP_REQUIRED_HISTORICAL | `T-414`, `T-424` | yes | false |
| T-262 | archive | done | PASS | truth_evidence | FOLLOW_UP_REQUIRED_HISTORICAL | `T-414`, `T-422` | yes | false |
| T-263 | archive | done | PASS | research_evaluation | FOLLOW_UP_REQUIRED_HISTORICAL | `N-013` | yes | false |
| T-264 | archive | done | PASS | truth_evidence | FOLLOW_UP_REQUIRED_HISTORICAL | `N-013`, `T-220` | yes | false |
| T-265 | archive | done | PASS | truth_evidence | FOLLOW_UP_REQUIRED_HISTORICAL | `N-006`, `N-013` | yes | false |
| T-266 | archive | done | PASS | truth_evidence | FOLLOW_UP_REQUIRED_HISTORICAL | `N-006` | yes | false |
| T-267 | archive | done | PASS | durable_state_recovery | FOLLOW_UP_REQUIRED_HISTORICAL | `T-407`, `T-382` | yes | false |
| T-268 | archive | done | PASS | inference_performance_small_models | FOLLOW_UP_REQUIRED_HISTORICAL | `T-243`, `T-233` | yes | false |
| T-269 | archive | done | PASS | inference_performance_small_models | FOLLOW_UP_REQUIRED_HISTORICAL | `T-243`, `T-233` | yes | false |
| T-270 | archive | done | PASS | inference_performance_small_models | FOLLOW_UP_REQUIRED_HISTORICAL | `T-243`, `T-233` | yes | false |
| T-271 | archive | done | PASS | inference_performance_small_models | FOLLOW_UP_REQUIRED_HISTORICAL | `T-243`, `T-233` | yes | false |
| T-272 | archive | done | PASS | release_supply_chain_provenance | FOLLOW_UP_REQUIRED_HISTORICAL | `T-236`, `T-425` | yes | false |
| T-273 | archive | done | PASS | durable_state_recovery | FOLLOW_UP_REQUIRED_HISTORICAL | `N-001` | yes | false |
| T-274 | archive | done | PASS | truth_evidence | FOLLOW_UP_REQUIRED_HISTORICAL | `T-382`, `T-407` | yes | false |
| T-275 | archive | done | PASS | inference_performance_small_models | FOLLOW_UP_REQUIRED_HISTORICAL | `T-243`, `T-233` | yes | false |
| T-276 | archive | done | PASS | release_supply_chain_provenance | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-277 | archive | done | PASS | research_evaluation | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-278 | archive | done | PASS | research_evaluation | FOLLOW_UP_REQUIRED_HISTORICAL | `N-006` | yes | false |
| T-279 | archive | done | PASS | truth_evidence | FOLLOW_UP_REQUIRED_HISTORICAL | `N-006` | yes | false |
| T-280 | archive | done | PASS | durable_state_recovery | FOLLOW_UP_REQUIRED_HISTORICAL | `T-407`, `N-001` | yes | false |
| T-281 | archive | done | PASS | durable_state_recovery | FOLLOW_UP_REQUIRED_HISTORICAL | `T-407`, `N-001` | yes | false |
| T-282 | archive | done | PASS | research_evaluation | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-283 | archive | done | PASS | truth_evidence | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-284 | archive | done | PASS | durable_state_recovery | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-285 | archive | done | PASS | research_evaluation | FOLLOW_UP_REQUIRED_HISTORICAL | `N-006` | yes | false |
| T-286 | archive | done | PASS | durable_state_recovery | FOLLOW_UP_REQUIRED_HISTORICAL | `N-001` | yes | false |
| T-287 | archive | done | PASS | research_evaluation | FOLLOW_UP_REQUIRED_HISTORICAL | `N-007` | yes | false |
| T-288 | archive | done | PASS | research_evaluation | FOLLOW_UP_REQUIRED_HISTORICAL | `N-007` | yes | false |
| T-289 | archive | done | PASS | research_evaluation | FOLLOW_UP_REQUIRED_HISTORICAL | `N-007` | yes | false |
| T-290 | archive | done | PASS | truth_evidence | FOLLOW_UP_REQUIRED_HISTORICAL | `N-008`, `N-013` | yes | false |
| T-291 | archive | done | PASS | release_supply_chain_provenance | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-292 | archive | done | PASS | research_evaluation | FOLLOW_UP_REQUIRED_HISTORICAL | `N-007`, `N-013` | yes | false |
| T-293 | archive | done | PASS | research_evaluation | FOLLOW_UP_REQUIRED_HISTORICAL | `N-007`, `N-013` | yes | false |
| T-294 | archive | done | PASS | research_evaluation | FOLLOW_UP_REQUIRED_HISTORICAL | `N-007` | yes | false |
| T-295 | archive | done | PASS | storage_logging_observability | FOLLOW_UP_REQUIRED_HISTORICAL | `T-424`, `N-013` | yes | false |
| T-296 | archive | done | PASS | release_supply_chain_provenance | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-297 | archive | done | PASS | research_evaluation | FOLLOW_UP_REQUIRED_HISTORICAL | `N-007`, `N-010` | yes | false |
| T-298 | archive | done | PASS | release_supply_chain_provenance | FOLLOW_UP_REQUIRED_HISTORICAL | `T-236`, `T-425` | yes | false |
| T-299 | archive | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED_HISTORICAL | `T-374`, `T-377` | yes | false |
| T-300 | archive | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED_HISTORICAL | `T-374`, `T-377` | yes | false |
| T-301 | archive | done | PASS | truth_evidence | FOLLOW_UP_REQUIRED_HISTORICAL | `T-396`, `T-400`, `T-419` | yes | false |
| T-302 | archive | done | PASS | truth_evidence | FOLLOW_UP_REQUIRED_HISTORICAL | `T-396`, `T-419`, `T-424` | yes | false |
| T-303 | archive | done | PASS | research_evaluation | FOLLOW_UP_REQUIRED_HISTORICAL | `T-400`, `T-410` | yes | false |
| T-304 | archive | done | PASS | governance_planning | FOLLOW_UP_REQUIRED_HISTORICAL | `T-400`, `T-410`, `N-010` | yes | false |
| T-305 | archive | done | PASS | truth_evidence | FOLLOW_UP_REQUIRED_HISTORICAL | `T-396`, `T-419` | yes | false |
| T-306 | archive | done | PASS | web_browser_network | FOLLOW_UP_REQUIRED_HISTORICAL | `T-395`, `T-429`, `T-419` | yes | false |
| T-307 | archive | done | PASS | governance_planning | FOLLOW_UP_REQUIRED_HISTORICAL | `N-007`, `T-400` | yes | false |
| T-308 | archive | done | PASS | research_evaluation | FOLLOW_UP_REQUIRED_HISTORICAL | `T-400`, `T-414` | yes | false |
| T-309 | archive | done | PASS | time_transparency_identity | FOLLOW_UP_REQUIRED_HISTORICAL | `N-002`, `T-402`, `T-424` | yes | false |
| T-310 | archive | done | PASS | formal_verification_policy | FOLLOW_UP_REQUIRED_HISTORICAL | `T-398`, `T-410`, `T-224` | yes | false |
| T-311 | archive | done | PASS | coding_workbench | FOLLOW_UP_REQUIRED_HISTORICAL | `N-007`, `T-400` | yes | false |
| T-312 | archive | done | PASS | web_browser_network | FOLLOW_UP_REQUIRED_HISTORICAL | `N-008` | yes | false |
| T-313 | archive | done | PASS | sandbox_security_identity | FOLLOW_UP_REQUIRED_HISTORICAL | `T-414`, `T-419`, `T-396` | yes | false |
| T-314 | archive | done | PASS | durable_state_recovery | FOLLOW_UP_REQUIRED_HISTORICAL | `N-002`, `T-402`, `T-424` | yes | false |
| T-315 | archive | done | PASS | research_evaluation | FOLLOW_UP_REQUIRED_HISTORICAL | `N-007` | yes | false |
| T-319 | archive | done | PASS | sandbox_security_identity | FOLLOW_UP_REQUIRED_HISTORICAL | `T-414`, `T-419`, `T-396` | yes | false |
| T-320 | archive | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED_HISTORICAL | `T-383`, `T-376` | yes | false |
| T-321 | archive | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED_HISTORICAL | `T-383`, `T-376`, `T-386` | yes | false |
| T-322 | archive | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED_HISTORICAL | `T-383`, `T-384` | yes | false |
| T-323 | archive | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED_HISTORICAL | `T-383`, `T-386` | yes | false |
| T-324 | archive | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED_HISTORICAL | `T-359`, `T-386`, `T-400` | yes | false |
| T-325 | archive | done | PASS | formal_verification_policy | FOLLOW_UP_REQUIRED_HISTORICAL | `T-405`, `T-424` | yes | false |
| T-326 | archive | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED_HISTORICAL | `N-009`, `T-383`, `T-386` | yes | false |
| T-327 | archive | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED_HISTORICAL | `N-009`, `T-377` | yes | false |
| T-328 | archive | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED_HISTORICAL | `N-007`, `T-376` | yes | false |
| T-329 | archive | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED_HISTORICAL | `N-009`, `T-376` | yes | false |
| T-330 | archive | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED_HISTORICAL | `T-418`, `T-386`, `T-419` | yes | false |
| T-331 | archive | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED_HISTORICAL | `N-009`, `T-377` | yes | false |
| T-332 | archive | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED_HISTORICAL | `N-009`, `T-377` | yes | false |
| T-333 | archive | done | PASS | release_supply_chain_provenance | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-334 | archive | done | PASS | research_evaluation | FOLLOW_UP_REQUIRED_HISTORICAL | `N-013`, `T-382` | yes | false |
| T-335 | archive | done | PASS | storage_logging_observability | FOLLOW_UP_REQUIRED_HISTORICAL | `N-013`, `T-424` | yes | false |
| T-336 | archive | done | PASS | truth_evidence | FOLLOW_UP_REQUIRED_HISTORICAL | `N-013`, `T-382` | yes | false |
| T-337 | archive | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED_HISTORICAL | `T-356`, `T-376` | yes | false |
| T-338 | archive | done | PASS | time_transparency_identity | FOLLOW_UP_REQUIRED_HISTORICAL | `T-424`, `N-002` | yes | false |
| T-339 | archive | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED_HISTORICAL | `N-009`, `T-376`, `T-424` | yes | false |
| T-340 | archive | done | PASS | memory_knowledge_context | FOLLOW_UP_REQUIRED_HISTORICAL | `N-009`, `T-364`, `T-368` | yes | false |
| T-341 | archive | done | PASS | truth_evidence | CLOSED_SCOPE_HISTORICAL | - | no | n/a |
| T-342 | archive | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED_HISTORICAL | `T-374`, `T-377` | yes | false |
| T-343 | archive | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED_HISTORICAL | `T-374`, `T-381`, `T-384` | yes | false |
| T-344 | archive | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED_HISTORICAL | `T-374`, `T-381` | yes | false |
| T-345 | archive | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED_HISTORICAL | `T-361`, `T-374`, `T-421` | yes | false |
| T-346 | archive | done | PASS | durable_state_recovery | FOLLOW_UP_REQUIRED_HISTORICAL | `T-416`, `T-421` | yes | false |
| T-347 | archive | done | PASS | truth_evidence | FOLLOW_UP_REQUIRED_HISTORICAL | `T-418`, `T-421`, `T-424` | yes | false |
| T-348 | archive | done | PASS | sandbox_security_identity | FOLLOW_UP_REQUIRED_HISTORICAL | `N-005`, `T-242` | yes | false |
| T-349 | archive | done | PASS | sandbox_security_identity | FOLLOW_UP_REQUIRED_HISTORICAL | `T-401`, `N-005` | yes | false |
| T-350 | archive | done | PASS | memory_knowledge_context | FOLLOW_UP_REQUIRED_HISTORICAL | `T-364`, `T-376`, `N-009` | yes | false |
| T-351 | archive | done | PASS | coordination_organization | FOLLOW_UP_REQUIRED_HISTORICAL | `T-361`, `T-431`, `T-224` | yes | false |
| T-352 | archive | done | PASS | durable_state_recovery | FOLLOW_UP_REQUIRED_HISTORICAL | `T-416`, `T-421` | yes | false |
| T-353 | archive | done | PASS | durable_state_recovery | FOLLOW_UP_REQUIRED_HISTORICAL | `T-416`, `T-421` | yes | false |
| T-354 | archive | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED_HISTORICAL | `N-009`, `T-377` | yes | false |
| T-355 | archive | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED_HISTORICAL | `T-364`, `T-366`, `T-376` | yes | false |
| T-357 | archive | done | PASS | memory_knowledge_context | FOLLOW_UP_REQUIRED_HISTORICAL | `T-364`, `T-368`, `T-372` | yes | false |
| T-360 | archive | done | PASS | memory_knowledge_context | FOLLOW_UP_REQUIRED_HISTORICAL | `T-356`, `T-364`, `T-376` | yes | false |
| T-362 | archive | done | PASS | governance_planning | FOLLOW_UP_REQUIRED_HISTORICAL | `N-010`, `T-364`, `T-398` | yes | false |
| T-385 | archive | done | PASS | ui_hci_accessibility | FOLLOW_UP_REQUIRED_HISTORICAL | `T-382`, `T-393`, `T-394` | yes | false |
| N-001 | proposed_new | proposed | - | durable_state_recovery | PROPOSED_NOT_ON_BOARD | - | yes | false |
| N-002 | proposed_new | proposed | - | sandbox_security_identity | PROPOSED_NOT_ON_BOARD | - | yes | false |
| N-003 | proposed_new | proposed | - | coding_workbench | PROPOSED_NOT_ON_BOARD | - | yes | false |
| N-004 | proposed_new | proposed | - | research_evaluation | PROPOSED_NOT_ON_BOARD | - | yes | false |
| N-005 | proposed_new | proposed | - | coding_workbench | PROPOSED_NOT_ON_BOARD | - | yes | false |
| N-006 | proposed_new | proposed | - | truth_evidence | PROPOSED_NOT_ON_BOARD | - | yes | false |
| N-007 | proposed_new | proposed | - | research_evaluation | PROPOSED_NOT_ON_BOARD | - | yes | false |
| N-008 | proposed_new | proposed | - | web_browser_network | PROPOSED_NOT_ON_BOARD | - | yes | false |
| N-009 | proposed_new | proposed | - | release_supply_chain_provenance | PROPOSED_NOT_ON_BOARD | - | yes | false |
| N-010 | proposed_new | proposed | - | governance_planning | PROPOSED_NOT_ON_BOARD | - | yes | false |
| N-011 | proposed_new | proposed | - | p2p_interoperability | PROPOSED_NOT_ON_BOARD | - | yes | false |
| N-012 | proposed_new | proposed | - | sandbox_security_identity | PROPOSED_NOT_ON_BOARD | - | yes | false |
| N-013 | proposed_new | proposed | - | research_evaluation | PROPOSED_NOT_ON_BOARD | - | yes | false |
| N-014 | proposed_new | proposed | - | truth_evidence | PROPOSED_NOT_ON_BOARD | - | yes | false |

## 7. Sanitation и publication receipt

| Check | Result |
|---|---|
| Report review | PASS 182/182; final report SHA-256 совпадает с receipt. |
| Report raw substring scan | PASS; 6202 checked, 0 matches. |
| Report publication-policy terms | PASS; body 0, explained sanitation tail 1, final 1 для каждого searched term. Подробности в report section 15. |
| Triage publication-policy terms | PASS; 0 вхождений каждого searched term, для standalone и raw substring форм. |
| Absolute paths, IP и dashes | 0 в report и triage по automated pattern scan. |
| Local account и node identities | Отсутствуют. Public repository owner в canonical public links отчёта является intentional public source identifier. |
| Remote commit и PR verification | PENDING_AT_GENERATION; требуется после push. Здесь success не заявляется. |

Publication route: sanitized branch, one docs-only commit with exactly two files, затем draft PR в `main`. Direct push в `main` и merge запрещены. Перед push нужно заново проверить HEAD, branches, PRs, templates и publication rules.

