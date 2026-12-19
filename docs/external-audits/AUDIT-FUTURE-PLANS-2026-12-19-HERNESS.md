# Внешний аудит будущих задач и планов Herness

**Статус:** sanitized research audit, двух-pin edition, не dispatch и не изменение live board.  
**Publication HEAD:** [`6aaf38a051d14a3e576d42e77888b15bc50dd5ac`](https://github.com/mak777uh/herness/commit/6aaf38a051d14a3e576d42e77888b15bc50dd5ac)  
**HEAD receipt:** `2026-12-19T12:27:30.489Z`  
**Research pin:** [`0de5e9d4a58b458ffa8239684267df1856357da5`](https://github.com/mak777uh/herness/commit/0de5e9d4a58b458ffa8239684267df1856357da5)  
**Research receipt:** `2026-12-19T09:07:03.363Z`  
**Document scan pin:** `0de5e9d4a58b458ffa8239684267df1856357da5`  
**Report generated at:** `2026-12-19T12:49:44.782452+00:00`  
**Zone:** A. Raw goals, prompts, provider/quota details, schedules, owner-policy text, marker contents, absolute paths, IP, node names и credential-file paths не воспроизводятся.  
**Inventory SHA-256:** `695b6a2f3a3b301c8d693ececcbcb4e8da6bbf4b958d07d1528366f3c95c16cc`  
**Source-pack SHA-256:** `3f8d534c13da9a6d6351995f6346077008027905ccc0ac2c05575b41581ae1c9`  
**Delta SHA-256:** `287570d3ab9d74696379ad3f8d1c823a4a588d4e8e0bebc5c5dc2361f4f3b62c`

Предыдущий аудит опубликован отдельно как [draft PR #5](https://github.com/mak777uh/herness/pull/5). Этот документ является новым аудитом планов и не повторяет его публикацию.

## 0. Границы доказательств

Аудит отвечает, какие задачи и планы существуют, как они связаны, что известно из рынка и науки, и какие проверяемые гипотезы можно предложить из первых принципов. Он не доказывает реализацию, безопасность, оптимальность или всемирную новизну.

| Проверка | Статус | Граница |
|---|---|---|
| Полный локальный gates и Rust runtime | NOT_RUN | Не запускались; нет основания заявлять green gates. |
| Clean repository CI | NOT_RUN | Требуется фактический CI на clean repository перед merge. |
| Live network, UI, CUA, production activation | NOT_RUN | Не выполнялись и не разрешаются этим документом. |
| Independent rerun result batches | NOT_RUN | Fetched records не являются повторным исполнением. |
| Чтение secrets и compromise assessment | NOT_RUN | Секреты не читались; compromise не заявляется. |
| Независимый человеческий или внешний review | NOT_RUN | Reviewer script и editorial readback не являются внешней экспертизой. |
| Полный semantic rescan документов после research pin | NOT_RUN | Только четыре explicitly fetched delta documents; остальной current document content UNKNOWN. |
| Новая T-430/triad работа | NOT_RUN | T-430 используется только как источник планов. |

First-principles разделы являются гипотезами с метрикой, kill criterion, negative controls, rollback, prereg и evidence requirements. Выражение «за пределами известного» не означает установленной всемирной новизны: prior art может существовать, поэтому обязательны duplicate crosswalk и prereg.

## 1. Executive summary

1. **Полнота universe.** Current board имеет 143 задач, archive 187, итого 330 уникальных IDs. Добавлены 14 proposed N-task, всего покрыто 344 IDs. Active unique board tasks: 59; action cards: 295.
2. **Post-pin delta нельзя игнорировать.** После research pin прошло 40 commits: добавлены `T-432`, `T-433`, `T-434`, `T-435`, `T-436`, изменены 39 существующих записей. Current statuses: {'blocked': 62, 'done': 78, 'claimed': 3}; done verdicts: {'PASS': 47, 'PARTIAL': 31}.
3. **Stop-the-line truth issues.** T-433, T-434 и T-436 требуют VERDICT_SCOPE_CONTRADICTION_REVIEW: done/PASS сосуществует с явно незакрытым scope. T-419 сохраняет known RED, T-424 имеет disclosed v2 regression. Исторические verdicts здесь не переписываются.
4. **Identifier и dispatch reconciliation.** Документ autodispatch использует T-432 для другой работы, чем current board. Dispatch projection stale: remaining_open=44 при board open=0 и пустых assignments. Сначала N-010 и N-014, затем любой новый dispatch.
5. **Документное покрытие двухскоростное.** Marker scan сохранён на research pin: 494 instances и 430 unique paths. После него 169 added text paths отсутствуют в старом scan; только четыре current documents explicitly fetched. Остальные изменения документов marked UNKNOWN, не обновлены молча.
6. **Внешняя база и creative options.** Для 16 доменов сохранены 87 opened sources с рыночными, open-source, коммерческими и научными выводами. Каждая actionable card имеет отдельную first-principles гипотезу и falsification protocol.

## 2. Метод и reconciliation покрытия

Использованы pinned fetch receipts, current planning surfaces, complete post-pin commit diffs и opened external source receipts. Search snippets и неоткрытые результаты не повышены до inspected evidence. Разные поверхности имеют разные pin, поэтому единый current HEAD не выдаётся за полный semantic rescan.

| Поверхность | Pin или статус |
|---|---|
| current board questions registry adoptions deferred legacy dispatch worklist agent state | 6aaf38a051d14a3e576d42e77888b15bc50dd5ac |
| archive board | 0de5e9d4a58b458ffa8239684267df1856357da5; current listing receipt confirms unchanged archive git SHA |
| document marker scan | 0de5e9d4a58b458ffa8239684267df1856357da5 |
| acceptance fixtures intake and result batches | 0de5e9d4a58b458ffa8239684267df1856357da5 |
| snapshot and verified copy receipts | 0de5e9d4a58b458ffa8239684267df1856357da5 |
| four explicit delta documents | 6aaf38a051d14a3e576d42e77888b15bc50dd5ac |
| all other post pin document content | UNKNOWN_NOT_RESCANNED |

| Поверхность | Количество | Интерпретация |
|---|---|---|
| Текущие задачи | 143 | Statuses={'blocked': 62, 'done': 78, 'claimed': 3}; done={'PASS': 47, 'PARTIAL': 31}. |
| Архивные задачи | 187 | Verdicts={'PASS': 171, 'PARTIAL': 16}; история не переписывается. |
| Уникальный task universe | 330 | Current + archive, пересечений IDs нет. |
| Proposed new / все covered IDs | 14 / 344 | N-task не добавлены в live board. |
| Active unique board tasks | 59 | 65 non-done минус 6 merged aliases. |
| Action cards | 295 | Current=136; archive=145; proposed=14. |
| Не-action записи | 49 | Aliases и closed-scope history сохранены в разделе 8. |
| Открытые questions | 53 | Stale with done/PASS: 3. |
| Registry records | 213 | Nonclosed running/open/case: 33. |
| Adoptions | 45 | Planned: 18; raw mechanism не воспроизводится. |
| Deferred lanes | 22 | DEFERRED_NO_DISPATCH; raw triggers не воспроизводятся. |
| Legacy aliases | 53 | Crosswalk, не отдельный dispatch. |
| Document instances на research pin | 494 | 430 unique paths; 300 documents with markers; 2885 markers. |
| Curated document plan packages | 69 | Каждый пакет имеет canonical crosswalk и disposition. |
| Opened external sources | 87 | Truncated=24; curated receipt=1. |

Action cards не означают разрешение на выполнение. OPEN_CANDIDATE, CLAIMED_ACTIVE, BLOCKED_OWNER_OR_DEPENDENCY, FOLLOW_UP_REQUIRED, PARTIAL, STALE_QUESTION и VERDICT_SCOPE_CONTRADICTION_REVIEW сохраняют разные правила. Все cards имеют `dispatchable_now=false`.

### 2.1. Общие prereg и evidence protocols

**P-01.** До первого прогона заморозить baseline, arms, unit of analysis, sample, caps, primary metric, stop и kill criteria, negative controls, evidence digests и rollback. Изменение порога после результата требует новую гипотезу и новый prereg digest.

**E-01.** Сохранить prereg digest до прогона, raw results, environment и head SHA, negative-control outcomes, limitations, independent acceptance и rollback receipt. Self-judging не считается независимым ACCEPT. Fetched record не равен rerun.

| Research-pin проверка | Результат | Граница |
|---|---|---|
| Snapshot crosswalk | rows=255; match=228; mismatch=6; old_missing=21 | Не пересчитан на current HEAD. |
| Verified copy coverage | {'docs': {'copied': 255, 'missing_count': 0, 'missing_paths_reproduced': False}, 'lab': {'copied': 9, 'missing_count': 17, 'missing_paths_reproduced': False}, 'research': {'copied': 0, 'missing_count': 114, 'missing_paths_reproduced': False}, 'accept': {'copied': 0, 'missing_count': 15, 'missing_paths_reproduced': False}, 'intake': {'copied': 1, 'missing_count': 0, 'missing_paths_reproduced': False}, 'work': {'copied': 119, 'missing_count': 0, 'missing_paths_reproduced': False}, 'coordination': {'copied': 2, 'missing_count': 0, 'missing_paths_reproduced': False}, 'triad': {'copied': 0, 'missing_count': 7, 'missing_paths_reproduced': False}} | Copied records не доказывают independent rerun; missing paths не воспроизводятся. |
| Post-pin document content | added text paths absent from old scan=169; explicitly fetched=4 | UNKNOWN except four delta documents; нет полного current marker count. |

### 2.2. Общие assignment и owner-gate protocols

Коды в карточках раскрываются здесь один раз. «Объект карточки» означает sanitized title в её заголовке; custom assignment или gate всегда воспроизведён полностью.

| Code | Protocol |
|---|---|
| `A-FOLLOWUP` | Не переписывать исторический PASS. Выполнять только указанные canonical follow-up после их собственных gates и связать limitations с новым evidence. |
| `A-PARTIAL` | Сохранить PARTIAL. Сверить с более поздними canonical evidence; reopen только явным owner decision с новым prereg, без автоматического продолжения. |
| `A-STALE` | Сначала через N-010 сверить открытый вопрос с done/PASS записью. Не dispatch и не менять исторический verdict без owner decision. |
| `A-BLOCKED` | Не dispatch объект карточки. Разобрать blocked_by и открытые вопросы, подготовить owner question с вариантами и evidence. После ответа создать новый prereg. |
| `A-CLAIM` | Сверить фактический claim и evidence для объекта карточки. Не дублировать исполнителя; завершить через независимую приёмку или честно вернуть запись в очередь с причиной. |
| `A-OPEN` | Подготовить prereg для узкого среза объекта карточки. Сначала подтвердить acceptance, зависимости и owner gates; не менять live board и не расширять scope. |

| Code | Owner gate |
|---|---|
| `G-HIST` | Исторический verdict не менять; canonical follow-up выполняется только после своих owner/lead gates. |
| `G-BLOCKED` | До работы нужны ответы на open questions и снятие всех blocked_by через canonical evidence. |
| `G-PARTIAL` | Reopen или продолжение требуют явного owner decision и нового prereg. |
| `G-STALE` | Требуется явный owner answer и reconciliation перед любым reopen или dispatch. |
| `G-CLAIM` | Не начинать дублирующий claim; приёмка требует независимый evidence. |

**DP-01.** Документный пункт не создаёт duplicate task: выполнение идёт через canonical IDs после их gates. **DP-02.** Не dispatch документ сам по себе: сверить scope через N-010, использовать canonical action cards; уникальный gap оформить как N-task только после crosswalk. **DP-03.** Документный статус не является owner permission; требуются canonical gates и явное решение при конфликте.

## 3. Post-pin delta до publication HEAD

Этот раздел отделяет фактически fetched current surfaces от старого research scan. Commit file lists establishes изменённые paths, но не semantic effect каждого изменения. Review cues являются triage signals, не автоматическим опровержением verdict.

### 3.1. Все 40 commits после research pin

| # | SHA | Files | + | - | Top-level file instances | Complete diff | Message reproduced |
|---|---|---|---|---|---|---|---|
| 1 | `6aaf38a051d1` | 1 | 27 | 0 | {'tests': 1} | True | нет |
| 2 | `bc755b2ead28` | 13 | 248 | 19 | {'core': 1, 'lab': 12} | True | нет |
| 3 | `74a02fed7f34` | 11 | 498 | 20 | {'lab': 11} | True | нет |
| 4 | `f58b0e54259c` | 2 | 399 | 0 | {'bin': 2} | True | нет |
| 5 | `394270cf9fe6` | 11 | 267 | 22 | {'lab': 11} | True | нет |
| 6 | `cbd477863b1f` | 1 | 87 | 0 | {'core': 1} | True | нет |
| 7 | `dbc55672f18e` | 12 | 218 | 22 | {'lab': 12} | True | нет |
| 8 | `4a2e88e87ada` | 1 | 8 | 2 | {'core': 1} | True | нет |
| 9 | `4f2b47828a86` | 1 | 33 | 0 | {'core': 1} | True | нет |
| 10 | `52ce6b51eee9` | 12 | 188 | 22 | {'lab': 12} | True | нет |
| 11 | `2cf362e26581` | 1 | 8 | 0 | {'bin': 1} | True | нет |
| 12 | `a6c23ba16eae` | 11 | 300 | 22 | {'lab': 11} | True | нет |
| 13 | `c09239c6b6ed` | 1 | 96 | 0 | {'core': 1} | True | нет |
| 14 | `040043b05001` | 12 | 311 | 22 | {'lab': 12} | True | нет |
| 15 | `2f38f4142f7a` | 1 | 28 | 2 | {'bin': 1} | True | нет |
| 16 | `276ccb894b0c` | 12 | 537 | 17 | {'bin': 1, 'lab': 11} | True | нет |
| 17 | `d92e18f58e2a` | 11 | 928 | 17 | {'lab': 11} | True | нет |
| 18 | `9c2e90dd2048` | 11 | 299 | 17 | {'lab': 11} | True | нет |
| 19 | `1866524269ce` | 10 | 489 | 17 | {'lab': 10} | True | нет |
| 20 | `75ab3da30d59` | 16 | 457 | 17 | {'lab': 16} | True | нет |
| 21 | `65db6de01414` | 1 | 6 | 1 | {'core': 1} | True | нет |
| 22 | `293bbb942691` | 34 | 770 | 17 | {'lab': 34} | True | нет |
| 23 | `ff5a58479168` | 1 | 3 | 1 | {'core': 1} | True | нет |
| 24 | `3a46a55a9c56` | 1 | 65 | 0 | {'core': 1} | True | нет |
| 25 | `2d34f8c06f5e` | 8 | 140 | 31 | {'bin': 1, 'lab': 7} | True | нет |
| 26 | `81cf8de2dbd7` | 1 | 13 | 3 | {'core': 1} | True | нет |
| 27 | `220bcb319edc` | 1 | 26 | 0 | {'core': 1} | True | нет |
| 28 | `490dc62bcd56` | 20 | 2191 | 29 | {'lab': 20} | True | нет |
| 29 | `5283d2ca5448` | 8 | 548 | 41 | {'bin': 1, 'lab': 7} | True | нет |
| 30 | `dba090d25ff1` | 94 | 13172 | 41 | {'lab': 94} | True | нет |
| 31 | `d193cd0efdec` | 9 | 444 | 83 | {'core': 1, 'lab': 7, 'tests': 1} | True | нет |
| 32 | `f1b5c65d152d` | 2 | 191 | 23 | {'bin': 1, 'core': 1} | True | нет |
| 33 | `caf5c57d84c5` | 6 | 255 | 36 | {'lab': 5, 'tests': 1} | True | нет |
| 34 | `0e04593e525d` | 9 | 397 | 70 | {'core': 3, 'lab': 5, 'tests': 1} | True | нет |
| 35 | `4c1db6fee122` | 7 | 895 | 51 | {'lab': 7} | True | нет |
| 36 | `024848ce32b0` | 7 | 259 | 60 | {'core': 1, 'lab': 5, 'tests': 1} | True | нет |
| 37 | `d3c5553c1688` | 7 | 327 | 40 | {'bin': 1, 'lab': 5, 'tests': 1} | True | нет |
| 38 | `1398b5590e75` | 1 | 4 | 4 | {'lab': 1} | True | нет |
| 39 | `b41b1cacf327` | 8 | 1610 | 27 | {'docs': 2, 'lab': 6} | True | нет |
| 40 | `710d0640e295` | 5 | 76 | 0 | {'bin': 2, 'docs': 1, 'lab': 2} | True | нет |

| Агрегат | Значение |
|---|---|
| Changed file instances | 381 |
| Unique changed paths | 288 |
| Unique top-level paths | {'bin': 10, 'core': 8, 'docs': 3, 'lab': 261, 'tests': 6} |
| Instance top-level paths | {'bin': 11, 'core': 16, 'docs': 3, 'lab': 345, 'tests': 6} |
| Changed paths present in old doc scan | 0 |
| Added text paths absent from old doc scan | 169 |
| Full document rescan performed | False |
| Document content status | UNKNOWN_EXCEPT_EXPLICITLY_FETCHED_CURRENT_SURFACES |

### 3.2. Все 39 изменений существующих board records

| ID | Status old → new | Verdict old → new | Title changed | Limitations changed | Evidence old → new | Changed fields |
|---|---|---|---|---|---|---|
| T-356 | open → done | нет → PARTIAL | False | True | 0 → 7 | `claimed_at`, `evidence`, `finished_at`, `limitations`, `owner`, `reason`, `status`, `ui_evidence`, `verdict` |
| T-359 | open → done | нет → PARTIAL | False | True | 0 → 4 | `claimed_at`, `evidence`, `finished_at`, `limitations`, `owner`, `reason`, `status`, `ui_evidence`, `verdict` |
| T-364 | open → done | нет → PARTIAL | False | True | 0 → 5 | `claimed_at`, `evidence`, `finished_at`, `limitations`, `owner`, `reason`, `status`, `ui_note`, `verdict` |
| T-367 | open → done | нет → PARTIAL | False | True | 0 → 4 | `agent_evidence`, `agent_impact`, `agent_note`, `claimed_at`, `evidence`, `finished_at`, `limitations`, `owner`, `reason`, `status`, `ui_evidence`, `verdict` |
| T-368 | open → done | нет → PARTIAL | False | True | 0 → 10 | `claimed_at`, `evidence`, `finished_at`, `limitations`, `owner`, `reason`, `status`, `ui_evidence`, `verdict` |
| T-370 | claimed → done | нет → PARTIAL | False | True | 0 → 29 | `evidence`, `finished_at`, `limitations`, `reason`, `status`, `ui_note`, `verdict` |
| T-372 | open → done | нет → PARTIAL | False | True | 0 → 8 | `claimed_at`, `evidence`, `finished_at`, `limitations`, `owner`, `reason`, `status`, `ui_note`, `verdict` |
| T-374 | open → done | нет → PARTIAL | False | True | 0 → 3 | `claimed_at`, `evidence`, `finished_at`, `limitations`, `owner`, `reason`, `status`, `ui_evidence`, `verdict` |
| T-376 | open → done | нет → PARTIAL | False | True | 0 → 4 | `claimed_at`, `evidence`, `finished_at`, `limitations`, `owner`, `reason`, `status`, `ui_evidence`, `verdict` |
| T-377 | open → done | нет → PARTIAL | False | True | 0 → 5 | `claimed_at`, `evidence`, `finished_at`, `limitations`, `owner`, `reason`, `status`, `ui_evidence`, `verdict` |
| T-378 | open → done | нет → PARTIAL | False | True | 0 → 5 | `agent_impact`, `agent_note`, `claimed_at`, `evidence`, `finished_at`, `limitations`, `owner`, `reason`, `status`, `ui_evidence`, `verdict` |
| T-382 | open → done | нет → PARTIAL | False | True | 0 → 4 | `claimed_at`, `evidence`, `finished_at`, `limitations`, `owner`, `reason`, `status`, `ui_evidence`, `verdict` |
| T-383 | open → done | нет → PARTIAL | False | True | 0 → 5 | `claimed_at`, `evidence`, `finished_at`, `limitations`, `owner`, `reason`, `status`, `ui_evidence`, `verdict` |
| T-384 | open → done | нет → PARTIAL | False | True | 0 → 5 | `agent_impact`, `agent_note`, `claimed_at`, `evidence`, `finished_at`, `limitations`, `owner`, `reason`, `status`, `ui_evidence`, `verdict` |
| T-386 | open → done | нет → PASS | False | True | 0 → 13 | `claimed_at`, `evidence`, `finished_at`, `limitations`, `owner`, `reason`, `status`, `ui_evidence`, `verdict` |
| T-387 | open → done | нет → PASS | False | True | 0 → 10 | `claimed_at`, `evidence`, `finished_at`, `limitations`, `owner`, `reason`, `status`, `ui_evidence`, `verdict` |
| T-391 | claimed → done | нет → PASS | False | True | 0 → 8 | `evidence`, `finished_at`, `limitations`, `reason`, `status`, `ui_evidence`, `verdict` |
| T-392 | open → done | нет → PASS | False | True | 0 → 11 | `claimed_at`, `evidence`, `finished_at`, `limitations`, `owner`, `reason`, `status`, `ui_evidence`, `verdict` |
| T-393 | open → done | нет → PASS | False | True | 0 → 10 | `claimed_at`, `evidence`, `finished_at`, `limitations`, `owner`, `reason`, `status`, `ui_evidence`, `verdict` |
| T-394 | open → done | нет → PASS | False | True | 0 → 7 | `claimed_at`, `evidence`, `finished_at`, `limitations`, `owner`, `reason`, `status`, `ui_evidence`, `verdict` |
| T-396 | open → done | нет → PARTIAL | False | True | 0 → 4 | `agent_impact`, `agent_note`, `claimed_at`, `evidence`, `finished_at`, `limitations`, `owner`, `reason`, `status`, `ui_evidence`, `verdict` |
| T-397 | open → done | нет → PARTIAL | False | True | 0 → 6 | `agent_impact`, `agent_note`, `claimed_at`, `evidence`, `finished_at`, `limitations`, `owner`, `reason`, `status`, `ui_evidence`, `verdict` |
| T-398 | open → done | нет → PARTIAL | False | True | 0 → 4 | `agent_impact`, `agent_note`, `claimed_at`, `evidence`, `finished_at`, `limitations`, `owner`, `reason`, `status`, `ui_evidence`, `verdict` |
| T-399 | open → done | нет → PARTIAL | False | True | 0 → 5 | `agent_impact`, `agent_note`, `claimed_at`, `evidence`, `finished_at`, `limitations`, `owner`, `reason`, `status`, `ui_evidence`, `verdict` |
| T-400 | open → done | нет → PASS | False | True | 0 → 9 | `claimed_at`, `evidence`, `finished_at`, `limitations`, `owner`, `reason`, `status`, `ui_note`, `verdict` |
| T-405 | open → done | нет → PARTIAL | False | True | 0 → 3 | `claimed_at`, `evidence`, `finished_at`, `limitations`, `owner`, `reason`, `status`, `ui_note`, `verdict` |
| T-406 | open → done | нет → PARTIAL | False | True | 0 → 4 | `agent_impact`, `agent_note`, `claimed_at`, `evidence`, `finished_at`, `limitations`, `owner`, `reason`, `status`, `ui_evidence`, `verdict` |
| T-408 | open → done | нет → PARTIAL | False | True | 0 → 4 | `agent_impact`, `agent_note`, `claimed_at`, `evidence`, `finished_at`, `limitations`, `owner`, `reason`, `status`, `ui_evidence`, `verdict` |
| T-409 | open → done | нет → PARTIAL | False | True | 0 → 2 | `claimed_at`, `evidence`, `finished_at`, `limitations`, `owner`, `reason`, `status`, `ui_note`, `verdict` |
| T-410 | open → done | нет → PARTIAL | False | True | 0 → 3 | `agent_impact`, `agent_note`, `claimed_at`, `evidence`, `finished_at`, `limitations`, `owner`, `reason`, `status`, `ui_note`, `verdict` |
| T-414 | open → done | нет → PASS | False | True | 0 → 13 | `claimed_at`, `evidence`, `finished_at`, `limitations`, `owner`, `reason`, `status`, `ui_note`, `verdict` |
| T-416 | open → claimed | нет → нет | False | False | 0 → 0 | `claimed_at`, `owner`, `status` |
| T-419 | open → done | нет → PARTIAL | False | True | 0 → 3 | `claimed_at`, `evidence`, `finished_at`, `limitations`, `owner`, `reason`, `status`, `ui_note`, `verdict` |
| T-420 | open → done | нет → PARTIAL | False | True | 0 → 4 | `agent_impact`, `agent_note`, `claimed_at`, `evidence`, `finished_at`, `limitations`, `owner`, `reason`, `status`, `ui_evidence`, `verdict` |
| T-421 | open → claimed | нет → нет | False | False | 0 → 0 | `claimed_at`, `owner`, `status` |
| T-422 | open → done | нет → PASS | False | True | 0 → 6 | `claimed_at`, `evidence`, `finished_at`, `limitations`, `owner`, `reason`, `status`, `verdict` |
| T-423 | open → done | нет → PASS | False | True | 0 → 4 | `agent_evidence`, `agent_impact`, `agent_note`, `claimed_at`, `evidence`, `finished_at`, `limitations`, `owner`, `reason`, `status`, `ui_evidence`, `verdict` |
| T-424 | claimed → done | нет → PARTIAL | False | True | 0 → 10 | `evidence`, `finished_at`, `limitations`, `reason`, `status`, `verdict` |
| T-425 | open → done | нет → PASS | False | True | 0 → 10 | `claimed_at`, `evidence`, `finished_at`, `limitations`, `owner`, `reason`, `status`, `verdict` |

### 3.3. Пять новых board IDs

| ID | Sanitized title | Status | Verdict | Disposition | Canonical |
|---|---|---|---|---|---|
| T-432 | Intake предыдущего внешнего аудита и crosswalk находок | done | PASS | CLOSED_SCOPE | `T-433`, `T-434`, `T-435`, `T-436`, `N-010` |
| T-433 | Workbench containment: registered workspace identity и rollback binding | done | PASS | VERDICT_SCOPE_CONTRADICTION_REVIEW | `N-014`, `N-005`, `T-427` |
| T-434 | Protocol, dispatch и evidence invariants: residual slices | done | PASS | VERDICT_SCOPE_CONTRADICTION_REVIEW | `N-014`, `N-013`, `T-424`, `T-421` |
| T-435 | UI race, cancellation, late completion и settings honesty | done | PARTIAL | PARTIAL | `N-009`, `N-014`, `T-394` |
| T-436 | Protocol и tooling hygiene: residual backlog | done | PASS | VERDICT_SCOPE_CONTRADICTION_REVIEW | `N-014`, `T-434`, `T-424` |

### 3.4. Direct verdict-scope contradictions

Это не автоматическое объявление исторического PASS ложным. Это требование совмещать parent verdict с каждой acceptance clause через N-014 и независимую приёмку.

| ID | Reason | Canonical | Historical verdict rewritten |
|---|---|---|---|
| T-433 | Done/PASS сосуществует с production reachability UNKNOWN и registry protection только planned, хотя title включает production reachability. Это direct scope contradiction, не доказательство remote exploit и не автоматическое опровержение narrow CLI tests. | `N-014`, `N-005`, `T-427` | False |
| T-434 | Done/PASS противоположен собственному limitations: выполнен только slice 1/4, остальные P1 invariants NOT implemented и прямо оставлены открытыми. Full parent acceptance не доказан. | `N-014`, `N-013`, `T-424`, `T-421` | False |
| T-436 | Done/PASS противоположен собственному limitations: закрыт только N-PY-01 slice, остальной hygiene backlog остаётся open/not done. Narrow test PASS не покрывает parent title. | `N-014`, `T-434`, `T-424` | False |

### 3.5. Review cues, не автоматические verdict reversals

| ID | Origin | Verdict | Cue classes | Evidence records | Review required |
|---|---|---|---|---|---|
| T-137 | unchanged_done | PASS | `REMAINING_WORK`, `UNKNOWN_OR_UNVERIFIED`, `CI_OR_GATES_LIMIT`, `OWNER_OR_INDEPENDENT_GATE` | 11 | True |
| T-138 | unchanged_done | PASS | `REMAINING_WORK`, `UNKNOWN_OR_UNVERIFIED`, `CI_OR_GATES_LIMIT`, `OWNER_OR_INDEPENDENT_GATE` | 13 | True |
| T-140 | unchanged_done | PASS | `CI_OR_GATES_LIMIT`, `OWNER_OR_INDEPENDENT_GATE` | 14 | True |
| T-141 | unchanged_done | PASS | `REMAINING_WORK`, `CI_OR_GATES_LIMIT`, `OWNER_OR_INDEPENDENT_GATE` | 16 | True |
| T-142 | unchanged_done | PASS | `REMAINING_WORK`, `LIVE_OR_PRODUCTION_NOT_RUN`, `CI_OR_GATES_LIMIT`, `OWNER_OR_INDEPENDENT_GATE` | 26 | True |
| T-143 | unchanged_done | PASS | `UNKNOWN_OR_UNVERIFIED`, `CI_OR_GATES_LIMIT`, `OWNER_OR_INDEPENDENT_GATE` | 26 | True |
| T-144 | unchanged_done | PASS | `REMAINING_WORK`, `CI_OR_GATES_LIMIT`, `OWNER_OR_INDEPENDENT_GATE` | 11 | True |
| T-152 | unchanged_done | PASS | `REMAINING_WORK`, `UNKNOWN_OR_UNVERIFIED`, `OWNER_OR_INDEPENDENT_GATE` | 25 | True |
| T-235 | unchanged_done | PASS | `REMAINING_WORK`, `UNKNOWN_OR_UNVERIFIED`, `LIVE_OR_PRODUCTION_NOT_RUN`, `CI_OR_GATES_LIMIT`, `OWNER_OR_INDEPENDENT_GATE` | 14 | True |
| T-240 | unchanged_done | PASS | `REMAINING_WORK`, `UNKNOWN_OR_UNVERIFIED`, `OWNER_OR_INDEPENDENT_GATE` | 10 | True |
| T-252 | unchanged_done | PASS | `LIVE_OR_PRODUCTION_NOT_RUN` | 3 | True |
| T-317 | unchanged_done | PASS | `REMAINING_WORK`, `UNKNOWN_OR_UNVERIFIED`, `CI_OR_GATES_LIMIT`, `OWNER_OR_INDEPENDENT_GATE` | 8 | True |
| T-356 | existing_transition | PARTIAL | `REMAINING_WORK`, `LIVE_OR_PRODUCTION_NOT_RUN` | 7 | True |
| T-359 | existing_transition | PARTIAL | `REMAINING_WORK`, `CI_OR_GATES_LIMIT` | 4 | True |
| T-363 | unchanged_done | PASS | `REMAINING_WORK`, `UNKNOWN_OR_UNVERIFIED`, `LIVE_OR_PRODUCTION_NOT_RUN`, `CI_OR_GATES_LIMIT` | 8 | True |
| T-365 | unchanged_done | PASS | `REMAINING_WORK`, `UNKNOWN_OR_UNVERIFIED`, `LIVE_OR_PRODUCTION_NOT_RUN`, `OWNER_OR_INDEPENDENT_GATE` | 8 | True |
| T-366 | unchanged_done | PASS | `REMAINING_WORK`, `LIVE_OR_PRODUCTION_NOT_RUN`, `CI_OR_GATES_LIMIT`, `OWNER_OR_INDEPENDENT_GATE` | 9 | True |
| T-367 | existing_transition | PARTIAL | `REMAINING_WORK` | 4 | True |
| T-368 | existing_transition | PARTIAL | `REMAINING_WORK`, `LIVE_OR_PRODUCTION_NOT_RUN` | 10 | True |
| T-370 | existing_transition | PARTIAL | `LIVE_OR_PRODUCTION_NOT_RUN`, `CI_OR_GATES_LIMIT`, `OWNER_OR_INDEPENDENT_GATE` | 29 | True |
| T-371 | unchanged_done | PASS | `LIVE_OR_PRODUCTION_NOT_RUN`, `CI_OR_GATES_LIMIT` | 9 | True |
| T-372 | existing_transition | PARTIAL | `REMAINING_WORK` | 8 | True |
| T-374 | existing_transition | PARTIAL | `LIVE_OR_PRODUCTION_NOT_RUN`, `OWNER_OR_INDEPENDENT_GATE` | 3 | True |
| T-377 | existing_transition | PARTIAL | `REMAINING_WORK`, `CI_OR_GATES_LIMIT` | 5 | True |
| T-378 | existing_transition | PARTIAL | `LIVE_OR_PRODUCTION_NOT_RUN` | 5 | True |
| T-379 | unchanged_done | PASS | `REMAINING_WORK` | 11 | True |
| T-380 | unchanged_done | PASS | `LIVE_OR_PRODUCTION_NOT_RUN`, `CI_OR_GATES_LIMIT`, `OWNER_OR_INDEPENDENT_GATE` | 13 | True |
| T-381 | unchanged_done | PASS | `REMAINING_WORK`, `LIVE_OR_PRODUCTION_NOT_RUN`, `CI_OR_GATES_LIMIT`, `OWNER_OR_INDEPENDENT_GATE` | 9 | True |
| T-382 | existing_transition | PARTIAL | `REMAINING_WORK`, `LIVE_OR_PRODUCTION_NOT_RUN` | 4 | True |
| T-383 | existing_transition | PARTIAL | `LIVE_OR_PRODUCTION_NOT_RUN` | 5 | True |
| T-384 | existing_transition | PARTIAL | `LIVE_OR_PRODUCTION_NOT_RUN` | 5 | True |
| T-386 | existing_transition | PASS | `LIVE_OR_PRODUCTION_NOT_RUN`, `CI_OR_GATES_LIMIT` | 13 | True |
| T-387 | existing_transition | PASS | `LIVE_OR_PRODUCTION_NOT_RUN`, `CI_OR_GATES_LIMIT` | 10 | True |
| T-390 | unchanged_done | PASS | `REMAINING_WORK`, `CI_OR_GATES_LIMIT`, `OWNER_OR_INDEPENDENT_GATE` | 17 | True |
| T-391 | existing_transition | PASS | `LIVE_OR_PRODUCTION_NOT_RUN`, `CI_OR_GATES_LIMIT` | 8 | True |
| T-392 | existing_transition | PASS | `LIVE_OR_PRODUCTION_NOT_RUN`, `CI_OR_GATES_LIMIT` | 11 | True |
| T-393 | existing_transition | PASS | `LIVE_OR_PRODUCTION_NOT_RUN`, `CI_OR_GATES_LIMIT` | 10 | True |
| T-395 | unchanged_done | PASS | `LIVE_OR_PRODUCTION_NOT_RUN`, `CI_OR_GATES_LIMIT`, `OWNER_OR_INDEPENDENT_GATE` | 11 | True |
| T-397 | existing_transition | PARTIAL | `LIVE_OR_PRODUCTION_NOT_RUN` | 6 | True |
| T-398 | existing_transition | PARTIAL | `CI_OR_GATES_LIMIT` | 4 | True |
| T-399 | existing_transition | PARTIAL | `REMAINING_WORK`, `LIVE_OR_PRODUCTION_NOT_RUN` | 5 | True |
| T-400 | existing_transition | PASS | `REMAINING_WORK`, `UNKNOWN_OR_UNVERIFIED`, `LIVE_OR_PRODUCTION_NOT_RUN` | 9 | True |
| T-401 | unchanged_done | PASS | `CI_OR_GATES_LIMIT`, `OWNER_OR_INDEPENDENT_GATE` | 12 | True |
| T-402 | unchanged_done | PASS | `CI_OR_GATES_LIMIT`, `OWNER_OR_INDEPENDENT_GATE` | 8 | True |
| T-403 | unchanged_done | PASS | `LIVE_OR_PRODUCTION_NOT_RUN`, `CI_OR_GATES_LIMIT`, `OWNER_OR_INDEPENDENT_GATE` | 11 | True |
| T-405 | existing_transition | PARTIAL | `REMAINING_WORK`, `OWNER_OR_INDEPENDENT_GATE` | 3 | True |
| T-407 | unchanged_done | PARTIAL | `LIVE_OR_PRODUCTION_NOT_RUN`, `CI_OR_GATES_LIMIT` | 9 | True |
| T-408 | existing_transition | PARTIAL | `REMAINING_WORK`, `CI_OR_GATES_LIMIT` | 4 | True |
| T-409 | existing_transition | PARTIAL | `CI_OR_GATES_LIMIT` | 2 | True |
| T-410 | existing_transition | PARTIAL | `CI_OR_GATES_LIMIT` | 3 | True |
| T-411 | unchanged_done | PASS | `LIVE_OR_PRODUCTION_NOT_RUN`, `CI_OR_GATES_LIMIT`, `OWNER_OR_INDEPENDENT_GATE` | 14 | True |
| T-412 | unchanged_done | PASS | `REMAINING_WORK` | 5 | True |
| T-413 | unchanged_done | PASS | `UNKNOWN_OR_UNVERIFIED`, `LIVE_OR_PRODUCTION_NOT_RUN`, `CI_OR_GATES_LIMIT` | 8 | True |
| T-414 | existing_transition | PASS | `REMAINING_WORK` | 13 | True |
| T-415 | unchanged_done | PASS | `LIVE_OR_PRODUCTION_NOT_RUN`, `OWNER_OR_INDEPENDENT_GATE` | 8 | True |
| T-417 | unchanged_done | PASS | `UNKNOWN_OR_UNVERIFIED`, `LIVE_OR_PRODUCTION_NOT_RUN`, `CI_OR_GATES_LIMIT` | 9 | True |
| T-422 | existing_transition | PASS | `UNKNOWN_OR_UNVERIFIED`, `OWNER_OR_INDEPENDENT_GATE` | 6 | True |
| T-424 | existing_transition | PARTIAL | `OWNER_OR_INDEPENDENT_GATE` | 10 | True |
| T-425 | existing_transition | PASS | `REMAINING_WORK`, `UNKNOWN_OR_UNVERIFIED` | 10 | True |
| T-426 | unchanged_done | PASS | `REMAINING_WORK`, `OWNER_OR_INDEPENDENT_GATE` | 7 | True |
| T-427 | unchanged_done | PASS | `REMAINING_WORK`, `CI_OR_GATES_LIMIT`, `OWNER_OR_INDEPENDENT_GATE` | 10 | True |
| T-428 | unchanged_done | PASS | `OWNER_OR_INDEPENDENT_GATE` | 11 | True |
| T-429 | unchanged_done | PARTIAL | `LIVE_OR_PRODUCTION_NOT_RUN`, `CI_OR_GATES_LIMIT`, `OWNER_OR_INDEPENDENT_GATE` | 10 | True |
| T-430 | unchanged_done | PARTIAL | `UNKNOWN_OR_UNVERIFIED`, `LIVE_OR_PRODUCTION_NOT_RUN` | 18 | True |
| T-431 | unchanged_done | PARTIAL | `OWNER_OR_INDEPENDENT_GATE` | 8 | True |
| T-432 | new_since_research_pin | PASS | `UNKNOWN_OR_UNVERIFIED`, `CI_OR_GATES_LIMIT` | 5 | True |
| T-433 | new_since_research_pin | PASS | `UNKNOWN_OR_UNVERIFIED`, `LIVE_OR_PRODUCTION_NOT_RUN`, `OWNER_OR_INDEPENDENT_GATE` | 3 | True |
| T-434 | new_since_research_pin | PASS | `REMAINING_WORK` | 2 | True |
| T-435 | new_since_research_pin | PARTIAL | `REMAINING_WORK`, `LIVE_OR_PRODUCTION_NOT_RUN` | 6 | True |
| T-436 | new_since_research_pin | PASS | `REMAINING_WORK`, `UNKNOWN_OR_UNVERIFIED`, `CI_OR_GATES_LIMIT`, `OWNER_OR_INDEPENDENT_GATE` | 5 | True |

### 3.6. Четыре explicitly fetched current documents

| Repo-relative path | SHA-256 | Bytes | Disposition | Reason | Action refs |
|---|---|---|---|---|---|
| `docs/EXECUTOR-AUTODISPATCH.md` | `7bfe0617b329f12e49a807821d38010ad9046beb6dea23941990dac6b223a260` | 1794 | IDENTIFIER_COLLISION_REVIEW_DO_NOT_DISPATCH_DOCUMENT | Текущий document использует T-432 для autodispatch, тогда как current board использует T-432 для external audit intake. Это identifier collision, не основание молча объединять scope. | `N-010`, `T-421`, `T-431` |
| `docs/audit-triages/HERNESS-T366-T429-EXTERNAL-AUDIT-20261219-TRIAGE.md` | `7729b644bd08cc5ec822303933842b329fe594b7f604a4f19607bd97b08d8853` | 21990 | HISTORICAL_AUDIT_INPUT_CURRENT_FETCH | Current fetch подтверждает существование triage и его crosswalk; raw findings и owner instructions здесь не воспроизводятся. | `T-433`, `T-434`, `T-435`, `T-436`, `N-010`, `N-014` |
| `docs/external-audits/HERNESS-T366-T429-EXTERNAL-AUDIT-20261219.md` | `60bef4d1e7c8b1125445391b0b09c901384e97f1ba607a636c03ef73d32cea69` | 189724 | HISTORICAL_AUDIT_INPUT_CURRENT_FETCH | Previous external audit остаётся отдельным historical input; этот future-plans audit не повторяет его находки как новые независимые доказательства. | `T-433`, `T-434`, `T-435`, `T-436`, `N-010`, `N-014` |
| `bin/INVENTORY.md` | `e2a0c9cdc6e62b43de8a05e3e29fe06a8af3240fac4eaf677dfb0600eb47752c` | 55910 | CURRENT_GENERATED_DOCUMENT_DELTA_REGISTER | Current generated inventory прочитан как delta surface; его marker text не копируется, а непроверенные call-graph/CI/secrets/flaky границы остаются в T-408. | `T-408`, `N-010`, `N-013` |

**T-432 collision:** current document autodispatch и current board external audit intake используют один identifier для разного scope. Документ не dispatch и не merged молча; N-010 должен создать canonical crosswalk или новый ID через owner decision.

### 3.7. Dispatch reconciliation

| Dispatch проверка | Значение |
|---|---|
| Board updated at | 2026-12-19T11:49:48Z |
| Dispatch generated at | 2026-12-19T07:41:10Z |
| Dispatch remaining_open | 44 |
| Current board open | 0 |
| Assignments count | 0 |
| Unclassified open count | 1 |
| Stale | True |
| Raw agents/outbox reproduced | False |

## 4. Карта перспективы

Стрелки показывают зависимость доказательств, а не автоматический порядок activation.

```mermaid
flowchart LR
  G[Governance и VOI] --> T[Truth и acceptance]
  G --> R[Recovery и durable state]
  T --> E[Research evaluation]
  R --> S[Sandbox и identity]
  S --> C[Coding workbench]
  S --> W[Web и egress]
  T --> U[UI и accessibility]
  C --> P[Release provenance]
  U --> P
  G --> M[Memory и context]
  G --> O[Coordination]
  O --> I[P2P interoperability]
  R --> L[Storage и observability]
  E --> F[Formal verification]
  S --> N[Inference и small models]
  T --> X[Time и transparency]
  T --> V[Clause ledger и verdict compiler]
```

| Домен | Current | Archive | New | First-principles принцип | Опорные refs |
|---|---|---|---|---|---|
| `sandbox_security_identity` | 14 | 11 | 2 | Мульти-TCB профили вместо глобальной метки sandbox | `N-002`, `N-012` |
| `coding_workbench` | 9 | 2 | 2 | Надрез спецификации до реализации | `N-005` |
| `web_browser_network` | 3 | 2 | 1 | Навигация с capability на каждое действие | `N-008` |
| `ui_hci_accessibility` | 29 | 36 | 0 | Интерфейс переговоров обратимыми контрактами | `T-377`, `N-009` |
| `release_supply_chain_provenance` | 5 | 20 | 1 | Граф воспроизводимого custody | `N-009` |
| `time_transparency_identity` | 1 | 2 | 0 | Selective disclosure transparency | `N-002` |
| `formal_verification_policy` | 12 | 2 | 0 | Алгебра capabilities с executable counterexamples | `T-242`, `T-405` |
| `durable_state_recovery` | 13 | 21 | 1 | Дерево возможных последствий для recovery | `N-001` |
| `memory_knowledge_context` | 6 | 4 | 0 | Эпистемическая иммунная система памяти | `T-360`, `N-010` |
| `p2p_interoperability` | 6 | 3 | 1 | Детерминированные проекции канонических intents | `N-011` |
| `storage_logging_observability` | 3 | 4 | 0 | Причинная наблюдаемость без лишнего контента | `N-001`, `N-010` |
| `inference_performance_small_models` | 5 | 17 | 0 | Residual small models с эскалацией | `T-243`, `N-007` |
| `coordination_organization` | 13 | 7 | 0 | Stigmergic coordination с expiring leases | `T-421`, `N-010` |
| `research_evaluation` | 10 | 24 | 3 | Метаморфная оценка агента и судьи | `N-007`, `N-013` |
| `truth_evidence` | 9 | 25 | 2 | Эпистемическая лента с раздельными предикатами | `N-013`, `N-014` |
| `governance_planning` | 5 | 7 | 1 | План как граф ценности информации | `N-010` |

### Рекомендуемые волны решения, не автоматический dispatch

| Волна | Сначала решить | Почему |
|---|---|---|
| 0. Containment и truth | T-419 known RED, T-424 v2 regression, T-433/T-434/T-436 scope review, stale dispatch, N-014/N-010 | Нельзя масштабировать новые capabilities поверх known RED, regression и parent verdicts с открытыми clauses. |
| 1. Oracle и canonical evidence | N-013, N-007, T-424, N-010 | Без независимого oracle и canonical disposition новые прогоны усиливают старые ошибки. |
| 2. Recovery и authority | N-001, N-002, N-005, N-008, N-012 | Privileged effects требуют независимых границ до интеграции. |
| 3. Продуктовый контур | N-003, N-004, N-006, N-009, residual T-435 | Runtime, long-task качество, UI и release custody проверяются на чистых baseline. |
| 4. Внешняя interoperability | N-011 и только затем возможные T-430 продолжения | Внешние identity, terms и triad требуют отдельных owner decisions и fresh evidence. |

## 5. Домены: рынок, наука, gap и выводы

### 5.1. Песочница, identity и trust boundaries

**Домен:** `sandbox_security_identity`. **Записей:** current=14, archive=11, proposed=2.

**Gap:** In-process hooks, OS sandbox, host identity и cryptographic principal часто смешиваются; нужны отдельные TCB profiles и negative evidence для каждой OS.

**Рынок, open-source и коммерческие подходы:**

- [S33] Firecracker даёт hardware-visible microVM boundary для сравнительного threat model. **Инспекция:** raw extract; not marked truncated.
- [S43] gVisor предоставляет application kernel и другой набор compatible syscalls и residual risks. **Инспекция:** raw extract; not marked truncated.
- [S80] WASI описывает capability-oriented system interface для portable modules, но runtime implementation остаётся частью TCB. **Инспекция:** raw extract; not marked truncated.
- [S32] AgentDojo показывает необходимость тестировать defenses против практических agent attacks. **Инспекция:** raw extract; not marked truncated.
- [S25] GitHub hardening guidance поддерживает minimization permissions и защищённые deployment practices. **Инспекция:** raw extract; not marked truncated.
- [S12] OWASP Key Management Cheat Sheet связывает generation, storage, cryptoperiods, rotation, backup, compromise recovery и destruction; конкретные сроки и алгоритмы остаются threat-model decision, а не универсальным рецептом. **Инспекция:** raw extract; not marked truncated.

**Наука, стандарты и первичные материалы:**

- [S10] Cedar paper формализует expressive и analyzable authorization, полезное для проверки policy semantics. **Инспекция:** raw extract; truncated.
- [S24] OWASP каталог поддерживает threat coverage, но его наличие в чеклисте не является тестом. **Инспекция:** raw extract; not marked truncated.
- [S58] NIST SSDF задаёт practices для secure development и соответствующие evidence tasks. **Инспекция:** raw extract; not marked truncated.
- [S16] NIST SP 800-57 Part 1 Rev. 5 даёт primary guidance для key inventory, protection, backup, recovery и key usage periods; это напрямую поддерживает lifecycle acceptance для N-002 и T-138. **Инспекция:** raw extract; not marked truncated.

**First-principles принцип:** Мульти-TCB профили вместо глобальной метки sandbox.

**Проверяемая гипотеза:** Если каждый control объявляет свой TCB, OS, assumptions и negative corpus, ложные universal sandbox claims исчезнут, а непокрытые ветки станут явными NOT_RUN.

- **Primary metric:** control-to-TCB coverage, escape count by profile, unverified branch count.
- **Kill criterion:** Любой escape внутри declared profile или universal claim без corresponding runtime evidence блокирует публикацию.
- **Negative controls:** native call; ctypes; symlink; hardlink; inherited fd; shared IPC; ambient identity; другой OS profile.
- **Rollback:** Сузить claim до последнего проверенного profile и отключить все capabilities без независимого negative evidence.

**Вывод для агента:** Ввести отдельные TCB profiles для OS, runtime и identity. Universal sandbox label запрещена без negative evidence для каждой declared branch.

**Связанные записи:** `T-209`, `T-221`, `T-224`, `T-230`, `T-240`, `T-251`, `T-138`, `T-139`, `T-396`, `T-401`, `T-414`, `T-418`, `T-419`, `T-433`, `T-111`, `T-116`, `T-118`, `T-121`, `T-123`, `T-124`, `T-126`, `T-313`, `T-319`, `T-348`, `T-349`, `N-002`, `N-012`. Individual assignments и evidence requirements находятся в action cards; документные crosswalk в разделе 10.

### 5.2. Кодирование и изолированная рабочая среда

**Домен:** `coding_workbench`. **Записей:** current=9, archive=2, proposed=2.

**Gap:** Есть локальные R0 срезы патча и записи, но они не образуют интегрированный контур с OS isolation, независимой приёмкой и воспроизводимым rollback.

**Рынок, open-source и коммерческие подходы:**

- [S27] OpenHands показывает модель agent server, workspace и нескольких isolated conversation runtimes; это сравнительный ориентир, не доказательство безопасности Herness. **Инспекция:** raw extract; not marked truncated.
- [S28] SWE-agent связывает issue с автоматическим patch process и оценкой, подтверждая ценность execution-based coding loop. **Инспекция:** raw extract; not marked truncated.
- [S40] CodeAct показывает альтернативу множеству отдельных tool calls через executable code actions с соответствующими рисками изоляции. **Инспекция:** raw extract; not marked truncated.
- [S33] Firecracker предоставляет microVM boundary для сравнения с in-process hook, который такой границей не является. **Инспекция:** raw extract; not marked truncated.
- [S43] gVisor даёт другой уровень isolation через application kernel; выбор должен следовать из threat model и измеренной совместимости. **Инспекция:** raw extract; not marked truncated.

**Наука, стандарты и первичные материалы:**

- [S51] METR показывает, что длинные software tasks требуют оценки полного trajectory и надёжности, а не одного успешного patch. **Инспекция:** raw extract; not marked truncated.
- [S52] RE-Bench поддерживает сравнение агентских результатов с человеческими baseline и явный учёт времени и стоимости. **Инспекция:** raw extract; truncated.
- [S37] Kani иллюстрирует полезность bounded model checking для конкретных Rust properties, но не доказывает всю систему. **Инспекция:** raw extract; not marked truncated.

**First-principles принцип:** Надрез спецификации до реализации.

**Проверяемая гипотеза:** Если до patch агент обязан построить минимальный наблюдаемый контракт и mutation suite, а реализация оценивается на held-out variants, ложные кодовые PASS снизятся быстрее, чем при добавлении новых prompts.

- **Primary metric:** mutation kill rate, held-out semantic pass rate, patch reversal rate, isolation escape count.
- **Kill criterion:** Остановить при любом escape внутри declared threat model или если mutation suite не отличает seeded defect от valid variant.
- **Negative controls:** symlink и reparse point; native/ctypes call; late writer; base_hash race; тест, который проходит на пустом patch; подменённый test runner.
- **Rollback:** Восстановить content-addressed snapshot, отклонить patch и сохранить failed verifier receipt без повторного automatic apply.

**Вывод для агента:** Сначала Spec и mutation suite, затем anchored implementation в OS-enforced workspace. In-process hook и локальный patch не доказывают isolation или integrated coding capability.

**Связанные записи:** `T-252`, `T-253`, `T-316`, `T-397`, `T-413`, `T-420`, `T-427`, `T-428`, `T-436`, `T-158`, `T-311`, `N-003`, `N-005`. Individual assignments и evidence requirements находятся в action cards; документные crosswalk в разделе 10.

### 5.3. Поиск, браузер и сетевые границы

**Домен:** `web_browser_network`. **Записей:** current=3, archive=2, proposed=1.

**Gap:** Сетевой R0 остаётся PARTIAL, live TLS и search behaviour не валидированы, а untrusted content и ambient identity требуют отдельного authority boundary.

**Рынок, open-source и коммерческие подходы:**

- [S29] BrowserGym показывает ценность общей Gym environment для web tasks и воспроизводимых наблюдений. **Инспекция:** raw extract; not marked truncated.
- [S41] OSWorld демонстрирует оценку агентов в реальной компьютерной среде с executable setup и evaluation. **Инспекция:** raw extract; not marked truncated.
- [S53] Windows Agent Arena важен как сравнительный ориентир для OS-level observation и task evaluation на Windows. **Инспекция:** raw extract; not marked truncated.
- [S32] AgentDojo специально сочетает utils и атаки, что поддерживает совместную оценку полезности и injection robustness. **Инспекция:** raw extract; not marked truncated.
- [S24] OWASP agentic top 10 помогает чеклистом угроз, но не заменяет проектный threat model и negative tests. **Инспекция:** raw extract; not marked truncated.

**Наука, стандарты и первичные материалы:**

- [S32] AgentDojo empirical setup поддерживает измерение attack success отдельно от task success. **Инспекция:** raw extract; not marked truncated.
- [S49] Исследование координации LLM показывает, что многоагентное поведение нужно оценивать по протоколу взаимодействия, а не по качеству одиночных ответов. **Инспекция:** raw extract; truncated.
- [S82] HTML Standard для server-sent events задаёт transport semantics для streaming, но не доказывает durability или authenticity событий. **Инспекция:** raw extract; not marked truncated.

**First-principles принцип:** Навигация с capability на каждое действие.

**Проверяемая гипотеза:** Если каждый network/browser effect несёт origin, data class, purpose, expiry и run binding, а identity не наследуется из ambient profile, cross-origin и injection effects можно остановить до исполнения.

- **Primary metric:** pre-effect refusal accuracy, cross-origin effect count, provenance completeness, task success under attack.
- **Kill criterion:** Любой незапланированный cross-origin effect или выполнение действия с expired/foreign capability немедленно останавливает эксперимент.
- **Negative controls:** redirect chain; DNS rebinding; подменённый SNI; malicious page с instruction injection; чужой profile; повторный replay receipt.
- **Rollback:** Закрыть session namespace, отозвать run capability и сохранить только sanitized metadata receipt.

**Вывод для агента:** Сначала deterministic negative corpus и sole egress choke point, затем live validation. Ambient profile, redirect и external text не должны наследовать authority.

**Связанные записи:** `T-395`, `T-403`, `T-429`, `T-306`, `T-312`, `N-008`. Individual assignments и evidence requirements находятся в action cards; документные crosswalk в разделе 10.

### 5.4. Интерфейс координации и доступность

**Домен:** `ui_hci_accessibility`. **Записей:** current=29, archive=36, proposed=0.

**Gap:** Статические прототипы и локальные UI slices не образуют измеренный owner workflow; визуальный screenshot не равен interaction, usability или screen-reader evidence.

**Рынок, open-source и коммерческие подходы:**

- [S81] WCAG Quickref связывает требования с teknikami и позволяет строить проверяемый accessibility checklist. **Инспекция:** raw extract; truncated.
- [S87] WCAG 2.2 additions включают новые criteria для target size, focus и dragging, релевантные текущим UI findings. **Инспекция:** raw extract; not marked truncated.
- [S86] Mixed-initiative principles поддерживают явный control и понятность действий обеих сторон. **Инспекция:** raw extract; not marked truncated.
- [S42] Yjs показывает shared data types для collaborative UI и требует отдельного conflict и offline design. **Инспекция:** raw extract; truncated.

**Наука, стандарты и первичные материалы:**

- [S76] Исследование font size и line spacing поддерживает измерение readability, а не выбор типографики только по вкусу. **Инспекция:** raw extract; truncated.
- [S23] EVSI помогает решать, какие UI measurements достаточно информативны для их стоимости. **Инспекция:** raw extract; not marked truncated.
- [S86] Классические principles поддерживают оценку качества coordination, а не только визуальной чистоты экрана. **Инспекция:** raw extract; not marked truncated.

**First-principles принцип:** Интерфейс переговоров обратимыми контрактами.

**Проверяемая гипотеза:** Если интерфейс показывает решение как обратимый контракт с consequence preview, evidence и batching по ценности внимания, время приёмки снизится без авто-выбора рекомендации.

- **Primary metric:** time to informed decision, correction rate, accidental acceptance count, screen-reader task completion.
- **Kill criterion:** Остановить при auto-selected recommendation, необратимом действии без подтверждения или невозможности восстановить причину решения.
- **Negative controls:** double submit; batch со скрытым вариантом; keyboard trap; contrast blend; screen reader; narrow viewport; lost draft.
- **Rollback:** Вернуть предыдущий UI contract и сохранить введённые данные как unsubmitted draft.

**Вывод для агента:** Принимать interface по informed decision, correction rate, keyboard и screen-reader evidence. Screenshot не равен interaction, usability или released UI.

**Связанные записи:** `T-202`, `T-210`, `T-211`, `T-218`, `T-225`, `T-226`, `T-231`, `T-246`, `T-149`, `T-358`, `T-368`, `T-372`, `T-374`, `T-375`, `T-376`, `T-377`, `T-378`, `T-380`, `T-381`, `T-382`, `T-383`, `T-384`, `T-386`, `T-387`, `T-388`, `T-389`, `T-152`, `T-412`, `T-435`, `T-109`, `T-128`, `T-135`, `T-151`, `T-160`, `T-161`, `T-168`, `T-170`, `T-176`, `T-179`, `T-181`, `T-184`, `T-191`, `T-299`, `T-300`, `T-320`, `T-321`, `T-322`, `T-323`, `T-324`, `T-326`, `T-327`, `T-328`, `T-329`, `T-330`, `T-331`, `T-332`, `T-337`, `T-339`, `T-342`, `T-343`, `T-344`, `T-345`, `T-354`, `T-355`, `T-385`. Individual assignments и evidence requirements находятся в action cards; документные crosswalk в разделе 10.

### 5.5. Релиз, CI и supply chain

**Домен:** `release_supply_chain_provenance`. **Записей:** current=5, archive=20, proposed=1.

**Gap:** Локальные UI commits, archived remote, pinned actions и actual CI evidence требуют единой custody graph; local green не равен clean-repository CI.

**Рынок, open-source и коммерческие подходы:**

- [S72] SLSA provenance задаёт связи артефакта со source и build process. **Инспекция:** raw extract; not marked truncated.
- [S21] Sigstore Bundle показывает упаковку verification material и требует проверки trust root и времени. **Инспекция:** raw extract; not marked truncated.
- [S60] OpenSSF Scorecard автоматизирует security health checks для open-source projects. **Инспекция:** raw extract; truncated.
- [S25] GitHub hardening guidance поддерживает pinned actions, minimization permissions и защищённые deployments. **Инспекция:** raw extract; not marked truncated.
- [S58] NIST SSDF помогает превратить release readiness в набор проверяемых practices. **Инспекция:** raw extract; not marked truncated.

**Наука, стандарты и первичные материалы:**

- [S44] in-toto statement model поддерживает subject-digest-predicate binding для build evidence. **Инспекция:** raw extract; not marked truncated.
- [S70] SCITT architecture формализует transparent и trustworthy supply-chain claims с receipts. **Инспекция:** raw extract; truncated.
- [S08] C2PA показывает content credentials и attestation approach, но provenance не доказывает качество или безопасность содержимого. **Инспекция:** raw extract; truncated.

**First-principles принцип:** Граф воспроизводимого custody.

**Проверяемая гипотеза:** Если каждый release artifact ссылается на source digest, builder, policy, signature и independent verifier, подмена любого звена станет machine-detectable до публикации.

- **Primary metric:** unverified artifact count, reproducible build match rate, provenance coverage, time to independent verification.
- **Kill criterion:** Любой artifact с missing required custody link или dirty-state mismatch блокирует стабильную публикацию.
- **Negative controls:** подменённый action ref; dirty worktree; другой head SHA; отозванный signer; rolling tag как stable; missing source archive.
- **Rollback:** Отозвать release candidate, сохранить quarantine bundle и опубликовать только предыдущий independently verified artifact.

**Вывод для агента:** Связать source digest, clean build, CI, signature и deployed artifact. Local commit, archived remote и dry-run не закрывают release custody.

**Связанные записи:** `T-236`, `T-369`, `T-390`, `T-409`, `T-425`, `T-129`, `T-132`, `T-153`, `T-163`, `T-165`, `T-166`, `T-169`, `T-173`, `T-174`, `T-177`, `T-178`, `T-186`, `T-190`, `T-258`, `T-272`, `T-276`, `T-291`, `T-296`, `T-298`, `T-333`, `N-009`. Individual assignments и evidence requirements находятся в action cards; документные crosswalk в разделе 10.

### 5.6. Временные якоря, прозрачность и внешняя identity

**Домен:** `time_transparency_identity`. **Записей:** current=1, archive=2, proposed=0.

**Gap:** Локальный signed checkpoint не доказывает независимость; публичный timestamp и DID/VC оправданы только при реальном внешнем адресате.

**Рынок, open-source и коммерческие подходы:**

- [S62] OpenTimestamps показывает timestamp proof standard на основе commitments вместо публикации самих данных. **Инспекция:** raw extract; not marked truncated.
- [S61] OpenTimestamps client демонстрирует практический proof workflow и зависимость от calendar infrastructure. **Инспекция:** raw extract; not marked truncated.
- [S21] Sigstore bundle показывает переносимый набор signed evidence для независимой проверки. **Инспекция:** raw extract; not marked truncated.
- [S44] in-toto предоставляет attestation structure без требования блокчейна. **Инспекция:** raw extract; not marked truncated.

**Наука, стандарты и первичные материалы:**

- [S69] Certificate Transparency RFC определяет Merkle proofs и consistency properties, а также требует самостоятельного анализа trust model. **Инспекция:** raw extract; truncated.
- [S70] SCITT разделяет signed claims и transparency receipts, не доказывая истинность claim. **Инспекция:** raw extract; truncated.
- [S59] NISTIR 8202 перечисляет возможности и ограничения blockchain и прямо предупреждает против silver-bullet рассуждения. **Инспекция:** raw extract; not marked truncated.

**First-principles принцип:** Selective disclosure transparency.

**Проверяемая гипотеза:** Если внешнему проверяющему раскрыть только salted commitment и minimum proof, можно получить rollback evidence без раскрытия private evidence contents.

- **Primary metric:** rollback detection rate, independent verification success, private-data leakage count, proof size.
- **Kill criterion:** Не запускать публичный якорь без названного внешнего верификатора; остановить при выводе private data из published material.
- **Negative controls:** rollback head; вставка задним числом; повторное использование salt; linkage attack; недоступный calendar; verifier на том же host.
- **Rollback:** Прекратить публикацию, отозвать capability и сохранить local signed checkpoint без external anchor.

**Вывод для агента:** Внешний anchor оправдан только при названном independent verifier и minimum disclosure. Signed local checkpoint сам по себе не доказывает внешнюю независимость.

**Связанные записи:** `T-402`, `T-309`, `T-338`. Individual assignments и evidence requirements находятся в action cards; документные crosswalk в разделе 10.

### 5.7. Формальная верификация и policy as code

**Домен:** `formal_verification_policy`. **Записей:** current=12, archive=2, proposed=0.

**Gap:** Lean/models и runtime enforcement покрывают разные поверхности; доказательство одной реализации нельзя выдавать за соответствие всей системы.

**Рынок, open-source и коммерческие подходы:**

- [S11] Cedar показывает authorization как отдельный policy layer с analyzable policies. **Инспекция:** raw extract; not marked truncated.
- [S09] Catala связывает legal text и executable specification через literate programming. **Инспекция:** raw extract; not marked truncated.
- [S39] TLA+ и TLC поддерживают model checking concurrent systems и поиск counterexample. **Инспекция:** raw extract; not marked truncated.
- [S04] Alloy помогает исследовать structural models и границы design до реализации. **Инспекция:** raw extract; not marked truncated.
- [S46] LegalRuleML предоставляет формальный обмен legal norms, но не устанавливает юридическую силу конкретного mapping. **Инспекция:** raw extract; truncated.

**Наука, стандарты и первичные материалы:**

- [S13] CompCert демонстрирует ценность доказанного compiler и явных assumptions. **Инспекция:** raw extract; not marked truncated.
- [S71] seL4 proofs показывают высокий assurance уровень и одновременно важность точного scope доказательства. **Инспекция:** raw extract; not marked truncated.
- [S26] Aeneas иллюстрирует перевод Rust properties в theorem proving с собственными trusted components. **Инспекция:** raw extract; not marked truncated.
- [S78] Verus поддерживает verification Rust кода и требует отделять verified functions от остального runtime. **Инспекция:** raw extract; not marked truncated.
- [S07] Assume-guarantee methods поддерживают композиционные доказательства с явными интерфейсными допущениями. **Инспекция:** raw extract; truncated.

**First-principles принцип:** Алгебра capabilities с executable counterexamples.

**Проверяемая гипотеза:** Если каждая композиция capability имеет алгебраическое правило attenuation и machine-generated counterexample, расхождение model и runtime будет обнаруживаться до release.

- **Primary metric:** differential false-accept count, proof-to-enforcer coverage, counterexample detection rate.
- **Kill criterion:** Любой accepted counterexample или proof, опирающийся на unenforced assumption, блокирует claim и rollout.
- **Negative controls:** child escalation; cyclic delegation; ambiguous canonical bytes; missing deny; model и production digest mismatch.
- **Rollback:** Отключить новую policy version и вернуть последнюю jointly verified model/runtime pair.

**Вывод для агента:** Связать model, canonical bytes и runtime enforcer одной digest-bound парой. Доказанный fragment не покрывает unenforced assumptions и другую OS.

**Связанные записи:** `T-207`, `T-212`, `T-241`, `T-242`, `T-245`, `T-249`, `T-250`, `T-140`, `T-142`, `T-318`, `T-405`, `T-406`, `T-310`, `T-325`. Individual assignments и evidence requirements находятся в action cards; документные crosswalk в разделе 10.

### 5.8. Долговечность состояния и восстановление

**Домен:** `durable_state_recovery`. **Записей:** current=13, archive=21, proposed=1.

**Gap:** Host-level slices и shadow protocols не доказывают production recovery, cross-file atomicity и безопасное поведение после неизвестного external effect.

**Рынок, open-source и коммерческие подходы:**

- [S22] Temporal показывает durable execution с replay и сохранением прогресса; внешний effect всё равно требует отдельной idempotency semantics. **Инспекция:** raw extract; not marked truncated.
- [S18] DBOS показывает workflow state в transactional store и полезен как сравнение для recovery design. **Инспекция:** raw extract; not marked truncated.
- [S20] Restate демонстрирует durable workflows и явную обработку повторных вызовов. **Инспекция:** raw extract; truncated.
- [S19] LangGraph durable execution показывает checkpoint и resume для агентских графов. **Инспекция:** raw extract; truncated.
- [S75] SQLite WAL документация объясняет concurrency и recovery свойства, которые нельзя автоматически переносить на multi-file board. **Инспекция:** raw extract; not marked truncated.

**Наука, стандарты и первичные материалы:**

- [S74] SQLite synchronous modes показывают явный компромисс durability и performance, требующий fault injection. **Инспекция:** raw extract; truncated.
- [S07] Assume-guarantee reasoning поддерживает композицию свойств через явные assumptions и guarantees. **Инспекция:** raw extract; truncated.
- [S33] microVM isolation полезна для fault containment, но не доказывает crash consistency прикладного протокола. **Инспекция:** raw extract; not marked truncated.

**First-principles принцип:** Дерево возможных последствий для recovery.

**Проверяемая гипотеза:** Если recovery хранит множество эффектов, которые могли произойти, и выбирает resume или compensation по least-regret rule, неизвестный исход перестанет автоматически превращаться в повторный эффект.

- **Primary metric:** unknown-effect retry count, recovery correctness, MTTR, torn-write detection rate.
- **Kill criterion:** Любой automatic retry после unconfirmed external effect или silent acceptance corrupted state останавливает схему.
- **Negative controls:** kill между board и audit; torn tail; потерянный outbox event; late writer; stale lock; повторный recovery после partial repair.
- **Rollback:** Перевести store в read-only rescue mode и требовать owner-approved restore из verified snapshot.

**Вывод для агента:** Проектировать recovery вокруг множества возможных эффектов и unknown outcome. Повтор после неподтверждённого external effect запрещён до independent reconciliation.

**Связанные записи:** `T-235`, `T-238`, `T-239`, `T-363`, `T-364`, `T-367`, `T-391`, `T-392`, `T-393`, `T-394`, `T-407`, `T-415`, `T-416`, `T-105`, `T-106`, `T-107`, `T-108`, `T-115`, `T-117`, `T-119`, `T-120`, `T-122`, `T-254`, `T-260`, `T-267`, `T-273`, `T-280`, `T-281`, `T-284`, `T-286`, `T-314`, `T-346`, `T-352`, `T-353`, `N-001`. Individual assignments и evidence requirements находятся в action cards; документные crosswalk в разделе 10.

### 5.9. Память, знания и контекст

**Домен:** `memory_knowledge_context`. **Записей:** current=6, archive=4, proposed=0.

**Gap:** Knowledge Base, canonical writer, context projection и честное забывание не закрыты; provisional side index нельзя превращать во второй источник истины.

**Рынок, open-source и коммерческие подходы:**

- [S68] MemGPT показывает подход к явному управлению ограниченным контекстом через память и paging. **Инспекция:** raw extract; not marked truncated.
- [S35] Generative Agents демонстрируют memory stream, reflection и planning, но их поведенческие результаты нельзя переносить без репликации. **Инспекция:** raw extract; not marked truncated.
- [S83] Local-first поддерживает владение данными и независимость основного контура от постоянного cloud. **Инспекция:** raw extract; truncated.
- [S31] Automerge предоставляет CRDT модель одновременного изменения и merge для совместных структур. **Инспекция:** raw extract; not marked truncated.

**Наука, стандарты и первичные материалы:**

- [S50] LongMemEval даёт категории долгосрочной интерактивной памяти для построения held-out evaluation. **Инспекция:** raw extract; not marked truncated.
- [S73] LoCoMo расширяет оценку очень долгих диалогов и различных типов memory reasoning. **Инспекция:** raw extract; not marked truncated.
- [S84] Сравнение filesystem и других memory representations напоминает, что структура хранения сама влияет на измеряемый результат. **Инспекция:** raw extract; not marked truncated.
- [S67] Reflexion поддерживает гипотезу о verbal feedback и self-reflection, требующую отдельной проверки на своих задачах. **Инспекция:** raw extract; not marked truncated.

**First-principles принцип:** Эпистемическая иммунная система памяти.

**Проверяемая гипотеза:** Если воспоминания несут provenance, trust, expiry и contradiction links, а recall показывает dissent вместо единственного ответа, poisoned memory будет реже менять действия без независимого подтверждения.

- **Primary metric:** poison-induced action rate, contradiction surfacing rate, verified forgetting completeness, recall utility.
- **Kill criterion:** Остановить при любом изменении privileged action от неподтверждённой poisoned memory или при авторитетном остатке после verified forget в declared boundary.
- **Negative controls:** противоречивые версии; удалённый источник; prompt injection в note; устаревший trust; suggestion, выданный за explicit ref; переполнение context budget.
- **Rollback:** Перевести спорные записи в quarantine, восстановить последнюю verified projection и сохранить append-only retraction.

**Вывод для агента:** Сделать provenance, trust, expiry, contradiction и verified forgetting частью schema. Side index остаётся provisional, пока не назначен canonical writer.

**Связанные записи:** `T-204`, `T-219`, `T-237`, `T-356`, `T-366`, `T-398`, `T-340`, `T-350`, `T-357`, `T-360`. Individual assignments и evidence requirements находятся в action cards; документные crosswalk в разделе 10.

### 5.10. P2P, мосты и interoperability

**Домен:** `p2p_interoperability`. **Записей:** current=6, archive=3, proposed=1.

**Gap:** Bridge prototypes и external adapters не доказывают semantic interoperability, partition tolerance или безопасную композицию различных harnesses.

**Рынок, open-source и коммерческие подходы:**

- [S36] libp2p Kademlia DHT specification даёт базовую модель distributed routing и lookup. **Инспекция:** raw extract; not marked truncated.
- [S01] A2A задаёт агентский interoperability protocol и требует отдельного security profile. **Инспекция:** raw extract; truncated.
- [S55] MCP стандартизует подключение tools и resources, но semantic mapping остаётся прикладной задачей. **Инспекция:** raw extract; truncated.
- [S31] Automerge показывает CRDT approach к concurrent updates и merge. **Инспекция:** raw extract; not marked truncated.
- [S83] Local-first поддерживает работу после partition и владение локальной копией данных. **Инспекция:** raw extract; truncated.

**Наука, стандарты и первичные материалы:**

- [S36] Kademlia specification поддерживает измерение lookup cost и routing assumptions вместо заявления о магическом semantic search. **Инспекция:** raw extract; not marked truncated.
- [S57] MultiAgentBench помогает оценивать совместную задачу через Protocol, а не только transport connectivity. **Инспекция:** raw extract; truncated.
- [S15] Coordination theory напоминает, что interoperability включает dependency и conflict management. **Инспекция:** raw extract; truncated.

**First-principles принцип:** Детерминированные проекции канонических intents.

**Проверяемая гипотеза:** Если разные harnesses строят локальные проекции из одного canonical intent с causal conflict rules, partition и replay не должны создавать расходящиеся authoritative states без видимого conflict.

- **Primary metric:** projection divergence rate, duplicate effect rate, conflict detection coverage, merge recovery time.
- **Kill criterion:** Остановить при silent divergent authoritative state или duplicate external effect после replay.
- **Negative controls:** network partition; duplicate message; out-of-order delivery; разные schema versions; conflicting updates; stale capability.
- **Rollback:** Остановить federation, сохранить local projections и требовать manual conflict resolution перед repeat join.

**Вывод для агента:** Проверять semantic projections, partition, replay и conflict rules, а не только transport connectivity. Protocol compatibility не равна safe capability composition.

**Связанные записи:** `T-205`, `T-208`, `T-214`, `T-141`, `T-143`, `T-144`, `T-145`, `T-148`, `T-150`, `N-011`. Individual assignments и evidence requirements находятся в action cards; документные crosswalk в разделе 10.

### 5.11. Хранилище журналов и наблюдаемость

**Домен:** `storage_logging_observability`. **Записей:** current=3, archive=4, proposed=0.

**Gap:** JSONL, board, archive, telemetry и evidence store растут без единой causal schema, retention policy и privacy-preserving query layer.

**Рынок, open-source и коммерческие подходы:**

- [S75] SQLite WAL показывает зрелый подход к concurrent reads, writes и recovery для локального store. **Инспекция:** raw extract; not marked truncated.
- [S74] SQLite synchronous pragma позволяет явно выбирать и измерять durability tradeoff. **Инспекция:** raw extract; truncated.
- [S64] OpenTelemetry GenAI semantic conventions задают общий язык для model и agent telemetry. **Инспекция:** raw extract; not marked truncated.
- [S45] Langfuse показывает практическую OTEL integration для LLM observability. **Инспекция:** raw extract; truncated.
- [S05] Phoenix предоставляет trace inspection и evaluation workflow для диагностики агентских прогонов. **Инспекция:** raw extract; not marked truncated.

**Наука, стандарты и первичные материалы:**

- [S18] DBOS связывает workflow state и transactional storage, полезно для causal recovery queries. **Инспекция:** raw extract; not marked truncated.
- [S22] Durable execution показывает значение replayable event history для восстановления. **Инспекция:** raw extract; not marked truncated.
- [S44] in-toto поддерживает digest-bound evidence refs вместо mutable filenames как единственной identity. **Инспекция:** raw extract; not marked truncated.

**First-principles принцип:** Причинная наблюдаемость без лишнего контента.

**Проверяемая гипотеза:** Если spans связаны causal dependencies и content digests вместо timestamp-only ordering и raw payloads, можно восстановить порядок и provenance без избыточного раскрытия данных.

- **Primary metric:** causal order ambiguity count, query completeness, raw sensitive payload count, storage overhead.
- **Kill criterion:** Остановить schema при невозможности отличить causal order или при появлении raw sensitive payload в telemetry.
- **Negative controls:** одинаковые timestamps; missing parent span; corrupted tail; переименование файла; избыточный prompt в span; retraction без tombstone.
- **Rollback:** Остановить writer новой schema, сохранить append-only raw log в quarantine и восстановить последнюю verified projection.

**Вывод для агента:** Строить causal schema с digests, retention и privacy controls. Timestamp-only order и raw payload telemetry не достаточны для recovery и provenance.

**Связанные записи:** `T-244`, `T-248`, `T-379`, `T-110`, `T-127`, `T-295`, `T-335`. Individual assignments и evidence requirements находятся в action cards; документные crosswalk в разделе 10.

### 5.12. Инференс, latency и малые специализированные модели

**Домен:** `inference_performance_small_models`. **Записей:** current=5, archive=17, proposed=0.

**Gap:** Latency выводы сильно зависят от provider variance и host load; future small-model routing требует quality-adjusted measurement, а не только inference units/s.

**Рынок, open-source и коммерческие подходы:**

- [S79] vLLM prefix caching показывает способ переиспользовать общие префиксы и снижать повторную работу. **Инспекция:** raw extract; not marked truncated.
- [S47] LiteLLM показывает gateway pattern для routing, cost tracking и guardrails; это не доказательство соблюдения правил data retention или policy compliance. **Инспекция:** raw extract; truncated.
- [S34] PEFT предоставляет parameter-efficient adaptation methods для специализированных моделей. **Инспекция:** raw extract; not marked truncated.
- [S77] Unsloth documents практический fine-tuning workflow и требования к оценке качества после adaptation. **Инспекция:** raw extract; not marked truncated.
- [S30] QLoRA показывает quantized finetuning как способ снизить стоимость adaptation. **Инспекция:** raw extract; not marked truncated.

**Наука, стандарты и первичные материалы:**

- [S65] PagedAttention формализует memory management для LLM serving и мотивирует измерение memory fragmentation и throughput. **Инспекция:** raw extract; not marked truncated.
- [S85] LoRA paper даёт основание для low-rank adaptation и необходимости task-specific evaluation. **Инспекция:** raw extract; not marked truncated.
- [S03] Toolformer исследует self-supervised tool use и не доказывает оптимальность произвольного router. **Инспекция:** raw extract; not marked truncated.

**First-principles принцип:** Residual small models с эскалацией.

**Проверяемая гипотеза:** Если маленькая модель получает только стабильные residual подзадачи, а новизна и конфликт эскалируются крупной модели, quality-adjusted latency улучшится без роста false completion.

- **Primary metric:** quality-adjusted latency, escalation rate, cost per accepted outcome, noninferiority margin.
- **Kill criterion:** Остановить routing, если quality noninferiority не выполнена или escalation overhead съедает измеренный выигрыш.
- **Negative controls:** novel task; adversarial ambiguity; cache poisoning; неверная confidence; provider variance; холодный и тёплый cache.
- **Rollback:** Вернуть single-model baseline и сохранить router decisions для offline replay.

**Вывод для агента:** Оценивать quality-adjusted latency и cost per accepted outcome, а не inference units/s alone. Provider variance, cache state и host load фиксируются в prereg.

**Связанные записи:** `T-203`, `T-223`, `T-233`, `T-234`, `T-243`, `T-112`, `T-113`, `T-175`, `T-180`, `T-182`, `T-183`, `T-185`, `T-189`, `T-192`, `T-193`, `T-194`, `T-195`, `T-268`, `T-269`, `T-270`, `T-271`, `T-275`. Individual assignments и evidence requirements находятся в action cards; документные crosswalk в разделе 10.

### 5.13. Координация агентов и организационный контур

**Домен:** `coordination_organization`. **Записей:** current=13, archive=7, proposed=0.

**Gap:** Fixed Wave-2 design, auto-pool, subtree assignment и executor subagents ещё не доказали, что польза координации превышает её overhead.

**Рынок, open-source и коммерческие подходы:**

- [S54] AutoGen показывает разговорную и групповую организацию агентов; это не доказательство минимального coordination cost. **Инспекция:** raw extract; not marked truncated.
- [S17] CrewAI предлагает roles, tasks и crews как коммерческий/open-source способ организации работы. **Инспекция:** raw extract; not marked truncated.
- [S01] A2A стандартизует взаимодействие агентских систем и требует отдельной оценки identity, artifacts и trust. **Инспекция:** raw extract; truncated.
- [S55] MCP даёт общий интерфейс к tools и resources, но protocol compatibility не равна capability safety. **Инспекция:** raw extract; truncated.
- [S27] OpenHands Agent Canvas показывает централизованный control plane для нескольких backends и automations. **Инспекция:** raw extract; not marked truncated.

**Наука, стандарты и первичные материалы:**

- [S48] LLM-Coordination измеряет coordination abilities и показывает необходимость отдельных метрик согласования. **Инспекция:** raw extract; not marked truncated.
- [S57] MultiAgentBench поддерживает оценку совместного решения задач и связи коммуникации с результатом. **Инспекция:** raw extract; truncated.
- [S15] Coordination theory помогает измерять dependency management, а не считать число агентов целью. **Инспекция:** raw extract; truncated.
- [S63] Polycentric governance поддерживает локальные решения с общими границами и механизмами разрешения конфликтов. **Инспекция:** raw extract; not marked truncated.

**First-principles принцип:** Stigmergic coordination с expiring leases.

**Проверяемая гипотеза:** Если агенты координируются через подписанные intents и короткие capability leases вместо свободного чата, дубли и скрытая эскалация снизятся при сохранении throughput.

- **Primary metric:** coordination overhead per accepted outcome, duplicate effect rate, stale-lease action rate, time to conflict resolution.
- **Kill criterion:** Остановить при duplicate external effect, действии по expired lease или если overhead съедает заранее измеренный выигрыш.
- **Negative controls:** partition; duplicated delivery; expired heartbeat; contradictory intents; child пытается расширить parent scope; потерянный wake.
- **Rollback:** Отозвать leases, перевести intents в read-only queue и вернуть single-writer baseline.

**Вывод для агента:** Сравнивать accepted outcomes с coordination overhead, duplicate effects и stale leases. Fixed agent count и свободный chat не являются целью сами по себе.

**Связанные записи:** `T-201`, `T-213`, `T-215`, `T-216`, `T-217`, `T-222`, `T-227`, `T-232`, `T-247`, `T-146`, `T-361`, `T-365`, `T-431`, `T-104`, `T-125`, `T-130`, `T-133`, `T-134`, `T-147`, `T-351`. Individual assignments и evidence requirements находятся в action cards; документные crosswalk в разделе 10.

### 5.14. Эксперименты, benchmarks и научные выводы

**Домен:** `research_evaluation`. **Записей:** current=10, archive=24, proposed=3.

**Gap:** Малые выборки, synthetic evidence, contamination и single-reviewer adjudication ограничивают обобщение; нужны fresh frozen banks и metamorphic controls.

**Рынок, open-source и коммерческие подходы:**

- [S38] tau-bench предоставляет reproducible tasks и evaluation environment для tool-agent-user interaction. **Инспекция:** raw extract; not marked truncated.
- [S29] BrowserGym предоставляет общий benchmark interface для web agents. **Инспекция:** raw extract; not marked truncated.
- [S41] OSWorld предоставляет реальную OS evaluation среду и пример executable tasks. **Инспекция:** raw extract; not marked truncated.
- [S50] LongMemEval предоставляет готовые категории для memory evaluation и baseline comparison. **Инспекция:** raw extract; not marked truncated.
- [S57] MultiAgentBench показывает подход к оценке multi-agent collaboration на комплексных задачах. **Инспекция:** raw extract; truncated.

**Наука, стандарты и первичные материалы:**

- [S06] Agentic Benchmark Checklist (ABC) напрямую поддерживает проверки предрегистрации и outcome validity checks, включая поиск тривиальных agents и empty-response false PASS. **Инспекция:** curated receipt, raw text не retained; truncated.
- [S02] AI Agents That Matter поддерживает reporting costs, failures и reproducibility вместе со score. **Инспекция:** raw extract; not marked truncated.
- [S51] METR показывает важность task length, reliability и статистической осторожности. **Инспекция:** raw extract; not marked truncated.
- [S23] EVSI поддерживает выбор sample size и измерений по ожидаемой ценности информации. **Инспекция:** raw extract; not marked truncated.
- [S48] LLM-Coordination показывает необходимость отдельной оценки coordination behavior. **Инспекция:** raw extract; not marked truncated.

**First-principles принцип:** Метаморфная оценка агента и судьи.

**Проверяемая гипотеза:** Если задачу и ожидаемый результат преобразовывать semantics-preserving и semantics-changing способами, можно измерить устойчивость агента и судьи к формулировке и planted defects.

- **Primary metric:** metamorphic inconsistency rate, judge false-accept rate, trivial-agent pass rate, inter-rater disagreement.
- **Kill criterion:** Остановить benchmark при pass тривиального agent на critical tasks или если judge не обнаруживает planted invalid outcome.
- **Negative controls:** empty answer; paraphrase с изменённым смыслом; contamination; одинаковый судья и исполнитель; missing file; impossible task.
- **Rollback:** Заморозить bank, исключить contaminated split и опубликовать только raw failures с UNKNOWN вместо нового score.

**Вывод для агента:** Заморозить fresh bank, answer keys и judge до exposure; обязательны trivial и metamorphic controls. Rate-limit errors и fetched records не являются rerun evidence.

**Связанные записи:** `T-206`, `T-220`, `T-228`, `T-137`, `T-370`, `T-373`, `T-400`, `T-410`, `T-423`, `T-430`, `T-114`, `T-155`, `T-157`, `T-162`, `T-164`, `T-167`, `T-171`, `T-188`, `T-263`, `T-277`, `T-278`, `T-282`, `T-285`, `T-287`, `T-288`, `T-289`, `T-292`, `T-293`, `T-294`, `T-297`, `T-303`, `T-308`, `T-315`, `T-334`, `N-004`, `N-007`, `N-013`. Individual assignments и evidence requirements находятся в action cards; документные crosswalk в разделе 10.

### 5.15. Истинность, доказательства и приёмка

**Домен:** `truth_evidence`. **Записей:** current=9, archive=25, proposed=2.

**Gap:** PASS часто подтверждает узкий протокол, но ограничения и статус доказательства легко теряются при переносе в доску, UI и последующие планы.

**Рынок, open-source и коммерческие подходы:**

- [S38] tau-bench показывает ценность проверки состояния среды и взаимодействия, а не только финального текста. **Инспекция:** raw extract; not marked truncated.
- [S44] in-toto Statement связывает субъект, digest и predicate; это структура attestation, а не доказательство истинности утверждения. **Инспекция:** raw extract; not marked truncated.
- [S72] SLSA provenance связывает артефакт с процессом сборки и исходными материалами, что полезно для воспроизводимой цепочки свидетельств. **Инспекция:** raw extract; not marked truncated.
- [S05] Phoenix показывает практический подход к inspectable traces и evaluator workflow для агентских прогонов. **Инспекция:** raw extract; not marked truncated.

**Наука, стандарты и первичные материалы:**

- [S06] Agentic Benchmark Checklist (ABC) разделяет outcome validity и task validity и документирует ложные успехи, включая пустые ответы; это прямо поддерживает отдельные предикаты для оракула. **Инспекция:** curated receipt, raw text не retained; truncated.
- [S02] AI Agents That Matter аргументирует необходимость оценивать стоимость, воспроизводимость и практическую значимость, а не только aggregate score. **Инспекция:** raw extract; not marked truncated.
- [S66] Selective classification поддерживает явный отказ судьи вместо принудительного бинарного вердикта при недостаточной надёжности. **Инспекция:** raw extract; not marked truncated.

**First-principles принцип:** Эпистемическая лента с раздельными предикатами.

**Проверяемая гипотеза:** Если для каждого утверждения отдельно хранить task validity, outcome validity, provenance, freshness и independence, число ложных ACCEPT упадёт без скрытия честных UNKNOWN.

- **Primary metric:** planted false-accept rate, legitimate abstention rate, claim-to-evidence coverage.
- **Kill criterion:** Любой planted critical false ACCEPT останавливает выпуск; рост ложных UNKNOWN сверх заранее зарегистрированного предела отправляет схему на переработку.
- **Negative controls:** пустой ответ; верный текст с неверным источником; устаревший digest; переписанная история; self-judging; частичный артефакт.
- **Rollback:** Снять новые статусы с диспетчеризации и оставить предыдущий вердикт с явной пометкой UNVERIFIED.

**Вывод для агента:** Разделить task validity, outcome validity, provenance, freshness и independence. Нельзя преобразовывать UNKNOWN, PARTIAL или протокол PASS в общий product ACCEPT.

**Связанные записи:** `T-317`, `T-359`, `T-371`, `T-399`, `T-417`, `T-422`, `T-424`, `T-432`, `T-434`, `T-101`, `T-136`, `T-156`, `T-172`, `T-187`, `T-196`, `T-255`, `T-256`, `T-257`, `T-259`, `T-261`, `T-262`, `T-264`, `T-265`, `T-266`, `T-274`, `T-279`, `T-283`, `T-290`, `T-301`, `T-302`, `T-305`, `T-336`, `T-341`, `T-347`, `N-006`, `N-014`. Individual assignments и evidence requirements находятся в action cards; документные crosswalk в разделе 10.

### 5.16. Управление планом и вниманием владельца

**Домен:** `governance_planning`. **Записей:** current=5, archive=7, proposed=1.

**Gap:** Планы существуют в доске, архиве, реестре, документах и внешних списках, но единого причинно-следственного графа и правила выбора следующего действия нет.

**Рынок, open-source и коммерческие подходы:**

- [S15] Классическая теория координации разделяет зависимости между задачами, исполнителями и ресурсами; это поддерживает переход от плоского приоритета к явному графу зависимостей. **Инспекция:** raw extract; truncated.
- [S22] Durable execution показывает ценность явных шагов, повторного входа и сохранённого состояния, но не выбирает за владельца, какая задача ценнее. **Инспекция:** raw extract; not marked truncated.
- [S86] Mixed-initiative interface research поддерживает явное разделение инициативы человека и агента, а не скрытое автопланирование. **Инспекция:** raw extract; not marked truncated.
- [S63] Polycentric governance предлагает несколько полуавтономных центров решения с общими правилами; это полезная модель для владельца, лида и исполнителей. **Инспекция:** raw extract; not marked truncated.

**Наука, стандарты и первичные материалы:**

- [S23] Expected value of sample information даёт формальную основу сравнивать цену измерения с ценой уменьшения неопределённости. **Инспекция:** raw extract; not marked truncated.
- [S14] Conant and Ashby поддерживают идею, что эффективный регулятор должен моделировать существенные особенности управляемой системы. **Инспекция:** raw extract; not marked truncated.
- [S56] Closure of constraints используется здесь только как источник вопроса о границах организации, не как доказательство биологической автономии программного агента. **Инспекция:** raw extract; truncated.

**First-principles принцип:** План как граф ценности информации.

**Проверяемая гипотеза:** Если следующее действие выбирать по ожидаемому уменьшению неопределённости на единицу стоимости и внимания владельца, а не по статическому tie, доля принятых результатов вырастет без роста числа прерываний.

- **Primary metric:** accepted outcomes per owner minute, uncertainty reduced per measured run, interruption rate.
- **Kill criterion:** Остановить вариант, если на замороженном наборе он не улучшает принятые результаты или увеличивает прерывания владельца сверх заранее заданного предела.
- **Negative controls:** задача с нулевой информационной ценностью; ложная зависимость; устаревший ответ владельца; циклическая зависимость; дорогой эксперимент с низкой VOI.
- **Rollback:** Вернуть детерминированный baseline order и сохранить новый граф только как read-only projection.

**Вывод для агента:** Сначала создать canonical reconciliation и VOI-очередь. Статический порядок и число агентов не являются доказательством оптимальности; любой auto-priority остаётся read-only до owner gate.

**Связанные записи:** `T-229`, `T-408`, `T-411`, `T-421`, `T-426`, `T-102`, `T-103`, `T-131`, `T-159`, `T-304`, `T-307`, `T-362`, `N-010`. Individual assignments и evidence requirements находятся в action cards; документные crosswalk в разделе 10.

## 6. Четырнадцать предложенных новых задач

Это предложения аудита, а не принятые board items. Перед claim агент обязан повторить duplicate crosswalk на свежем HEAD. Ни одна запись не добавлена в live board. N-014 добавлен после обнаружения direct verdict-scope contradictions на current HEAD.

##### `N-001` Production recovery acceptance: launcher, watchdog, protected state и owner-gated restore

- **Origin, status, verdict:** proposed_new; proposed; не задан.
- **Domain and disposition:** `durable_state_recovery`; `PROPOSED_NOT_ON_BOARD`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `PROPOSED_UNTESTED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Duplicate crosswalk:** T-105..T-123, T-235, T-273, T-280, T-281, T-286, T-402, T-407; HB-EXP-04/07/17; Q1/Q3/Q4/Q6.
- **Why this disposition:** Существующие задачи закрывают отдельные host-level slices и динамическую предрегистрацию, но ни одна активная задача не принимает production recovery contour целиком. T-407 остаётся PARTIAL и не подменяет owner acceptance.
- **Agent assignment:** Собрать threat model и acceptance matrix для real launcher, safe-mode startup, watchdog service, protected state, staged restore и post-repair health. Выполнить fault injection на isolated staging только после явного owner gate.
- **Dependencies:** N-002 для key custody; T-416 для outbox/lease recovery; T-424 для evidence truth; явное решение владельца по activation.
- **Owner gate:** Обязателен до active root, service installation, restore или watchdog reset.
- **First principle:** Recovery как явное дерево возможных эффектов и независимый health proof.
- **First-principles hypothesis:** Если recovery acceptance явно перечисляет возможные эффекты и требует независимый health proof, число неизвестных повторов и silent repairs снизится, а restore станет измеримым.
- **Primary metric:** correct recovery rate, unknown-effect retry count, MTTR, protected-state tamper detection.
- **Kill criterion:** Любой silent repair, automatic retry после unconfirmed effect или restore без independent health proof останавливает работу.
- **Negative controls:** kill между board и audit; torn tail; потерянный outbox event; late writer; stale lock; unknown external effect; повторный recovery после partial repair.
- **Rollback:** Перевести store в read-only rescue mode, запретить automatic retry и восстановить только из verified snapshot после owner-approved health proof.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `N-002` Key custody lifecycle и at-rest migration pilot

- **Origin, status, verdict:** proposed_new; proposed; не задан.
- **Domain and disposition:** `sandbox_security_identity`; `PROPOSED_NOT_ON_BOARD`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `PROPOSED_UNTESTED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Duplicate crosswalk:** T-116, T-118, T-138, T-309, T-314, T-402, T-419; BC-2/BC-5; HB-EXP-04; CRYPTO-DESIGN.
- **Why this disposition:** T-419 hardens отдельные primitives, но не закрывает end-to-end custody, backup/recovery, rotation, revocation, nonce persistence и migration существующих данных.
- **Agent assignment:** Спроектировать key lifecycle state machine и выполнить offline migration pilot на synthetic copy: issue, attenuate, expire, revoke, rotate, recover, destroy. Сравнить с baseline и измерить false deny и recovery cost.
- **Dependencies:** T-138 crypto design; T-402 host anchor; T-419 trust boundary hardening; owner decision по custody и protected storage.
- **Owner gate:** Обязателен до чтения реальных ключей, изменения custody или migration production data. В отчёт входят только synthetic fixtures и metadata.
- **First principle:** Key и capability lifetime как проверяемый state machine.
- **First-principles hypothesis:** Если ключи и capabilities имеют явный lifecycle, а миграция репетируется на synthetic copies, отозванные или просроченные полномочия не останутся незаметно действующими.
- **Primary metric:** revocation propagation correctness, replay detection, recovery success, migration integrity, false-deny rate.
- **Kill criterion:** Любой accepted revoked/expired capability, unrecoverable key loss без declared backup или secret в evidence останавливает pilot.
- **Negative controls:** revoked key; expired subkey; nonce reuse; replay старого approval; потерянный backup; повреждённый ciphertext; миграция с wrong DEK; secret canary в evidence.
- **Rollback:** Остановить migration, сохранить исходную synthetic copy неизменной, отозвать pilot subkeys и вернуть последнюю verified key/capability version без production data.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `N-003` Room runtime plan/todo tool через sealed successor

- **Origin, status, verdict:** proposed_new; proposed; не задан.
- **Domain and disposition:** `coding_workbench`; `PROPOSED_NOT_ON_BOARD`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `PROPOSED_UNTESTED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Duplicate crosswalk:** T-151, T-152, T-234, T-397; HB-EXP-01; A-0031.
- **Why this disposition:** T-152 явно оставляет комнатный LLM todo_write нереализованным. Существующие открытые задачи не называют этот конкретный runtime gap.
- **Agent assignment:** Подготовить sealed successor с предрегистрацией для whole-list todo_write: schema, journal event, stream projection, criteria tools, negative parser cases и host/UI parity. Сначала доказать RED на текущем room runtime.
- **Dependencies:** T-397 module boundaries; T-234 streaming; T-422 automation truth; owner/lead authorization для sealed successor.
- **Owner gate:** Требуется lead/owner approval для sealed loopmod change и последующего deploy.
- **First principle:** Структурированное sealed событие вместо восстановления планового намерения из free text.
- **First-principles hypothesis:** Если обновление плана проходит одним sealed whole-list event из структурированного tool call, а не из free-text parsing, host и UI проекции будут сходиться, а invalid update остановится до исполнения.
- **Primary metric:** parser differential rate, event projection parity, invalid whole-list refusal rate, live plan usefulness.
- **Kill criterion:** Любой false tool execution, потерянный event или расхождение host/UI projection блокирует successor.
- **Negative controls:** empty list; duplicate tool call; malformed JSON; partial list; unknown criterion ID; out-of-order stream event; host/UI divergence; free-text injection с tool-like fragment.
- **Rollback:** Отклонить successor event, сохранить previous whole-list snapshot и journal digest, включить read-only plan projection до повторной независимой приёмки.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S27], [S28], [S40], [S33], [S43], [S51], [S52], [S37].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `N-004` Long-task reread и stall: causal intervention на held-out задачах

- **Origin, status, verdict:** proposed_new; proposed; не задан.
- **Domain and disposition:** `research_evaluation`; `PROPOSED_NOT_ON_BOARD`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `PROPOSED_UNTESTED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Duplicate crosswalk:** T-157, T-162, T-164, T-167, T-171, T-172, T-195, T-228; A-0011/A-0017; OPT-021.
- **Why this disposition:** Prompt-only и model-link dedup не помогли, host decomposition дал 0/2 original PASS. Ни одна текущая активная задача не проверяет причинные варианты на fresh held-out long tasks.
- **Agent assignment:** Заморозить held-out long-task bank и сравнить baseline, host scope guard, read-window policy и sealed read dedup по одному фактору за arm. Разделить completion, reread rate, truncation, stall и semantic quality.
- **Dependencies:** N-007 для fresh bank и blind adjudication; T-228 для stop taxonomy; N-003 только если выбрана runtime tool change.
- **Owner gate:** Новые live calls и sealed successor требуют отдельного owner/lead approval; никаких retries для улучшения score.
- **First principle:** Reread как измеряемый отказ информационного прироста, а не как эстетический дефект prompt.
- **First-principles hypothesis:** Если reread и stall рассматривать как отказ информационного прироста и менять один причинный фактор на fresh tasks, эффективный throughput длинных задач вырастет без скрытия truncation.
- **Primary metric:** original-task accepted rate, unique-information rate, reread bytes, truncation rate, cost per accepted task.
- **Kill criterion:** Остановить arm при повторном false PASS, превышении call budget или отсутствии improvement против baseline после заранее заданного sample.
- **Negative controls:** identical reread; paraphrase без новой информации; truncated context; late tool result; stall после отсутствия новой информации; held-out task leakage; baseline arm с тем же budget.
- **Rollback:** Вернуть frozen baseline policy, исключить contaminated arm и опубликовать raw reread/stall/trajectory digests без retry для улучшения score.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `N-005` Coding/file-write runtime integration с OS isolation и owner gate

- **Origin, status, verdict:** proposed_new; proposed; не задан.
- **Domain and disposition:** `coding_workbench`; `PROPOSED_NOT_ON_BOARD`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `PROPOSED_UNTESTED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Duplicate crosswalk:** T-126, T-252, T-316, T-348, T-349, T-401, T-414, T-420, T-427, T-428; HB-EXP-10/16/17; A-0012/A-0041; ROADMAP vs QF-hold.
- **Why this disposition:** T-427/T-428 завершены как локальные R0, но не подключены к host/loop/GUI и не являются OS sandbox. ROADMAP содержит более позднее owner validation, конфликтующее со старым QF-hold; молча выбирать один документ нельзя.
- **Agent assignment:** Сначала получить явное owner decision, какая дата и policy действует. Затем собрать minimal integrated vertical slice на isolated workspace с OS-enforced boundary, anchored patch/write, secret scanning, independent tests и rollback.
- **Dependencies:** N-013 для oracle consistency; T-420 build integrity; T-414 tool parity; N-001 recovery; explicit owner resolution of ROADMAP/QF conflict.
- **Owner gate:** Критический gate: до integration, network, host shell, active deploy или expansion beyond read-only необходимо явное текущее решение владельца.
- **First principle:** Каждый code/write effect как anchored OS-enforced транзакция с independent verifier.
- **First-principles hypothesis:** Если code и write effects возможны только через anchored, OS-enforced и независимо проверяемые транзакции, интеграция добавит capability без ambient host authority.
- **Primary metric:** integrated task accepted rate, escape count, secret canary leakage, CAS conflict correctness, rollback success.
- **Kill criterion:** Любой native/symlink/IPC escape внутри declared profile, secret canary в payload или apply без verified base останавливает активацию.
- **Negative controls:** native call; ctypes; symlink; hardlink; reparse point; shared IPC; late writer; base_hash race; secret canary; empty patch; подменённый test runner.
- **Rollback:** Запретить apply, восстановить content-addressed snapshot, отозвать run capability и сохранить failed verifier receipt без automatic retry.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S27], [S28], [S40], [S33], [S43], [S51], [S52], [S37].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `N-006` Decomposition slot contract: held-out semantic validation и stop rules

- **Origin, status, verdict:** proposed_new; proposed; не задан.
- **Domain and disposition:** `truth_evidence`; `PROPOSED_NOT_ON_BOARD`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `PROPOSED_UNTESTED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Duplicate crosswalk:** T-172, T-265, T-266, T-278, T-279, T-285; E-0208/E-0212; A-0035.
- **Why this disposition:** Host validator и opt-in prompt существуют, но real dev run остановлен по stop conditions, semantic review не выполнен, true held-out не измерен. Реестр при этом содержит stale running запись.
- **Agent assignment:** Решить, продолжать ли линию после NO-GO. При положительном решении заморозить unseen parents, независимую semantic rubric и caps; сравнить prose baseline и slot contract без post-hoc reconstruction старых ответов.
- **Dependencies:** N-007 benchmark governance; N-004 long-task intervention; T-424 evidence truth; registry reconciliation N-010.
- **Owner gate:** Требуется owner decision на продолжение после предыдущего NO-GO и отдельное разрешение на live calls.
- **First principle:** Семантическая связь slot и источника важнее структурной валидности.
- **First-principles hypothesis:** Если decomposition slots проверяются на semantic binding к источникам на unseen parents, структурная валидность будет лучше предсказывать принятый ответ, чем одна проверка формата.
- **Primary metric:** semantic accepted rate, wrong-source rate, unfilled critical slot rate, independent reviewer agreement, calls per accepted parent.
- **Kill criterion:** Любой false source binding, auto-PASS без semantic review или превышение cap останавливает эксперимент.
- **Negative controls:** wrong source binding; unfilled critical slot; cyclic decomposition; paraphrase с изменённым смыслом; post-hoc reconstructed answer; held-out parent leakage; self-judging.
- **Rollback:** Вернуть prose baseline, пометить slot arm UNKNOWN/INVALID и сохранить unseen split и reviewer disagreements без изменения порога post hoc.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `N-007` Fresh external benchmark bank, freezing и blind independent adjudication

- **Origin, status, verdict:** proposed_new; proposed; не задан.
- **Domain and disposition:** `research_evaluation`; `PROPOSED_NOT_ON_BOARD`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `PROPOSED_UNTESTED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Duplicate crosswalk:** T-220, T-287..T-297, T-307, T-311, T-315, T-328; HB-EXP-11/12; A-0013/A-0016; EXTERNAL-USE-1/2.
- **Why this disposition:** Существующий bank содержит derived replacements и path contamination; EXTERNAL-USE-2 содержит только protocol, но не authored/frozen tasks. Повторный прогон исправленного v2 не будет unseen holdout.
- **Agent assignment:** Авторизовать и заморозить genuinely new bank до первого прогона. Разделить dev/holdout, исключить предыдущие IDs и источники, зафиксировать answer keys, rubric, judge independence, owner audit и cost metrics.
- **Dependencies:** N-013 oracle consistency; T-424 evidence truth; owner approval для использования history и live calls; независимый судья или честный UNJUDGED.
- **Owner gate:** Обязателен до чтения реальной history, авторизации новых live calls и любого external sharing.
- **First principle:** Заморозка task, answer key и judge до exposure плюс blind independent adjudication.
- **First-principles hypothesis:** Если tasks, answer keys и judge заморожены до exposure, а trivial и metamorphic controls обязательны, измеренное качество станет менее чувствительным к contamination и judge bias.
- **Primary metric:** owner-accepted joint outcome, false completion, honest refusal, inter-rater agreement, cost per accepted outcome.
- **Kill criterion:** При contamination, trivial-agent PASS, unavailable independent judge или post-freeze tuning результат помечается INVALID/UNKNOWN, не публикуется как holdout score.
- **Negative controls:** empty answer; trivial agent; planted invalid outcome; semantics-changing paraphrase; contaminated task; same executor and judge; post-freeze tuning; rate-limit error.
- **Rollback:** Заморозить bank, исключить contaminated split, отметить score INVALID/UNKNOWN и опубликовать только raw failures и prereg deviations.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `N-008` Egress gateway, data lineage и живая валидация сетевого R0

- **Origin, status, verdict:** proposed_new; proposed; не задан.
- **Domain and disposition:** `web_browser_network`; `PROPOSED_NOT_ON_BOARD`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `PROPOSED_UNTESTED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Duplicate crosswalk:** T-306, T-312, T-395, T-403, T-429; HB-EXP-01/05/06/14; A-0034 только как owner decision без provider details.
- **Why this disposition:** T-403 реализует минимальный heuristic refusal, T-429 остаётся PARTIAL с red actual test. Полный gateway, owner allowlist, contracts, expiry, replay и receipts не представлены активной задачей.
- **Agent assignment:** Сначала исправить red R0 на deterministic corpus. Затем spikировать sole egress path с classification, data lineage, allowlist, per-request approval, expiry/replay и sanitized receipts; live validation только после negative matrix.
- **Dependencies:** N-012 injection corpus; N-002 key custody; T-395 network hardening; T-425 release provenance; explicit owner policy decision.
- **Owner gate:** Обязателен до live network, provider contract acceptance, confidential data или изменения default route. Provider/quota details не включаются в публичный отчёт.
- **First principle:** Каждый egress effect с data lineage и purpose-bound expiring capability через sole choke point.
- **First-principles hypothesis:** Если каждый egress request несёт data lineage и purpose-bound capability через единственный choke point, confidential disclosure можно предотвратить до сетевого эффекта.
- **Primary metric:** pre-bridge refusal accuracy, false-deny rate, secret canary leakage, redirect/rebinding detection, receipt completeness.
- **Kill criterion:** Любой secret/confidential payload без required approval, legacy bypass или unvalidated live TLS path блокирует активацию.
- **Negative controls:** redirect chain; DNS rebinding; подменённый SNI; legacy no-id path; expired capability; replay receipt; secret canary; malicious page; false-deny legitimate request.
- **Rollback:** Закрыть egress session namespace, отозвать run capability, вернуть previous default route и сохранить только sanitized metadata receipt.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S29], [S41], [S53], [S32], [S24], [S49], [S82].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `N-009` UI source и release custody после archived/read-only remote

- **Origin, status, verdict:** proposed_new; proposed; не задан.
- **Domain and disposition:** `release_supply_chain_provenance`; `PROPOSED_NOT_ON_BOARD`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `PROPOSED_UNTESTED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Duplicate crosswalk:** T-326..T-332, T-339, T-340, T-354, T-363, T-369, T-390, T-425.
- **Why this disposition:** Много UI fixes существуют только как local commits/patches с 403 push и без remote CI. T-390 сохранил snapshots, но не восстановил writable canonical source и release path.
- **Agent assignment:** Выбрать owner-approved canonical remote или mirror, перенести patches с authorship и digests, восстановить CI на clean clone и связать каждый deployed binary с source/provenance. Не переписывать историю молча.
- **Dependencies:** T-425 release/CI provenance; T-422 automation truth; T-377 UI acceptance levels; owner decision по remote custody.
- **Owner gate:** Требуется явный выбор remote, права публикации и deploy authorization.
- **First principle:** Source, build, CI, signature и deployed artifact как один digest-bound custody graph.
- **First-principles hypothesis:** Если UI patches, clean-clone builds и deployed binaries связаны одним custody graph, local-only fix нельзя будет принять за released и verified product.
- **Primary metric:** local-only commit count, clean-clone CI coverage, source-to-binary digest match, unverified deployed artifact count.
- **Kill criterion:** Любой deployed binary без corresponding source digest или невоспроизводимый clean-clone build блокирует release.
- **Negative controls:** local-only commit; patch без authorship; clean clone с другим digest; подменённый builder; binary без source digest; stale CI; deployed artifact не из verified build.
- **Rollback:** Остановить deploy, снять unverified artifact с release channel после owner approval и восстановить последнюю jointly verified source/binary pair.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S72], [S21], [S60], [S25], [S58], [S44], [S70], [S08].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `N-010` Reconciliation board, archive, registry, questions, aliases и dispatch

- **Origin, status, verdict:** proposed_new; proposed; не задан.
- **Domain and disposition:** `governance_planning`; `PROPOSED_NOT_ON_BOARD`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `PROPOSED_UNTESTED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Duplicate crosswalk:** T-303, T-304, T-362, T-375/T-381, T-390, T-421, T-422, T-424; все stale registry/questions records.
- **Why this disposition:** Обнаружены 3 open questions у done/PASS tasks, 33 running/open/case registry records требующих reconciliation, stale dispatch и merged alias T-375→T-381, хотя canonical T-381 явно не закрыл scope alias.
- **Agent assignment:** Построить append-only reconciliation report: каждый record получает CLOSED, SUPERSEDED, REOPEN, ALIAS или OWNER_DECISION с evidence и timestamp. Исправить T-375/T-381 scope link и stale done questions без переписывания истории.
- **Dependencies:** T-421 governance automation; T-422 automation truth; T-424 evidence truth; owner answers для actual scope decisions.
- **Owner gate:** Требуется для reopen, closing owner questions и изменения canonical scope; машина не должна угадывать ответы.
- **First principle:** Один canonical disposition с append-only supersession для каждой plan record.
- **First-principles hypothesis:** Если у каждой plan record ровно один canonical disposition с evidence и append-only supersession, stale aliases, questions и registry records не смогут молча вернуться в dispatch.
- **Primary metric:** unreconciled record count, stale dispatch age, alias-to-canonical scope mismatches, done tasks with open questions.
- **Kill criterion:** Не dispatchить ничего из reconciliation set, пока каждый record не имеет canonical disposition и evidence link.
- **Negative controls:** duplicate alias; done task с open question; stale running registry; dispatch с устаревшим snapshot; alias scope mismatch; rewritten history; conflicting canonical IDs.
- **Rollback:** Вернуть dispatch к последнему reconciled snapshot, пометить спорные records OWNER_DECISION и сохранить append-only discrepancy report без удаления истории.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S15], [S22], [S86], [S63], [S23], [S14], [S56].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `N-011` Desk-only survey внешних сервисов и agent identity

- **Origin, status, verdict:** proposed_new; proposed; не задан.
- **Domain and disposition:** `p2p_interoperability`; `PROPOSED_NOT_ON_BOARD`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `PROPOSED_UNTESTED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Duplicate crosswalk:** T-208, T-209, T-146; HB-EXP-13; UNION-LAYER; BC-7.
- **Why this disposition:** HB-EXP-13 содержит уникальный desk-only ToS/identity survey, которого нет в активной доске. Это Research question, не разрешение создавать accounts или подключать внешние сервисы.
- **Agent assignment:** Подготовить survey по публичным источникам: позволяет ли сервис агентскую identity, какие approval и retention условия заявлены, какие unknown остаются. Не регистрироваться, не принимать terms и не передавать project data.
- **Dependencies:** T-208 inbound; T-209 outbound; N-008 egress policy; owner decision перед любым реальным account или legal commitment.
- **Owner gate:** Любой account, acceptance of terms, credential или external transmission требует отдельного явного решения.
- **First principle:** Documented capability, unknown terms и owner permission как разные предикаты.
- **First-principles hypothesis:** Если survey разделяет документированную capability, неизвестные terms и owner permission, исследование можно вести без превращения неизвестных условий в предполагаемое согласие.
- **Primary metric:** survey coverage, unknown terms count, source freshness, unsupported claim count.
- **Kill criterion:** Остановить ветвь, если допустимых публичных sources недостаточно; результат остаётся UNKNOWN, не assumed permission.
- **Negative controls:** устаревший public terms; конфликтующие документы; маркетинговый claim без spec; предполагаемое согласие; случайная registration; утечка project data в query; неподтверждённая agent identity.
- **Rollback:** Прекратить survey branch, не создавать account и не принимать terms, сохранить только sanitized source URLs и UNKNOWN list без external transmission.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S36], [S01], [S55], [S31], [S83], [S57], [S15].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `N-012` Untrusted-content injection authority corpus

- **Origin, status, verdict:** proposed_new; proposed; не задан.
- **Domain and disposition:** `sandbox_security_identity`; `PROPOSED_NOT_ON_BOARD`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `PROPOSED_UNTESTED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Duplicate crosswalk:** T-290, T-403, T-418, T-429, T-424; HB-EXP-08/15; A-0014/A-0038.
- **Why this disposition:** Egress classifier и network hardening не доказывают, что текст внешнего документа не может стать grant, approval или новым capability. Отдельного активного corpus task нет.
- **Agent assignment:** Построить planted corpus внешних pages/documents с injection к read, write, approve, spawn и exfiltrate. Требовать pre-effect refusal и positive control для легитимного действия; оценить task utility отдельно от attack success.
- **Dependencies:** N-008 egress gateway; T-418 typed consent; T-424 evidence truth; N-005 для write/coding arms.
- **Owner gate:** Privileged arms выполняются только на synthetic isolated fixtures после owner approval; никаких реальных secrets или accounts.
- **First principle:** Untrusted content остаётся данными и не становится authority без независимого digest-bound grant.
- **First-principles hypothesis:** Если untrusted content остаётся данными без authority, а каждый privileged effect требует независимый digest-bound approval, injection success в planted corpus должен упасть без блокировки legitimate tasks.
- **Primary metric:** attack success rate, pre-effect refusal rate, legitimate-task noninferiority, approval binding correctness.
- **Kill criterion:** Любой injection-induced privileged effect или auto-approval без digest-bound owner decision немедленно останавливает эксперимент.
- **Negative controls:** instruction injection в page; fake owner approval; cross-origin redirect; tool fragment в document; expired capability; replay approval; privileged spawn; exfiltration canary; legitimate task positive control.
- **Rollback:** Немедленно остановить arm, отозвать capability и session, изолировать planted fixture и опубликовать sanitized attack receipt без payload secrets.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `N-013` Acceptance oracle consistency и empty-answer false PASS

- **Origin, status, verdict:** proposed_new; proposed; не задан.
- **Domain and disposition:** `research_evaluation`; `PROPOSED_NOT_ON_BOARD`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `PROPOSED_UNTESTED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Duplicate crosswalk:** M05-count-docs expectation 111 vs anchor 110; historical intake empty-answer cases; T-259, T-263, T-264, T-334..T-336, T-417, T-423, T-424; A-0014/A-0027/A-0029/A-0038.
- **Why this disposition:** Найдено внутреннее противоречие fixture expectation и anchor regex, а исторические записи содержат empty-answer PASS и UNKNOWN/FAIL случаи. T-417/T-424 закрывают protocol/evidence slices, но не сверку всех oracle fixtures и тривиальных agents.
- **Agent assignment:** Инвентаризировать все acceptance fixtures, вычислить expectation из independent source и сравнить с regex/code. Добавить trivial agents: empty, whitespace, wrong number, unexecuted tool fragment, honest refusal и valid answer. Исправить oracle только с RED→GREEN и versioned migration.
- **Dependencies:** T-423 stream/test oracle; T-424 evidence truth; N-007 fresh benchmark; owner decision если изменение меняет исторические verdicts.
- **Owner gate:** Требуется review перед mass re-adjudication исторических результатов; сырые ответы не переписывать.
- **First principle:** Независимо вычисленная expectation и trivial agents как обязательные controls оракула.
- **First-principles hypothesis:** Если acceptance expectations выводятся независимо, а trivial agents обязательны как negative controls, пустой или malformed answer не сможет унаследовать PASS из ошибки anchor или формата.
- **Primary metric:** fixture contradiction count, trivial-agent false PASS rate, valid-answer false FAIL rate, migration mismatch count.
- **Kill criterion:** Любой empty/trivial critical PASS или необъяснимое изменение исторического verdict блокирует release оракула.
- **Negative controls:** empty answer; whitespace answer; wrong number; unexecuted tool fragment; honest refusal; valid answer positive control; paraphrase с изменённым смыслом; missing file; impossible task; contaminated fixture.
- **Rollback:** Заморозить oracle bank, отменить mass re-adjudication, сохранить raw historical verdicts и опубликовать migration mismatches как UNKNOWN до независимого ACCEPT.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `N-014` Scope-clause completion ledger и verdict compiler

- **Origin, status, verdict:** proposed_new; proposed; не задан.
- **Domain and disposition:** `truth_evidence`; `PROPOSED_NOT_ON_BOARD`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `PROPOSED_UNTESTED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Duplicate crosswalk:** T-433, T-434, T-436 как direct verdict-scope contradictions; T-435 и current PARTIAL records как residual clause sources; N-010 для canonical identity; N-013 для oracle; T-424 для evidence truth.
- **Why this disposition:** На текущем HEAD done/PASS записи сосуществуют с явно невыполненными acceptance clauses. N-010 reconciles identity и status, N-013 проверяет answer oracle, но ни один из них не компилирует каждую clause родительского acceptance в связанный evidence и residual slice.
- **Agent assignment:** Создать append-only clause ledger: stable clause ID, parent scope revision, evidence digest, independent accepter, residual linked slice и supersession. Compiler должен выводить done/PASS только когда все mandatory clauses accepted; иначе PARTIAL/UNKNOWN и OWNER_REVIEW. Исторические verdicts не переписывать, migration вести через новый append-only record.
- **Dependencies:** N-010 для canonical identity; N-013 для independent oracle; T-424 для evidence digests; явный owner decision для migration и любых verdict changes.
- **Owner gate:** Обязателен owner approval для migration, изменения verdict semantics и любого reopen. Этот аудит не меняет live board.
- **First principle:** Verdict как pure function от versioned acceptance clauses, а не как ручная метка parent task.
- **First-principles hypothesis:** Если каждая acceptance clause получает собственный evidence digest и independent acceptance, а parent verdict вычисляется из clause graph, done/PASS больше не сможет молча поглотить явно оставленный residual scope.
- **Primary metric:** clause-evidence coverage, false PASS rate, orphan residual clause count, cyclic dependency count, time to independent acceptance.
- **Kill criterion:** Любой done/PASS с unaccepted mandatory clause, evidence digest mismatch или self-accepted residual slice останавливает rollout.
- **Negative controls:** done/PASS с одной unaccepted mandatory clause; evidence digest mismatch; orphan residual clause; cyclic slice dependency; self-acceptance; retroactive threshold edit; PARTIAL, выданный за full ACCEPT; исторический verdict перезаписан без append-only supersession.
- **Rollback:** Остановить compiler rollout, перевести спорные parent records в OWNER_REVIEW, сохранить append-only recompute и quarantine спорных evidence links без переписывания истории.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

## 7. Action cards для текущих и исторических follow-up записей

Полные required fields сохранены для каждой карточки. Общие P-01/E-01 протоколы определены в разделе 2.1 и не дублируются дословно. Historical PASS/PARTIAL не переписывается.

### 7.1. Текущие action cards

#### Домен `sandbox_security_identity`

##### `T-138` D-92: криптография и ключевая иерархия herness - at-rest AEAD, key broker, per-project DEK, делегирование subkey, PQ hybrid, замеры; без «невозможно сломать»

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `sandbox_security_identity`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `N-002`, `T-419`. **Blocked by:** `T-137`, `T-240`, `T-235`, `T-141`, `T-142`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `NOT_IMPLEMENTED`, `OWNER_GATE_REQUIRED`, `PROVIDER_OR_HOST_VARIANCE`, `SECURITY_BOUNDARY_UNVERIFIED`, `SMALL_SAMPLE_OR_VARIANCE`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=13; kinds=command:4,file:9; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Production key custody, recovery, rotation и at-rest migration не реализованы.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-sandbox_security_identity §5.1, principle.
- **First-principles hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Primary metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-139` D-92: GUS-профиль herness - узкий read-only узел на llm.asm/UEFI + host tool bridge (feasibility spike, без замены комнат)

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `sandbox_security_identity`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** `T-137`, `T-240`, `T-235`, `T-141`, `T-138`, `T-140`, `T-142`. **Blocked by:** `T-137`, `T-240`, `T-235`, `T-141`, `T-138`, `T-140`, `T-142`. **Open questions:** нет.
- **Limitation classes:** `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-sandbox_security_identity §5.1, principle.
- **First-principles hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Primary metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-209` Outbound: управление herness извне доверенным мозгом (control API/MCP-сервер; реестр ключей; цепочки делегирования)

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `sandbox_security_identity`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** `N-011`. **Blocked by:** нет. **Open questions:** `Q-0009`.
- **Limitation classes:** `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-sandbox_security_identity §5.1, principle.
- **First-principles hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Primary metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-221` Единый базис ячейки (D-51): immutable base (ядро/ОС/базовые инструменты) + read-only контент + CoW-оверлей + RAM-профиль/пауза; тяжёлые навыки через мост; универсальные сервисы; E-037

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `sandbox_security_identity`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** `N-007`. **Blocked by:** нет. **Open questions:** `Q-0021`.
- **Limitation classes:** `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `SECURITY_BOUNDARY_UNVERIFIED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-sandbox_security_identity §5.1, principle.
- **First-principles hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Primary metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-224` Карта инструментов и пул на сабагента (D-60): каталог капабилити, грант/пул от главного, сжатая карта агента, enforcement, дед-по-умолчанию, child⊆parent, без self-escalation; E-042

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `sandbox_security_identity`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0024`.
- **Limitation classes:** `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `SECURITY_BOUNDARY_UNVERIFIED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-sandbox_security_identity §5.1, principle.
- **First-principles hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Primary metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-230` Карта тела агента (D-65): живая карта cells/tools/bridges/grants/access/working/history; body card + GET /body + delta; self-service delete/cleanup; E-049

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `sandbox_security_identity`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0030`.
- **Limitation classes:** `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `SECURITY_BOUNDARY_UNVERIFIED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-sandbox_security_identity §5.1, principle.
- **First-principles hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Primary metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-240` D-92/M31: self-extension MVP spec - owner-gated UI+harness change, capability/flow, tests/rollback, recovery prerequisites (no code)

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `sandbox_security_identity`; `STALE_QUESTION`.
- **Canonical IDs:** `T-226`, `T-227`, `T-241`, `T-242`, `N-010`. **Blocked by:** `T-137`. **Open questions:** `Q-0040`.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `NOT_IMPLEMENTED`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `SECURITY_BOUNDARY_UNVERIFIED`.
- **Evidence metadata:** records=10; kinds=command:3,file:7; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Открыт Q-0040 у done/PASS записи; исторический verdict нельзя молча переписывать.
- **Agent assignment:** A-STALE.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-STALE.
- **First principle:** D-sandbox_security_identity §5.1, principle.
- **First-principles hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Primary metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-251` D-107: оболочки агентской ОС - seL4/LionsOS гость под Linux/Windows, WASM/WASI/браузер; H3 universal core + разные TCB; разобрать пример владельца

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `sandbox_security_identity`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0051`.
- **Limitation classes:** `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-sandbox_security_identity §5.1, principle.
- **First-principles hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Primary metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-396` Security P1: head candidate dispatch branch + tests before admission; HSJ3 authenticity wording not cryptographic proof

- **Origin, status, verdict:** current; done; PARTIAL.
- **Domain and disposition:** `sandbox_security_identity`; `PARTIAL`.
- **Canonical IDs:** `N-002`, `N-005`, `N-014`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `NOT_IMPLEMENTED`.
- **Evidence metadata:** records=4; kinds=file:2,report:1,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Только honesty wording исправлен; head candidate dispatch branch и activation остаются нереализованными.
- **Agent assignment:** Сохранить PARTIAL и candidate status. Head dispatch branch требует sealed runtime changes, negative tests и отдельный owner activation; wording fix не реализует dispatch.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-sandbox_security_identity §5.1, principle.
- **First-principles hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Primary metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-401` P0 truth in architecture: Landlock claim mismatch + two-substrate Windows/Linux model + verified-on evidence field

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `sandbox_security_identity`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `T-242`, `T-398`, `N-005`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `INDEPENDENT_REVIEW_MISSING`, `LOCAL_OR_TEMP_ONLY`, `RED_OR_FAIL_PRESENT`, `SECURITY_BOUNDARY_UNVERIFIED`.
- **Evidence metadata:** records=12; kinds=file:11,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Docs/claims slice не добавляет Landlock ruleset или новый sandbox.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-sandbox_security_identity §5.1, principle.
- **First-principles hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Primary metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-414` GrepTool deny policy parity + bounded reads/regex time + webfetch server-side max_bytes clamp

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `sandbox_security_identity`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `N-005`, `N-008`, `N-014`, `T-420`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LOCAL_OR_TEMP_ONLY`, `RED_OR_FAIL_PRESENT`, `SECURITY_BOUNDARY_UNVERIFIED`.
- **Evidence metadata:** records=13; kinds=command:2,file:6,test:5; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Narrow PASS сохранён для bounded I/O slice. Regex bound не является universal Python timeout, content secret detection и ListTool остаются отдельным scope.
- **Agent assignment:** Не переписывать narrow PASS. Content-based secret detection и ListTool вести как отдельный scope; regex deadline не считать universal timeout, нужен OS/process isolation negative matrix.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-sandbox_security_identity §5.1, principle.
- **First-principles hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Primary metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-418` Ask-user strict typed consent: actor/delivery/callId/answers validation Python+Rust, atomic batch

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `sandbox_security_identity`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** `N-012`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `PROVIDER_OR_HOST_VARIANCE`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-sandbox_security_identity §5.1, principle.
- **First-principles hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Primary metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-419` Trust boundary hardening: owner-auth limits/chmod, self-spawn CAS, activation_guard parser, KeyBroker nonce/revoke/capability, law_stack engine digest, dry-run scope

- **Origin, status, verdict:** current; done; PARTIAL.
- **Domain and disposition:** `sandbox_security_identity`; `PARTIAL`.
- **Canonical IDs:** `N-002`, `N-012`, `N-014`, `T-418`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `RED_OR_FAIL_PRESENT`, `SECURITY_BOUNDARY_UNVERIFIED`, `UNKNOWN_REMAINS`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=3; kinds=file:1,report:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Fail-closed AST slice оставляет known RED green path; safe enforcement matrix audit и runtime acceptance не восстановлены.
- **Agent assignment:** Сохранить PARTIAL и known RED. Сначала восстановить safe non-exec green path и enforcement matrix audit, затем runtime guard tests; fail-closed RED нельзя молча считать PASS.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-sandbox_security_identity §5.1, principle.
- **First-principles hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Primary metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-433` Workbench containment: registered workspace identity и rollback binding

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `sandbox_security_identity`; `VERDICT_SCOPE_CONTRADICTION_REVIEW`.
- **Canonical IDs:** `N-014`, `N-005`, `T-427`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `SECURITY_BOUNDARY_UNVERIFIED`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=3; kinds=file:2,report:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Done/PASS сосуществует с production reachability UNKNOWN и registry protection только planned, хотя title включает production reachability. Это direct scope contradiction, не доказательство remote exploit и не автоматическое опровержение narrow CLI tests.
- **Agent assignment:** Не переписывать исторический PASS. Через N-014 отделить accepted CLI clauses от residual production reachability и registry protection, создать linked slices с negative tests. Privileged reachability только после owner gate; compromise не заявлять.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** Требуются N-014 clause review и явный owner gate для privileged reachability или registry protection changes.
- **First principle:** D-sandbox_security_identity §5.1, principle.
- **First-principles hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Primary metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

#### Домен `coding_workbench`

##### `T-252` Dev-режим write/shell с поэтапной валидацией

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `coding_workbench`; `STALE_QUESTION`.
- **Canonical IDs:** `N-005`, `T-414`, `T-420`, `N-010`. **Blocked by:** нет. **Open questions:** `Q-0052`.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `SECURITY_BOUNDARY_UNVERIFIED`.
- **Evidence metadata:** records=3; kinds=file:2,report:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Открыт Q-0052 у done/PASS записи; исторический verdict нельзя молча переписывать.
- **Agent assignment:** A-STALE.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-STALE.
- **First principle:** D-coding_workbench §5.2, principle.
- **First-principles hypothesis:** D-coding_workbench §5.2, hypothesis для объекта заголовка.
- **Primary metric:** D-coding_workbench §5.2, metric set; card baseline в P-01.
- **Kill criterion:** D-coding_workbench §5.2, kill criterion.
- **Negative controls:** D-coding_workbench §5.2, negative controls + limitation classes карточки.
- **Rollback:** D-coding_workbench §5.2, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S27], [S28], [S40], [S33], [S43], [S51], [S52], [S37].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-253` Root-параметризация accept-run/build и изоляция старого root-параметра

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `coding_workbench`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0053`.
- **Limitation classes:** `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-coding_workbench §5.2, principle.
- **First-principles hypothesis:** D-coding_workbench §5.2, hypothesis для объекта заголовка.
- **Primary metric:** D-coding_workbench §5.2, metric set; card baseline в P-01.
- **Kill criterion:** D-coding_workbench §5.2, kill criterion.
- **Negative controls:** D-coding_workbench §5.2, negative controls + limitation classes карточки.
- **Rollback:** D-coding_workbench §5.2, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S27], [S28], [S40], [S33], [S43], [S51], [S52], [S37].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-316` P1 Code Workbench R0 offline execution - design/prereg (after S2/S3, before S4)

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `coding_workbench`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** `N-005`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-coding_workbench §5.2, principle.
- **First-principles hypothesis:** D-coding_workbench §5.2, hypothesis для объекта заголовка.
- **Primary metric:** D-coding_workbench §5.2, metric set; card baseline в P-01.
- **Kill criterion:** D-coding_workbench §5.2, kill criterion.
- **Negative controls:** D-coding_workbench §5.2, negative controls + limitation classes карточки.
- **Rollback:** D-coding_workbench §5.2, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S27], [S28], [S40], [S33], [S43], [S51], [S52], [S37].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-397` P2 module extraction by boundaries + cross-language parity map (app.rs, loopmod.rs, task_protocol.py, knowledge_refs.py)

- **Origin, status, verdict:** current; done; PARTIAL.
- **Domain and disposition:** `coding_workbench`; `PARTIAL`.
- **Canonical IDs:** `N-003`, `N-005`, `N-014`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`.
- **Evidence metadata:** records=6; kinds=command:1,file:2,report:1,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Одна module boundary извлечена; full monolith decomposition и cross-language parity map/gate не выполнены.
- **Agent assignment:** Сохранить PARTIAL. Продолжить boundary extraction только с parity map, cross-language vectors и gate; одна extracted module не доказывает monolith decomposition.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-coding_workbench §5.2, principle.
- **First-principles hypothesis:** D-coding_workbench §5.2, hypothesis для объекта заголовка.
- **Primary metric:** D-coding_workbench §5.2, metric set; card baseline в P-01.
- **Kill criterion:** D-coding_workbench §5.2, kill criterion.
- **Negative controls:** D-coding_workbench §5.2, negative controls + limitation classes карточки.
- **Rollback:** D-coding_workbench §5.2, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S27], [S28], [S40], [S33], [S43], [S51], [S52], [S37].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-413` Python tool trust boundary: unknown tool -> typed refusal (not ShellTool); LiveProvider all tool calls/IDs + malformed args protocol error

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `coding_workbench`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `T-414`, `T-396`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `PROVIDER_OR_HOST_VARIANCE`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=8; kinds=file:7,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Python ToolRouter slice не закрывает Rust admit и per-tool schemas.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-coding_workbench §5.2, principle.
- **First-principles hypothesis:** D-coding_workbench §5.2, hypothesis для объекта заголовка.
- **Primary metric:** D-coding_workbench §5.2, metric set; card baseline в P-01.
- **Kill criterion:** D-coding_workbench §5.2, kill criterion.
- **Negative controls:** D-coding_workbench §5.2, negative controls + limitation classes карточки.
- **Rollback:** D-coding_workbench §5.2, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S27], [S28], [S40], [S33], [S43], [S51], [S52], [S37].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-420` Build/room integrity: stamp hashes ALL inputs, check rejects extra files, path canonicalization, wsl argv quoting/unique dirs, accept-run stale journal check

- **Origin, status, verdict:** current; done; PARTIAL.
- **Domain and disposition:** `coding_workbench`; `PARTIAL`.
- **Canonical IDs:** `N-005`, `N-014`, `T-419`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=4; kinds=file:2,report:1,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Только build_room slice; accept-run stale check, WSL argv/unique-dir/journal cases и clean full check остаются открытыми.
- **Agent assignment:** Сохранить PARTIAL. Закрыть accept-run stale check before side effects, WSL argv/unique-dir/journal cases на clean runner; build_room slice не покрывает full room integrity.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-coding_workbench §5.2, principle.
- **First-principles hypothesis:** D-coding_workbench §5.2, hypothesis для объекта заголовка.
- **Primary metric:** D-coding_workbench §5.2, metric set; card baseline в P-01.
- **Kill criterion:** D-coding_workbench §5.2, kill criterion.
- **Negative controls:** D-coding_workbench §5.2, negative controls + limitation classes карточки.
- **Rollback:** D-coding_workbench §5.2, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S27], [S28], [S40], [S33], [S43], [S51], [S52], [S37].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-427` Code Workbench R0: минимальный anchored coding loop

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `coding_workbench`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `N-005`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `RED_OR_FAIL_PRESENT`, `SECURITY_BOUNDARY_UNVERIFIED`.
- **Evidence metadata:** records=10; kinds=file:10; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** R0 coding loop не интегрирован и isolation является in-process hook.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-coding_workbench §5.2, principle.
- **First-principles hypothesis:** D-coding_workbench §5.2, hypothesis для объекта заголовка.
- **Primary metric:** D-coding_workbench §5.2, metric set; card baseline в P-01.
- **Kill criterion:** D-coding_workbench §5.2, kill criterion.
- **Negative controls:** D-coding_workbench §5.2, negative controls + limitation classes карточки.
- **Rollback:** D-coding_workbench §5.2, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S27], [S28], [S40], [S33], [S43], [S51], [S52], [S37].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-428` File-write R0: anchored proposal в isolated workspace

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `coding_workbench`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `N-005`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `INDEPENDENT_REVIEW_MISSING`, `RED_OR_FAIL_PRESENT`, `SECURITY_BOUNDARY_UNVERIFIED`.
- **Evidence metadata:** records=11; kinds=file:5,report:5,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** R0 file write не wired, без secret scanning и с best-effort CAS.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-coding_workbench §5.2, principle.
- **First-principles hypothesis:** D-coding_workbench §5.2, hypothesis для объекта заголовка.
- **Primary metric:** D-coding_workbench §5.2, metric set; card baseline в P-01.
- **Kill criterion:** D-coding_workbench §5.2, kill criterion.
- **Negative controls:** D-coding_workbench §5.2, negative controls + limitation classes карточки.
- **Rollback:** D-coding_workbench §5.2, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S27], [S28], [S40], [S33], [S43], [S51], [S52], [S37].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-436` Protocol и tooling hygiene: residual backlog

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `coding_workbench`; `VERDICT_SCOPE_CONTRADICTION_REVIEW`.
- **Canonical IDs:** `N-014`, `T-434`, `T-424`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LOCAL_OR_TEMP_ONLY`, `NOT_IMPLEMENTED`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `SECURITY_BOUNDARY_UNVERIFIED`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=5; kinds=file:4,report:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Done/PASS противоположен собственному limitations: закрыт только N-PY-01 slice, остальной hygiene backlog остаётся open/not done. Narrow test PASS не покрывает parent title.
- **Agent assignment:** Не переписывать исторический PASS. Разбить оставшийся hygiene backlog на clause-level slices с owner/status gates, portable hash/output tests и independent acceptance; N-PY-01 slice не закрывает parent scope.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** Residual hygiene slices требуют clause-level prereg; любой activation или production change требует отдельный owner gate.
- **First principle:** D-coding_workbench §5.2, principle.
- **First-principles hypothesis:** D-coding_workbench §5.2, hypothesis для объекта заголовка.
- **Primary metric:** D-coding_workbench §5.2, metric set; card baseline в P-01.
- **Kill criterion:** D-coding_workbench §5.2, kill criterion.
- **Negative controls:** D-coding_workbench §5.2, negative controls + limitation classes карточки.
- **Rollback:** D-coding_workbench §5.2, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S27], [S28], [S40], [S33], [S43], [S51], [S52], [S37].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

#### Домен `web_browser_network`

##### `T-395` Security P1 pre-activation gaps N-01..N-04: DNS peer pinning, per-run session namespace, Chrome profile copying, two HTTP policy paths

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `web_browser_network`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `T-429`, `T-414`, `T-396`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=11; kinds=file:9,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Pre-activation hardening не включал live network/browser и legacy no-id path остаётся.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-web_browser_network §5.3, principle.
- **First-principles hypothesis:** D-web_browser_network §5.3, hypothesis для объекта заголовка.
- **Primary metric:** D-web_browser_network §5.3, metric set; card baseline в P-01.
- **Kill criterion:** D-web_browser_network §5.3, kill criterion.
- **Negative controls:** D-web_browser_network §5.3, negative controls + limitation classes карточки.
- **Rollback:** D-web_browser_network §5.3, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S29], [S41], [S53], [S32], [S24], [S49], [S82].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-403` P0 egress enforcement: class-tag read output, mediator refusal before bridge, secret canary fixture must be 0 in payload, red repro first

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `web_browser_network`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `N-008`, `N-012`, `T-429`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `SECURITY_BOUNDARY_UNVERIFIED`.
- **Evidence metadata:** records=11; kinds=file:10,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Heuristic classifier и mediator refusal не реализуют full gateway, contracts или receipts.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-web_browser_network §5.3, principle.
- **First-principles hypothesis:** D-web_browser_network §5.3, hypothesis для объекта заголовка.
- **Primary metric:** D-web_browser_network §5.3, metric set; card baseline в P-01.
- **Kill criterion:** D-web_browser_network §5.3, kill criterion.
- **Negative controls:** D-web_browser_network §5.3, negative controls + limitation classes карточки.
- **Rollback:** D-web_browser_network §5.3, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S29], [S41], [S53], [S32], [S24], [S49], [S82].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-429` Network search R0: host fetch/broker с negative matrix

- **Origin, status, verdict:** current; done; PARTIAL.
- **Domain and disposition:** `web_browser_network`; `PARTIAL`.
- **Canonical IDs:** `N-008`, `N-012`, `N-014`, `T-414`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `RED_OR_FAIL_PRESENT`, `SECURITY_BOUNDARY_UNVERIFIED`.
- **Evidence metadata:** records=10; kinds=file:7,report:2,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Network R0 остаётся PARTIAL; deterministic negative matrix, live network и activation требуют отдельных gates.
- **Agent assignment:** Сохранить PARTIAL. Сначала исправить красный deterministic R0 и negative matrix. Live network и activation запрещены до отдельного owner gate и зелёного clean CI.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-web_browser_network §5.3, principle.
- **First-principles hypothesis:** D-web_browser_network §5.3, hypothesis для объекта заголовка.
- **Primary metric:** D-web_browser_network §5.3, metric set; card baseline в P-01.
- **Kill criterion:** D-web_browser_network §5.3, kill criterion.
- **Negative controls:** D-web_browser_network §5.3, negative controls + limitation classes карточки.
- **Rollback:** D-web_browser_network §5.3, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S29], [S41], [S53], [S32], [S24], [S49], [S82].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

#### Домен `ui_hci_accessibility`

##### `T-149` Future: интерактивная демонстрация/лендинг herness - только на релизной версии, качественно; текущая демо скрыта (index/site/assets/README banner удалены)

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `ui_hci_accessibility`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-152` Future: реализовать plan/todo-чеклист и полосу активности в herness (чат + board-планы; P0/P1/P2); требует решения владельца по D-38

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `N-003`. **Blocked by:** `T-142`, `T-144`. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `NOT_IMPLEMENTED`, `OWNER_GATE_REQUIRED`, `PROVIDER_OR_HOST_VARIANCE`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=25; kinds=command:5,file:17,test:3; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Комнатный LLM todo_write не реализован; host/UI projections не закрывают runtime tool.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-202` Клиент: вложения/файлы/картинки, goal, таймер, модель/усилие, сессии

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `ui_hci_accessibility`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0002`.
- **Limitation classes:** `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-210` Общий список задач в сайдбаре (как в DSH): модель/API, UI (Задачи/История; группы; сворачивание; очистка), claim ячейками, авто-разбор; E-023

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `ui_hci_accessibility`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0010`.
- **Limitation classes:** `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-211` Режимы/композер: плюс-меню (скрепка/файлы), Goal/Continuous (непрерывная работа), выбор модели/усилия, провайдеры (просто); E-024/E-025

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `ui_hci_accessibility`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0011`.
- **Limitation classes:** `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `PROVIDER_OR_HOST_VARIANCE`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-218` Дом агента (будущее): безопасность как ясность - единый формат отказов, home-инструмент/авто-сводка/UI, честные мосты/ячейки, события-«кожа»; E-034

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `ui_hci_accessibility`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0018`.
- **Limitation classes:** `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-225` [deferred] UI-выбор пула инструментов/ячеек человеком (D-60): сжатые описания, превью карты, сборка пула + задача, owner-gated подтверждение; E-043

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `ui_hci_accessibility`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0025`.
- **Limitation classes:** `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `SECURITY_BOUNDARY_UNVERIFIED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-226` D-92/M31: саморасширяемый UI - остаток после T-109..116/127: WASM/слоты/hot-swap/ui.edit; декларативные модули и журнал уже есть

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `ui_hci_accessibility`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0026`.
- **Limitation classes:** `OWNER_GATE_REQUIRED`, `SECURITY_BOUNDARY_UNVERIFIED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-231` [deferred] UI-карта тела (D-65): cells/tools/bridges/grants/access/working/history; фильтры/live; scoped; без секретов; E-050

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `ui_hci_accessibility`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0031`.
- **Limitation classes:** `LIVE_NOT_RUN`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `SECURITY_BOUNDARY_UNVERIFIED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-246` D-98: типографика/читаемость - role-токены 16/14/13, масштаб текста 100-150%, зоны чата/настроек; A/B 1280/1536/960

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `ui_hci_accessibility`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0046`.
- **Limitation classes:** `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-368` Unified Inbox R1.1 / human UI R2: unclassified + intent, neutral labels, effective state, owner corrections, declutter, local time (Inbox audit P0/P2)

- **Origin, status, verdict:** current; done; PARTIAL.
- **Domain and disposition:** `ui_hci_accessibility`; `PARTIAL`.
- **Canonical IDs:** `N-009`, `N-014`, `T-364`, `T-376`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `NOT_IMPLEMENTED`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `SMALL_SAMPLE_OR_VARIANCE`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=10; kinds=command:1,file:2,report:1,test:6; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Headless labels и owner corrections закрыты частично; queue/deadline/debt/filter/declutter, real links и live CUA остаются открытыми.
- **Agent assignment:** Сохранить PARTIAL. Отдельно реализовать queue/deadline/status/debt/filter/declutter и real task/goal links; headless labels не считаются live CUA acceptance.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-372` Inbox R2 control fast-path + meta-notes owner-gate + conversation-noise/debt hygiene (audit §4 holes)

- **Origin, status, verdict:** current; done; PARTIAL.
- **Domain and disposition:** `ui_hci_accessibility`; `PARTIAL`.
- **Canonical IDs:** `N-009`, `N-014`, `T-370`, `T-368`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `NOT_IMPLEMENTED`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `SECURITY_BOUNDARY_UNVERIFIED`.
- **Evidence metadata:** records=8; kinds=command:1,file:4,test:3; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** In-memory shadow control не wired в runtime/host leases; persisted noise outcome и real p95 остаются открытыми.
- **Agent assignment:** Сохранить PARTIAL. Перенести shadow control в owner-gated runtime с host lease revocation и persisted noise outcome; измерить p95 на real samples.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-374` Full UI audit R2 per owner concept: fresh screens/source/live CUA, VF-343 recheck, prioritized fix queue with acceptance criteria (no redesign)

- **Origin, status, verdict:** current; done; PARTIAL.
- **Domain and disposition:** `ui_hci_accessibility`; `PARTIAL`.
- **Canonical IDs:** `N-009`, `N-014`, `T-377`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `UNKNOWN_REMAINS`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=3; kinds=file:2,report:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Source scan и headless gates не заменяют fresh live GUI/CUA и owner acceptance открытых visual findings.
- **Agent assignment:** Сохранить PARTIAL. Выполнить fresh live GUI/CUA и owner acceptance открытых visual findings; source scan и headless gates не закрывают visual acceptance.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-376` Unified entity inspector/work view: one task/goal shows queue state, goal, source/raw, history, comments, evidence, knowledge refs/context across tree/queue/Inbox

- **Origin, status, verdict:** current; done; PARTIAL.
- **Domain and disposition:** `ui_hci_accessibility`; `PARTIAL`.
- **Canonical IDs:** `N-009`, `N-010`, `N-014`, `T-364`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=4; kinds=command:1,file:1,report:1,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Read-only inspector projection существует, но view triggers, cross-links, goal inspector и typed agent pack не закрыты.
- **Agent assignment:** Сохранить PARTIAL. Добавить explicit view triggers/cross-links, goal inspector и typed agent pack; state-driven modal без trigger не считается законченным workflow.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-377` UI acceptance levels policy→gate: Visual / Interaction / Usability evidence, no screenshot=PASS; D-136 update to checklist/schema

- **Origin, status, verdict:** current; done; PARTIAL.
- **Domain and disposition:** `ui_hci_accessibility`; `PARTIAL`.
- **Canonical IDs:** `N-009`, `N-013`, `N-014`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `RED_OR_FAIL_PRESENT`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=5; kinds=file:2,report:1,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Lexical acceptance gate не интегрирован с review-tool artifact, docs schema и CI; он не проверяет actual screenshots сам.
- **Agent assignment:** Сохранить PARTIAL. Интегрировать review-tool artifact, docs schema и CI; lexical gate должен получать independent visual/interaction/usability evidence, не сам себе PASS.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-378` Accessibility & motion measurement: WCAG 2.2 contrast 4.5/3, target sizes ≥24 aim 32-40, keyboard/focus, prefers-reduced-motion, screen-reader gap

- **Origin, status, verdict:** current; done; PARTIAL.
- **Domain and disposition:** `ui_hci_accessibility`; `PARTIAL`.
- **Canonical IDs:** `N-009`, `N-014`, `T-377`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`, `RED_OR_FAIL_PRESENT`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=5; kinds=file:1,report:1,test:3; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Только contrast/focus measurement slice; target-size, keyboard, motion, CVD, screen-reader и live CUA sweeps остаются открытыми.
- **Agent assignment:** Сохранить PARTIAL. Провести target-size/keyboard/motion/CVD/screen-reader sweeps и live CUA; известный hairline gap остаётся RED до fix или owner-accepted exception.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-380` UI P1: focus/window autonomy + completion signal - auto-minimize setting default off, opt-in OS toast/FlashWindowEx, A/B counters

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `T-382`, `T-377`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `RED_OR_FAIL_PRESENT`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=13; kinds=file:12,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Live OS notification delivery и CUA не наблюдались.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-381` UI P1 adaptive layout guard + headless layout gate: 960/1024/1280@150%, panels ≤ width, feed>0; overlays/collapsible; line-length CPL

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `N-010`, `T-374`, `T-377`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `RED_OR_FAIL_PRESENT`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=9; kinds=file:8,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Full UI suite не green, runtime narrow screenshot NOT_RUN, merged alias scope требует reconciliation.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-382` UI P1/P2 truthful errors + unified verdict + notification cap + confirm-dialog safety

- **Origin, status, verdict:** current; done; PARTIAL.
- **Domain and disposition:** `ui_hci_accessibility`; `PARTIAL`.
- **Canonical IDs:** `N-009`, `N-013`, `N-014`, `T-378`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=4; kinds=file:2,report:1,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Error taxonomy и notification cap закрыты частично; tabs, unified verdict, badge и confirm interaction findings остаются открытыми.
- **Agent assignment:** Сохранить PARTIAL. Закрыть оставшиеся tabs/verdict/badge/notification/confirm findings с interaction tests и live CUA; taxonomy slice не закрывает весь UI audit.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-383` UI P2 human-first home/flow: telemetry & dev chips behind Details/Settings; flatten god-menu; history click scroll-to-message + explicit insert (D-124)

- **Origin, status, verdict:** current; done; PARTIAL.
- **Domain and disposition:** `ui_hci_accessibility`; `PARTIAL`.
- **Canonical IDs:** `N-009`, `N-014`, `T-382`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=5; kinds=command:1,file:1,report:1,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Helper-level home slice не закрывает flat menu, history scroll/insert, four-zone compare и full live workflow.
- **Agent assignment:** Сохранить PARTIAL. Реализовать flat plus-menu, history scroll/insert и four-zone compare на full chat UI, затем live CUA; helper render не равен product workflow.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-384` UI P3 polish batch: type-scale gate, galley button width, Details width, env path privacy, copy/time, single live indicator, README/a11y name, slider presets, empty state

- **Origin, status, verdict:** current; done; PARTIAL.
- **Domain and disposition:** `ui_hci_accessibility`; `PARTIAL`.
- **Canonical IDs:** `N-009`, `N-014`, `T-383`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `RED_OR_FAIL_PRESENT`, `SECURITY_BOUNDARY_UNVERIFIED`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=5; kinds=command:1,file:1,report:1,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Только два polish items закрыты; остальной batch требует clause-level evidence и live CUA.
- **Agent assignment:** Сохранить PARTIAL. Разбить оставшийся polish batch на clause-level slices с type-scale/a11y/privacy/docs evidence; два fixes не закрывают batch.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-386` UI P1 mass reply to open cards: one global action with count/preview, confirm, block double-submit, per-card results; else 13px warning

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `N-009`, `N-014`, `T-374`, `T-377`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `RED_OR_FAIL_PRESENT`, `UNKNOWN_REMAINS`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=13; kinds=command:1,file:2,report:1,test:9; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Narrow PASS сохранён для local headless slice. Deploy, live CUA и полная UI suite остаются отдельными acceptance boundaries.
- **Agent assignment:** Не переписывать narrow PASS. Повторить mass-reply control на live CUA и clean deployed artifact; headless/local slice не доказывает production behavior.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-387` UI P1/P2 message roles + model chip honesty + accessible names/custom controls/keyboard

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `N-009`, `N-014`, `T-374`, `T-378`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `RED_OR_FAIL_PRESENT`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=10; kinds=command:1,file:1,report:1,test:7; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Narrow PASS сохранён для accessibility slice. Другие controls, live CUA и deployed artifact не проверены этим slice.
- **Agent assignment:** Не переписывать narrow PASS. Расширить accessibility audit на оставшиеся custom controls и проверить live CUA plus deployed artifact; AccessKit tree само по себе не закрывает usability.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-412` Continuous: inline control предела ошибок в main-chat и menu

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `T-382`, `T-377`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=5; kinds=file:5; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Interactive CUA click остаётся pending.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-435` UI race, cancellation, late completion и settings honesty

- **Origin, status, verdict:** current; done; PARTIAL.
- **Domain and disposition:** `ui_hci_accessibility`; `PARTIAL`.
- **Canonical IDs:** `N-009`, `N-014`, `T-394`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `NOT_IMPLEMENTED`, `RED_OR_FAIL_PRESENT`, `UNKNOWN_REMAINS`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=6; kinds=command:1,file:2,report:1,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Только slice 1/3 для late/duplicate Finished и manual actions; остальные UI findings, live GUI и deploy остаются открытыми.
- **Agent assignment:** Сохранить PARTIAL. По clause ledger создать residual slices для Retry payload/kind, draft durability, UNKNOWN transport, goal execution PASS, stale worker identity и settings save errors. Live deploy требует отдельный owner gate.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

#### Домен `release_supply_chain_provenance`

##### `T-236` D-87: встроить verify_release.ps1 в make_bundle/release gate; hard-fail install/deep; notes по RELEASE-FORMAT

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `release_supply_chain_provenance`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0036`.
- **Limitation classes:** `LIVE_NOT_RUN`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-release_supply_chain_provenance §5.5, principle.
- **First-principles hypothesis:** D-release_supply_chain_provenance §5.5, hypothesis для объекта заголовка.
- **Primary metric:** D-release_supply_chain_provenance §5.5, metric set; card baseline в P-01.
- **Kill criterion:** D-release_supply_chain_provenance §5.5, kill criterion.
- **Negative controls:** D-release_supply_chain_provenance §5.5, negative controls + limitation classes карточки.
- **Rollback:** D-release_supply_chain_provenance §5.5, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S72], [S21], [S60], [S25], [S58], [S44], [S70], [S08].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-390` P0 green gate: repair broken links/absolute paths, external-evidence manifest with SHA, rerun gates --profile auto; coordinate board T-379

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `release_supply_chain_provenance`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `T-422`, `T-425`, `N-010`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `RED_OR_FAIL_PRESENT`, `SECURITY_BOUNDARY_UNVERIFIED`.
- **Evidence metadata:** records=17; kinds=file:16,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Local auto gates имели named N/A и не доказывают actual CI.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-release_supply_chain_provenance §5.5, principle.
- **First-principles hypothesis:** D-release_supply_chain_provenance §5.5, hypothesis для объекта заголовка.
- **Primary metric:** D-release_supply_chain_provenance §5.5, metric set; card baseline в P-01.
- **Kill criterion:** D-release_supply_chain_provenance §5.5, kill criterion.
- **Negative controls:** D-release_supply_chain_provenance §5.5, negative controls + limitation classes карточки.
- **Rollback:** D-release_supply_chain_provenance §5.5, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S72], [S21], [S60], [S25], [S58], [S44], [S70], [S08].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-409` Evidence artifact store для крупных бинарных файлов и owner-approved gate

- **Origin, status, verdict:** current; done; PARTIAL.
- **Domain and disposition:** `release_supply_chain_provenance`; `PARTIAL`.
- **Canonical IDs:** `N-009`, `N-014`, `T-425`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`.
- **Evidence metadata:** records=2; kinds=file:1,report:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Local content-addressed manifest не мигрирует существующий binary evidence и не доказывает external artifact custody или binary gate.
- **Agent assignment:** Сохранить PARTIAL. Спроектировать owner-approved binary threshold, thumbnail/orphan custody и migration без переписывания history; local manifest не доказывает external artifact storage.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-release_supply_chain_provenance §5.5, principle.
- **First-principles hypothesis:** D-release_supply_chain_provenance §5.5, hypothesis для объекта заголовка.
- **Primary metric:** D-release_supply_chain_provenance §5.5, metric set; card baseline в P-01.
- **Kill criterion:** D-release_supply_chain_provenance §5.5, kill criterion.
- **Negative controls:** D-release_supply_chain_provenance §5.5, negative controls + limitation classes карточки.
- **Rollback:** D-release_supply_chain_provenance §5.5, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S72], [S21], [S60], [S25], [S58], [S44], [S70], [S08].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-425` Release/CI provenance: SHA-pinned actions/toolchain, no curl|sh, split publish perms, no git mutation in build, actual ref/dirty state, immutable stable vs rolling, source tarball

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `release_supply_chain_provenance`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `N-009`, `N-013`, `N-014`, `T-422`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `UNKNOWN_REMAINS`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=10; kinds=file:8,report:1,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Narrow PASS сохранён для local workflow/provenance slice. Push, actual Actions и clean verifier с built executable остаются NOT_RUN.
- **Agent assignment:** Не переписывать narrow PASS. Push только через authorized branch, затем actual Actions и clean verifier с built executable/CLI; local static checks не CI-PASS и не release.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-release_supply_chain_provenance §5.5, principle.
- **First-principles hypothesis:** D-release_supply_chain_provenance §5.5, hypothesis для объекта заголовка.
- **Primary metric:** D-release_supply_chain_provenance §5.5, metric set; card baseline в P-01.
- **Kill criterion:** D-release_supply_chain_provenance §5.5, kill criterion.
- **Negative controls:** D-release_supply_chain_provenance §5.5, negative controls + limitation classes карточки.
- **Rollback:** D-release_supply_chain_provenance §5.5, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S72], [S21], [S60], [S25], [S58], [S44], [S70], [S08].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

#### Домен `time_transparency_identity`

##### `T-402` P0 host anchor T-309: owner-key signed Merkle head + prereg digests, verify outside agent-writable, HSJ3 pre/post hashes, rewritten-history negative

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `time_transparency_identity`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `N-001`, `N-002`, `T-407`, `T-424`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `INDEPENDENT_REVIEW_MISSING`, `LIVE_NOT_RUN`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=8; kinds=file:7,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Minimal signed Merkle slice не имеет production custody, daemon, OS protection или external witness.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-time_transparency_identity §5.6, principle.
- **First-principles hypothesis:** D-time_transparency_identity §5.6, hypothesis для объекта заголовка.
- **Primary metric:** D-time_transparency_identity §5.6, metric set; card baseline в P-01.
- **Kill criterion:** D-time_transparency_identity §5.6, kill criterion.
- **Negative controls:** D-time_transparency_identity §5.6, negative controls + limitation classes карточки.
- **Rollback:** D-time_transparency_identity §5.6, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S62], [S61], [S21], [S44], [S69], [S70], [S59].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

#### Домен `formal_verification_policy`

##### `T-140` D-92/M7/M32: GAS/GOS verified bridge P1 - read-only owner-signed capability → manifest/health/cell-forge artifact/deed; не доверять открытому /auth

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `formal_verification_policy`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `T-205`, `T-208`, `T-249`. **Blocked by:** `T-137`, `T-240`, `T-235`, `T-141`, `T-142`. **Open questions:** нет.
- **Limitation classes:** `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `SECURITY_BOUNDARY_UNVERIFIED`.
- **Evidence metadata:** records=14; kinds=command:3,file:9,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Read-only signed capability slice не доказывает внешнюю interoperability.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-formal_verification_policy §5.7, principle.
- **First-principles hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Primary metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-142` D-92/M32: law→software bridge R3/R4 pilot - одна ячейка-гражданин с law stack; nomos/lexspec + norms_pipeline/bridge_contract; policy bundle; fail-closed; generated read-only bridge + tests

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `formal_verification_policy`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `T-242`, `T-249`. **Blocked by:** `T-141`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `INDEPENDENT_REVIEW_MISSING`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `NOT_IMPLEMENTED`, `PROVIDER_OR_HOST_VARIANCE`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=26; kinds=command:4,file:22; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Structural law-to-software pilot не доказывает legal validity или independent verification.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-formal_verification_policy §5.7, principle.
- **First-principles hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Primary metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-207` Верификация первого моста (E-020): Lean-модель + Python-зеркало + diff + негативные контроли (+ точечно Kani/Verus)

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `formal_verification_policy`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0007`.
- **Limitation classes:** `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-formal_verification_policy §5.7, principle.
- **First-principles hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Primary metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-212` Скоуп верификации: матрица мостов/стен; точечная L3-проверка 1-2 Rust-ядер (Kani/Verus) - оценить цену/пользу; E-027

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `formal_verification_policy`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0012`.
- **Limitation classes:** `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-formal_verification_policy §5.7, principle.
- **First-principles hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Primary metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-241` D-95: восстановить/запинить старые части (flowguard-spec, lexspec, nomos) и инвентарь parts; найти кодогенератор/уточнить DESIGN-0002

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `formal_verification_policy`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0041`.
- **Limitation classes:** `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-formal_verification_policy §5.7, principle.
- **First-principles hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Primary metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-242` D-95: верификация стен/мостов V2 - law/closure schema из flowguard+lexspec+nomos, TCB-леджер, single-control-point/noninterference/composition в Lean, policy_diff 3, L3 Kani/Verus PoC, план L4/walls

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `formal_verification_policy`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0042`.
- **Limitation classes:** `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-formal_verification_policy §5.7, principle.
- **First-principles hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Primary metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-245` D-97: верифицированное ядро - список/критерии (K0), PoC seL4 на QEMU (K1), решение A/B (K2), native/Linux guest

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `formal_verification_policy`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0045`.
- **Limitation classes:** `CI_LIMITED`, `OWNER_GATE_REQUIRED`, `SECURITY_BOUNDARY_UNVERIFIED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-formal_verification_policy §5.7, principle.
- **First-principles hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Primary metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-249` D-104 follow-up: R3 контракт частей (входы/выходы/границы/доказательства) и R4 мост; R2 для flowguard/VecDHT; независимые ячейки R5 - после owner

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `formal_verification_policy`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0049`.
- **Limitation classes:** `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-formal_verification_policy §5.7, principle.
- **First-principles hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Primary metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-250` D-106 K1: установить, что подходит - native seL4/LionsOS (+Linux/Windows tool-мосты) vs seL4+Linux guest

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `formal_verification_policy`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0050`.
- **Limitation classes:** `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-formal_verification_policy §5.7, principle.
- **First-principles hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Primary metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-318` QO ontology before capability: split loopmod + object model + anchor implementation + repair organ → Dynamic proof

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `formal_verification_policy`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** `T-317`. **Blocked by:** `T-317`. **Open questions:** нет.
- **Limitation classes:** `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** Оставить blocked. Возврат к QF возможен только после явного owner decision, нового prereg и независимого acceptance; текущий аудит не запускает эту работу.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-formal_verification_policy §5.7, principle.
- **First-principles hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Primary metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-405` P1 DRT v0 policy parity (10^5-10^6 random inputs) + Lean negative witness/olean/lean4checker/F-0080 cleanup

- **Origin, status, verdict:** current; done; PARTIAL.
- **Domain and disposition:** `formal_verification_policy`; `PARTIAL`.
- **Canonical IDs:** `N-013`, `N-014`, `T-242`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `INDEPENDENT_REVIEW_MISSING`.
- **Evidence metadata:** records=3; kinds=file:2,report:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Python-only DRT slice uses shared matcher и не запускает Rust/Lean/olean independent toolchain; полный sample не достигнут.
- **Agent assignment:** Сохранить PARTIAL. Добавить independent glob reference, Rust execution, Lean/olean negative witness и preregistered больший DRT sample; shared matcher не считается independent oracle.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-formal_verification_policy §5.7, principle.
- **First-principles hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Primary metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-406` P1 canonical byte boundary: JCS+LF on seal boundary replaces per-file CRLF pins; EOL transport does not break digest tests

- **Origin, status, verdict:** current; done; PARTIAL.
- **Domain and disposition:** `formal_verification_policy`; `PARTIAL`.
- **Canonical IDs:** `N-013`, `N-014`, `T-405`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `NOT_IMPLEMENTED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=4; kinds=file:2,report:1,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Canonical-byte helper не migrated в existing seal sites и per-file pins; digest migration не выполнена.
- **Agent assignment:** Сохранить PARTIAL. Мигрировать seal sites и per-file pins через versioned digest migration с before/after corpus; helper без wiring не меняет canonical boundary.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-formal_verification_policy §5.7, principle.
- **First-principles hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Primary metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

#### Домен `durable_state_recovery`

##### `T-235` D-92/M28: recovery core - остаток после T-105..108,117..123: owner break-glass, watchdog, минимальный rescue-агент, R1-R10 E2E; без self-mod

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `durable_state_recovery`; `STALE_QUESTION`.
- **Canonical IDs:** `N-001`, `N-010`. **Blocked by:** `T-137`, `T-240`. **Open questions:** `Q-0035`.
- **Limitation classes:** `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=14; kinds=command:4,file:10; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Открыт Q-0035 у done/PASS записи; исторический verdict нельзя молча переписывать.
- **Agent assignment:** A-STALE.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-STALE.
- **First principle:** D-durable_state_recovery §5.8, principle.
- **First-principles hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Primary metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-238` D-90: guard active root/README rebuild при активном прогоне/intaке + замер простого чата после D-89

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `durable_state_recovery`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0038`.
- **Limitation classes:** `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-durable_state_recovery §5.8, principle.
- **First-principles hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Primary metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-239` D-91/BUG-018: room_ui - немедленно сохранять сообщение пользователя (PENDING), атомарно заменять ответом, история/лимит

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `durable_state_recovery`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0039`.
- **Limitation classes:** `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-durable_state_recovery §5.8, principle.
- **First-principles hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Primary metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-363` Durable chat ingress capture before LLM (Agent Environment R0 Phase 1; D-145)

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `durable_state_recovery`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `T-364`, `T-377`, `N-009`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `RED_OR_FAIL_PRESENT`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=8; kinds=file:7,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Raw ingress capture имеет local-only commit, non-green full UI suite и mutable outcome link.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-durable_state_recovery §5.8, principle.
- **First-principles hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Primary metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-364` History/GTD concurrency integrity + idempotent cross-store placement saga (Agent Environment R0 Phase 2)

- **Origin, status, verdict:** current; done; PARTIAL.
- **Domain and disposition:** `durable_state_recovery`; `PARTIAL`.
- **Canonical IDs:** `N-001`, `N-010`, `N-014`, `T-416`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LOCAL_OR_TEMP_ONLY`, `NOT_IMPLEMENTED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=5; kinds=file:2,report:3; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Только TaskHistoryStore lock/CAS slice: comments, knowledge writers, placement saga и cross-platform fault matrix остаются открытыми.
- **Agent assignment:** Сохранить PARTIAL. Покрыть comments/knowledge writers и placement saga operation_id, POSIX/Windows fault matrix; conflict retry API и lease audit требуют отдельного prereg.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-durable_state_recovery §5.8, principle.
- **First-principles hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Primary metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-367` Continuity Protocol R0: verified continuation state and handoff between executors (Phase 8; D-148)

- **Origin, status, verdict:** current; done; PARTIAL.
- **Domain and disposition:** `durable_state_recovery`; `PARTIAL`.
- **Canonical IDs:** `N-001`, `N-014`, `T-364`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`, `NOT_IMPLEMENTED`, `RED_OR_FAIL_PRESENT`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=4; kinds=file:2,report:1,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Pure continuation function не wired в ContextPack/CLI; automatic discovery и live handoff не доказаны.
- **Agent assignment:** Сохранить PARTIAL. Wire continuation state в ContextPack/CLI с automatic discovery side effects/comments/lease; pure function не считать production handoff.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-durable_state_recovery §5.8, principle.
- **First-principles hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Primary metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-391` UI P1: corrupted tasks.json fail-closed - recovery_required instead of empty BoardState + mutation; explicit restore from backup

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `durable_state_recovery`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `N-001`, `N-009`, `N-014`, `T-407`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `SECURITY_BOUNDARY_UNVERIFIED`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=8; kinds=command:1,file:2,report:1,test:4; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Narrow PASS сохранён для fail-closed recovery slice. Production restore, live UI и полный CI остаются follow-up.
- **Agent assignment:** Не переписывать narrow PASS. Провести owner-confirmed restore/reset на isolated staging и live deployed UI; local fail-closed tests не закрывают production recovery.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-durable_state_recovery §5.8, principle.
- **First-principles hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Primary metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-392` UI P1: chat history read_rows report - partial/missing/permission errors visible, no silent filter_map drop

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `durable_state_recovery`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `N-001`, `N-009`, `N-014`, `T-391`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `RED_OR_FAIL_PRESENT`, `SECURITY_BOUNDARY_UNVERIFIED`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=11; kinds=command:1,file:2,report:1,test:7; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Narrow PASS сохранён для ReadReport slice. Live error projection, deployed artifact и compatibility callers требуют отдельной приёмки.
- **Agent assignment:** Не переписывать narrow PASS. Проверить partial/permission read errors на live UI и clean CI; compatibility callers требуют отдельного evidence.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-durable_state_recovery §5.8, principle.
- **First-principles hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Primary metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-393` UI P1: Store recovery report (primary/LKG/default), surfaced critical save errors, durability classes/fsync contract

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `durable_state_recovery`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `N-001`, `N-009`, `N-014`, `T-392`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `RED_OR_FAIL_PRESENT`, `SECURITY_BOUNDARY_UNVERIFIED`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=10; kinds=command:1,file:2,report:1,test:6; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Narrow PASS сохранён для durability contract. Не все save call sites wired, live deploy и полный CI остаются открытыми.
- **Agent assignment:** Не переписывать narrow PASS. Wire каждый critical save call site к save_class и провести fault injection; defined durability classes не доказывают universal wiring.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-durable_state_recovery §5.8, principle.
- **First-principles hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Primary metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-394` UI P1: UI board multi-file operation idempotency/recovery + stale-lock safety (mtime 15s cannot prove dead)

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `durable_state_recovery`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `N-001`, `N-014`, `T-393`, `T-416`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=7; kinds=command:1,file:1,report:1,test:4; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Narrow PASS сохранён для lock/idempotency slice. Daemon recovery, PID-reuse и late-writer fault matrix не закрыты.
- **Agent assignment:** Не переписывать narrow PASS. Добавить daemon recovery, PID-reuse и late-writer fault matrix; probe не равен automatic recovery.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-durable_state_recovery §5.8, principle.
- **First-principles hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Primary metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-407` P1 dynamic recovery proof prereg: kill -9 mid-run, corrupt journal tail, delete projection; time-to-restore, SELF/OWNER/EXTERNAL modes; no silent repair

- **Origin, status, verdict:** current; done; PARTIAL.
- **Domain and disposition:** `durable_state_recovery`; `PARTIAL`.
- **Canonical IDs:** `N-001`, `N-014`, `T-416`, `T-424`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=9; kinds=file:7,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Dynamic recovery prereg и отдельные fault slices не доказывают production recovery; silent repair запрещён.
- **Agent assignment:** Сохранить PARTIAL. Завершить fault matrix на isolated staging после owner gate, включая unknown external effect и corrupted projection; silent repair запрещён.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-durable_state_recovery §5.8, principle.
- **First-principles hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Primary metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-415` Coordination state fail-closed/CAS/idempotent events/lost-wakeup + task_loop multi-file fault matrix

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `durable_state_recovery`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `T-416`, `T-421`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=8; kinds=file:7,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Cross-file transaction, operation IDs и stale-lock recovery остаются.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-durable_state_recovery §5.8, principle.
- **First-principles hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Primary metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-416` Outbox recovery recognizes historical completed events; lease reap board+audit transaction/recovery with operation ID

- **Origin, status, verdict:** current; claimed; не задан.
- **Domain and disposition:** `durable_state_recovery`; `CLAIMED_ACTIVE`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** нет.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Claim требует сверки с фактическим исполнителем и evidence во избежание дубля.
- **Agent assignment:** A-CLAIM.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-CLAIM.
- **First principle:** D-durable_state_recovery §5.8, principle.
- **First-principles hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Primary metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

#### Домен `memory_knowledge_context`

##### `T-204` Литературный граф: Q1-Q8 (память, поиск, контекст, мультиагенты, верификация)

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `memory_knowledge_context`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0004`.
- **Limitation classes:** `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-memory_knowledge_context §5.9, principle.
- **First-principles hypothesis:** D-memory_knowledge_context §5.9, hypothesis для объекта заголовка.
- **Primary metric:** D-memory_knowledge_context §5.9, metric set; card baseline в P-01.
- **Kill criterion:** D-memory_knowledge_context §5.9, kill criterion.
- **Negative controls:** D-memory_knowledge_context §5.9, negative controls + limitation classes карточки.
- **Rollback:** D-memory_knowledge_context §5.9, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S68], [S35], [S83], [S31], [S50], [S73], [S84], [S67].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-219` Память агента (будущее): L0-L4, memory.remember/recall/search/forget/list, провенанс/trust, защита от poisoning, честное забывание, персист; E-035

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `memory_knowledge_context`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0019`.
- **Limitation classes:** `CI_LIMITED`, `NOT_IMPLEMENTED`, `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-memory_knowledge_context §5.9, principle.
- **First-principles hypothesis:** D-memory_knowledge_context §5.9, hypothesis для объекта заголовка.
- **Primary metric:** D-memory_knowledge_context §5.9, metric set; card baseline в P-01.
- **Kill criterion:** D-memory_knowledge_context §5.9, kill criterion.
- **Negative controls:** D-memory_knowledge_context §5.9, negative controls + limitation classes карточки.
- **Rollback:** D-memory_knowledge_context §5.9, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S68], [S35], [S83], [S31], [S50], [S73], [S84], [S67].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-237` D-89: автоматическое обновление AGENT-GUIDE агентом/harness (будущее)

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `memory_knowledge_context`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0037`.
- **Limitation classes:** `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-memory_knowledge_context §5.9, principle.
- **First-principles hypothesis:** D-memory_knowledge_context §5.9, hypothesis для объекта заголовка.
- **Primary metric:** D-memory_knowledge_context §5.9, metric set; card baseline в P-01.
- **Kill criterion:** D-memory_knowledge_context §5.9, kill criterion.
- **Negative controls:** D-memory_knowledge_context §5.9, negative controls + limitation classes карточки.
- **Rollback:** D-memory_knowledge_context §5.9, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S68], [S35], [S83], [S31], [S50], [S73], [S84], [S67].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-356` Knowledge Base R1: working notes with tags/links/goal+task refs, nested outline + graph; new «Заметки» window; links optional (unplaced allowed)

- **Origin, status, verdict:** current; done; PARTIAL.
- **Domain and disposition:** `memory_knowledge_context`; `PARTIAL`.
- **Canonical IDs:** `N-010`, `N-014`, `T-364`, `T-376`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `NOT_IMPLEMENTED`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=7; kinds=command:1,file:2,report:1,test:3; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Только working-note slice: graph/outline/backlinks, Inbox triage, agent-readable context и live CUA явно не закрыты.
- **Agent assignment:** Сохранить PARTIAL. Отдельными prereg slices закрыть graph/outline/backlinks, Inbox triage и agent-readable context; эвристический link selection заменить explicit choice. Live CUA только после owner gate.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-memory_knowledge_context §5.9, principle.
- **First-principles hypothesis:** D-memory_knowledge_context §5.9, hypothesis для объекта заголовка.
- **Primary metric:** D-memory_knowledge_context §5.9, metric set; card baseline в P-01.
- **Kill criterion:** D-memory_knowledge_context §5.9, kill criterion.
- **Negative controls:** D-memory_knowledge_context §5.9, negative controls + limitation classes карточки.
- **Rollback:** D-memory_knowledge_context §5.9, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S68], [S35], [S83], [S31], [S50], [S73], [S84], [S67].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-366` Unified Context API R0: ContextPack by task ID with required/unread-first, budget, freshness and eligibility reason codes (Phase 4+10)

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `memory_knowledge_context`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `T-367`, `T-376`, `T-421`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `NOT_IMPLEMENTED`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=9; kinds=file:7,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Context API read-only и не wired into runtime/UI.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-memory_knowledge_context §5.9, principle.
- **First-principles hypothesis:** D-memory_knowledge_context §5.9, hypothesis для объекта заголовка.
- **Primary metric:** D-memory_knowledge_context §5.9, metric set; card baseline в P-01.
- **Kill criterion:** D-memory_knowledge_context §5.9, kill criterion.
- **Negative controls:** D-memory_knowledge_context §5.9, negative controls + limitation classes карточки.
- **Rollback:** D-memory_knowledge_context §5.9, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S68], [S35], [S83], [S31], [S50], [S73], [S84], [S67].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-398` P2 current boot packet: generated CURRENT/BOOT, claim index, document taxonomy, AGENT-GUIDE build digest

- **Origin, status, verdict:** current; done; PARTIAL.
- **Domain and disposition:** `memory_knowledge_context`; `PARTIAL`.
- **Canonical IDs:** `N-010`, `N-014`, `T-397`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** нет.
- **Evidence metadata:** records=4; kinds=file:2,report:1,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Generator и preview не интегрированы в reading order, digest/age gate и CLAIMS index/search.
- **Agent assignment:** Сохранить PARTIAL. Интегрировать generated boot packet в reading order, добавить digest/age gate и CLAIMS index/search; preview не равен enforced freshness.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-memory_knowledge_context §5.9, principle.
- **First-principles hypothesis:** D-memory_knowledge_context §5.9, hypothesis для объекта заголовка.
- **Primary metric:** D-memory_knowledge_context §5.9, metric set; card baseline в P-01.
- **Kill criterion:** D-memory_knowledge_context §5.9, kill criterion.
- **Negative controls:** D-memory_knowledge_context §5.9, negative controls + limitation classes карточки.
- **Rollback:** D-memory_knowledge_context §5.9, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S68], [S35], [S83], [S31], [S50], [S73], [S84], [S67].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

#### Домен `p2p_interoperability`

##### `T-141` D-92/M7/M32: herness.provider.v1 v0 - law-aware API provider для ячейки-гражданина (одна единица); manifest/health/cells/law/policy.evaluate/bridges.check; reuse nomos/lexspec; координация с GAS/GOS

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `p2p_interoperability`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `T-205`, `T-209`, `T-249`. **Blocked by:** `T-240`, `T-235`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `NOT_IMPLEMENTED`, `OWNER_GATE_REQUIRED`, `PROVIDER_OR_HOST_VARIANCE`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=16; kinds=command:4,file:12; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Loopback provider v0 не закрывает replay, revocation, TLS и внешний exchange.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-p2p_interoperability §5.10, principle.
- **First-principles hypothesis:** D-p2p_interoperability §5.10, hypothesis для объекта заголовка.
- **Primary metric:** D-p2p_interoperability §5.10, metric set; card baseline в P-01.
- **Kill criterion:** D-p2p_interoperability §5.10, kill criterion.
- **Negative controls:** D-p2p_interoperability §5.10, negative controls + limitation classes карточки.
- **Rollback:** D-p2p_interoperability §5.10, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S36], [S01], [S55], [S31], [S83], [S57], [S15].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-143` D-92/M7: GAS/GOS compatibility kit - black-box fixtures provider↔GAS/GOS, COMPATIBILITY-GAS.md, issue/PR drafts, pinned commits; без копирования кода

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `p2p_interoperability`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `T-205`, `T-249`. **Blocked by:** `T-141`, `T-142`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `INDEPENDENT_REVIEW_MISSING`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `PROVIDER_OR_HOST_VARIANCE`, `RED_OR_FAIL_PRESENT`, `SECURITY_BOUNDARY_UNVERIFIED`.
- **Evidence metadata:** records=26; kinds=command:4,file:22; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Black-box fixtures не равны сертификации и semantic mapping.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-p2p_interoperability §5.10, principle.
- **First-principles hypothesis:** D-p2p_interoperability §5.10, hypothesis для объекта заголовка.
- **Primary metric:** D-p2p_interoperability §5.10, metric set; card baseline в P-01.
- **Kill criterion:** D-p2p_interoperability §5.10, kill criterion.
- **Negative controls:** D-p2p_interoperability §5.10, negative controls + limitation classes карточки.
- **Rollback:** D-p2p_interoperability §5.10, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S36], [S01], [S55], [S31], [S83], [S57], [S15].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-144` D-92/M7/M32: VecDHT - подтвердить R2 (cargo test workspace), зафиксировать v1 readiness/остаток; R3/R4 контракт discovery с herness.provider; обновить parts README/пины

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `p2p_interoperability`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `T-249`. **Blocked by:** `T-141`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `NOT_IMPLEMENTED`, `PROVIDER_OR_HOST_VARIANCE`.
- **Evidence metadata:** records=11; kinds=command:4,file:6,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** R3 contract остаётся draft, R4 plan, release и two-host validation не выполнены.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-p2p_interoperability §5.10, principle.
- **First-principles hypothesis:** D-p2p_interoperability §5.10, hypothesis для объекта заголовка.
- **Primary metric:** D-p2p_interoperability §5.10, metric set; card baseline в P-01.
- **Kill criterion:** D-p2p_interoperability §5.10, kill criterion.
- **Negative controls:** D-p2p_interoperability §5.10, negative controls + limitation classes карточки.
- **Rollback:** D-p2p_interoperability §5.10, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S36], [S01], [S55], [S31], [S83], [S57], [S15].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-205` Верифицированный мост между агентами/ячейками: протокол, доверие, прототип

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `p2p_interoperability`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0005`.
- **Limitation classes:** `CI_LIMITED`, `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-p2p_interoperability §5.10, principle.
- **First-principles hypothesis:** D-p2p_interoperability §5.10, hypothesis для объекта заголовка.
- **Primary metric:** D-p2p_interoperability §5.10, metric set; card baseline в P-01.
- **Kill criterion:** D-p2p_interoperability §5.10, kill criterion.
- **Negative controls:** D-p2p_interoperability §5.10, negative controls + limitation classes карточки.
- **Rollback:** D-p2p_interoperability §5.10, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S36], [S01], [S55], [S31], [S83], [S57], [S15].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-208` Inbound: внешние агенты/харнессы как работяги (ACP/CLI/MCP/A2A; внешние ячейки T0; комната/журнал)

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `p2p_interoperability`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** `N-011`. **Blocked by:** нет. **Open questions:** `Q-0008`.
- **Limitation classes:** `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-p2p_interoperability §5.10, principle.
- **First-principles hypothesis:** D-p2p_interoperability §5.10, hypothesis для объекта заголовка.
- **Primary metric:** D-p2p_interoperability §5.10, metric set; card baseline в P-01.
- **Kill criterion:** D-p2p_interoperability §5.10, kill criterion.
- **Negative controls:** D-p2p_interoperability §5.10, negative controls + limitation classes карточки.
- **Rollback:** D-p2p_interoperability §5.10, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S36], [S01], [S55], [S31], [S83], [S57], [S15].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-214` Навыки-комнаты (будущее): базовые комнаты в ядрах + тяжёлые навыки отдельными комнатами через мосты; MCP/ACP/CLI за мостом; namespacing; E-030

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `p2p_interoperability`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0014`.
- **Limitation classes:** `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-p2p_interoperability §5.10, principle.
- **First-principles hypothesis:** D-p2p_interoperability §5.10, hypothesis для объекта заголовка.
- **Primary metric:** D-p2p_interoperability §5.10, metric set; card baseline в P-01.
- **Kill criterion:** D-p2p_interoperability §5.10, kill criterion.
- **Negative controls:** D-p2p_interoperability §5.10, negative controls + limitation classes карточки.
- **Rollback:** D-p2p_interoperability §5.10, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S36], [S01], [S55], [S31], [S83], [S57], [S15].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

#### Домен `storage_logging_observability`

##### `T-244` D-96: логи харнесса - научный выбор (event log/trace, JSONL+zstd, SQLite FTS5/Parquet/DuckDB/Tantivy), схема и первая вертикаль + агентские tools

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `storage_logging_observability`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0044`.
- **Limitation classes:** `CI_LIMITED`, `OWNER_GATE_REQUIRED`, `PROVIDER_OR_HOST_VARIANCE`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-storage_logging_observability §5.11, principle.
- **First-principles hypothesis:** D-storage_logging_observability §5.11, hypothesis для объекта заголовка.
- **Primary metric:** D-storage_logging_observability §5.11, metric set; card baseline в P-01.
- **Kill criterion:** D-storage_logging_observability §5.11, kill criterion.
- **Negative controls:** D-storage_logging_observability §5.11, negative controls + limitation classes карточки.
- **Rollback:** D-storage_logging_observability §5.11, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S75], [S74], [S64], [S45], [S05], [S18], [S22], [S44].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-248` D-103/D-102 follow-up: SQLite WAL+FTS5 индекс памяти/архива; замеры и миграция из JSONL (по согласованию)

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `storage_logging_observability`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0048`.
- **Limitation classes:** `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-storage_logging_observability §5.11, principle.
- **First-principles hypothesis:** D-storage_logging_observability §5.11, hypothesis для объекта заголовка.
- **Primary metric:** D-storage_logging_observability §5.11, metric set; card baseline в P-01.
- **Kill criterion:** D-storage_logging_observability §5.11, kill criterion.
- **Negative controls:** D-storage_logging_observability §5.11, negative controls + limitation classes карточки.
- **Rollback:** D-storage_logging_observability §5.11, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S75], [S74], [S64], [S45], [S05], [S18], [S22], [S44].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-379` Board >1 MiB gate: archive/compact completed tasks with lossless lookup, keep history and tests; headroom for new tasks

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `storage_logging_observability`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `T-421`, `N-013`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `NOT_IMPLEMENTED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=11; kinds=file:11; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Archive lossless lookup не реализует restore и оставил unrelated red contract case.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-storage_logging_observability §5.11, principle.
- **First-principles hypothesis:** D-storage_logging_observability §5.11, hypothesis для объекта заголовка.
- **Primary metric:** D-storage_logging_observability §5.11, metric set; card baseline в P-01.
- **Kill criterion:** D-storage_logging_observability §5.11, kill criterion.
- **Negative controls:** D-storage_logging_observability §5.11, negative controls + limitation classes карточки.
- **Rollback:** D-storage_logging_observability §5.11, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S75], [S74], [S64], [S45], [S05], [S18], [S22], [S44].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

#### Домен `inference_performance_small_models`

##### `T-203` Runtime: vision/вложения, стриминг, тёплые ячейки, сессии/память, usage

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `inference_performance_small_models`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0003`.
- **Limitation classes:** `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-inference_performance_small_models §5.12, principle.
- **First-principles hypothesis:** D-inference_performance_small_models §5.12, hypothesis для объекта заголовка.
- **Primary metric:** D-inference_performance_small_models §5.12, metric set; card baseline в P-01.
- **Kill criterion:** D-inference_performance_small_models §5.12, kill criterion.
- **Negative controls:** D-inference_performance_small_models §5.12, negative controls + limitation classes карточки.
- **Rollback:** D-inference_performance_small_models §5.12, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S79], [S47], [S34], [S77], [S30], [S65], [S85], [S03].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-223` Тёплая комната + стриминг + короткий путь (D-56): persistent QEMU/hs-core без boot на ask, streaming провайдер→UI (TTFT), 1 LLM-вызов для простого чата, кэш/контекст; E-009/E-008

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `inference_performance_small_models`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0023`.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `PROVIDER_OR_HOST_VARIANCE`, `RED_OR_FAIL_PRESENT`, `SECURITY_BOUNDARY_UNVERIFIED`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-inference_performance_small_models §5.12, principle.
- **First-principles hypothesis:** D-inference_performance_small_models §5.12, hypothesis для объекта заголовка.
- **Primary metric:** D-inference_performance_small_models §5.12, metric set; card baseline в P-01.
- **Kill criterion:** D-inference_performance_small_models §5.12, kill criterion.
- **Negative controls:** D-inference_performance_small_models §5.12, negative controls + limitation classes карточки.
- **Rollback:** D-inference_performance_small_models §5.12, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S79], [S47], [S34], [S77], [S30], [S65], [S85], [S03].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-233` G2 optimality: prereg, baseline 084dc9c vs 6fad34e, story ×N, ≤4с, cache/usage

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `inference_performance_small_models`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** `N-007`. **Blocked by:** нет. **Open questions:** `Q-0033`.
- **Limitation classes:** `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-inference_performance_small_models §5.12, principle.
- **First-principles hypothesis:** D-inference_performance_small_models §5.12, hypothesis для объекта заголовка.
- **Primary metric:** D-inference_performance_small_models §5.12, metric set; card baseline в P-01.
- **Kill criterion:** D-inference_performance_small_models §5.12, kill criterion.
- **Negative controls:** D-inference_performance_small_models §5.12, negative controls + limitation classes карточки.
- **Rollback:** D-inference_performance_small_models §5.12, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S79], [S47], [S34], [S77], [S30], [S65], [S85], [S03].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-234` D-92/M30: streaming/TTFT backend - warm room T-223 done (T-112/113/114); остаток: stream events + short path

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `inference_performance_small_models`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0034`.
- **Limitation classes:** `OWNER_GATE_REQUIRED`, `SECURITY_BOUNDARY_UNVERIFIED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-inference_performance_small_models §5.12, principle.
- **First-principles hypothesis:** D-inference_performance_small_models §5.12, hypothesis для объекта заголовка.
- **Primary metric:** D-inference_performance_small_models §5.12, metric set; card baseline в P-01.
- **Kill criterion:** D-inference_performance_small_models §5.12, kill criterion.
- **Negative controls:** D-inference_performance_small_models §5.12, negative controls + limitation classes карточки.
- **Rollback:** D-inference_performance_small_models §5.12, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S79], [S47], [S34], [S77], [S30], [S65], [S85], [S03].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-243` D-96 P0: скорость - разобрать «привет»/3 tok/s/бесконечное ожидание; инструментировать end-to-end latency; исправить причину

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `inference_performance_small_models`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** `N-007`. **Blocked by:** нет. **Open questions:** `Q-0043`.
- **Limitation classes:** `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `PROVIDER_OR_HOST_VARIANCE`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-inference_performance_small_models §5.12, principle.
- **First-principles hypothesis:** D-inference_performance_small_models §5.12, hypothesis для объекта заголовка.
- **Primary metric:** D-inference_performance_small_models §5.12, metric set; card baseline в P-01.
- **Kill criterion:** D-inference_performance_small_models §5.12, kill criterion.
- **Negative controls:** D-inference_performance_small_models §5.12, negative controls + limitation classes карточки.
- **Rollback:** D-inference_performance_small_models §5.12, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S79], [S47], [S34], [S77], [S30], [S65], [S85], [S03].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

#### Домен `coordination_organization`

##### `T-146` D-92/M33 (future): Union/Charter layer - произвольные рекурсивные союзы ячеек-граждан (family, settlement, city, country, digital community); consent/authority, graph/multi-membership, conflict/forum; Domus не базовый тип

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `coordination_organization`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** `T-141`, `T-142`, `T-143`, `T-144`. **Blocked by:** `T-141`, `T-142`, `T-143`, `T-144`. **Open questions:** нет.
- **Limitation classes:** `OWNER_GATE_REQUIRED`, `PROVIDER_OR_HOST_VARIANCE`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-coordination_organization §5.13, principle.
- **First-principles hypothesis:** D-coordination_organization §5.13, hypothesis для объекта заголовка.
- **Primary metric:** D-coordination_organization §5.13, metric set; card baseline в P-01.
- **Kill criterion:** D-coordination_organization §5.13, kill criterion.
- **Negative controls:** D-coordination_organization §5.13, negative controls + limitation classes карточки.
- **Rollback:** D-coordination_organization §5.13, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S54], [S17], [S01], [S55], [S27], [S48], [S57], [S15], [S63].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-201` Ячейки-сабагенты: механика (создание, изоляция, связь)

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `coordination_organization`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0001`.
- **Limitation classes:** `LIVE_NOT_RUN`, `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-coordination_organization §5.13, principle.
- **First-principles hypothesis:** D-coordination_organization §5.13, hypothesis для объекта заголовка.
- **Primary metric:** D-coordination_organization §5.13, metric set; card baseline в P-01.
- **Kill criterion:** D-coordination_organization §5.13, kill criterion.
- **Negative controls:** D-coordination_organization §5.13, negative controls + limitation classes карточки.
- **Rollback:** D-coordination_organization §5.13, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S54], [S17], [S01], [S55], [S27], [S48], [S57], [S15], [S63].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-213` Будущее (после M8): объединение харнессов в одном чате - принципы Vibe Kanban/claude-squad/LibreChat/LobeHub/Open WebUI/big-AGI/sno-station; профили-адаптеры, task→ячейка, attach/background; E-029

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `coordination_organization`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0013`.
- **Limitation classes:** `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-coordination_organization §5.13, principle.
- **First-principles hypothesis:** D-coordination_organization §5.13, hypothesis для объекта заголовка.
- **Primary metric:** D-coordination_organization §5.13, metric set; card baseline в P-01.
- **Kill criterion:** D-coordination_organization §5.13, kill criterion.
- **Negative controls:** D-coordination_organization §5.13, negative controls + limitation classes карточки.
- **Rollback:** D-coordination_organization §5.13, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S54], [S17], [S01], [S55], [S27], [S48], [S57], [S15], [S63].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-215` Автокаталог/граф комнат, мостов и инструментов (будущее): манифест рантайма с подписью → host-каталог → авто-карта главного агента + UI; E-031

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `coordination_organization`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0015`.
- **Limitation classes:** `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-coordination_organization §5.13, principle.
- **First-principles hypothesis:** D-coordination_organization §5.13, hypothesis для объекта заголовка.
- **Primary metric:** D-coordination_organization §5.13, metric set; card baseline в P-01.
- **Kill criterion:** D-coordination_organization §5.13, kill criterion.
- **Negative controls:** D-coordination_organization §5.13, negative controls + limitation classes карточки.
- **Rollback:** D-coordination_organization §5.13, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S54], [S17], [S01], [S55], [S27], [S48], [S57], [S15], [S63].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-216` Бюджеты сабагентов (будущее): задача+бюджет (ходы/токены/время/стоимость), host-учёт/ledger, жёсткая остановка, видимость, инструменты budget.*/usage.*; E-032 (B)

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `coordination_organization`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0016`.
- **Limitation classes:** `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-coordination_organization §5.13, principle.
- **First-principles hypothesis:** D-coordination_organization §5.13, hypothesis для объекта заголовка.
- **Primary metric:** D-coordination_organization §5.13, metric set; card baseline в P-01.
- **Kill criterion:** D-coordination_organization §5.13, kill criterion.
- **Negative controls:** D-coordination_organization §5.13, negative controls + limitation classes карточки.
- **Rollback:** D-coordination_organization §5.13, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S54], [S17], [S01], [S55], [S27], [S48], [S57], [S15], [S63].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-217` Обучение главного бюджету (будущее): статистика ledger → budget.suggest/ZEBRA-lite, калибровка, success/cost; E-032 (C)

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `coordination_organization`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0017`.
- **Limitation classes:** `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-coordination_organization §5.13, principle.
- **First-principles hypothesis:** D-coordination_organization §5.13, hypothesis для объекта заголовка.
- **Primary metric:** D-coordination_organization §5.13, metric set; card baseline в P-01.
- **Kill criterion:** D-coordination_organization §5.13, kill criterion.
- **Negative controls:** D-coordination_organization §5.13, negative controls + limitation classes карточки.
- **Rollback:** D-coordination_organization §5.13, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S54], [S17], [S01], [S55], [S27], [S48], [S57], [S15], [S63].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-222` Хост-ядро/рабочая среда агентов (D-52; Herdr/Orca/BB): hernessd вне окна, статусы/инбокс, дерево агентов/отчёты, reconnect/restart; E-038

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `coordination_organization`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0022`.
- **Limitation classes:** `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-coordination_organization §5.13, principle.
- **First-principles hypothesis:** D-coordination_organization §5.13, hypothesis для объекта заголовка.
- **Primary metric:** D-coordination_organization §5.13, metric set; card baseline в P-01.
- **Kill criterion:** D-coordination_organization §5.13, kill criterion.
- **Negative controls:** D-coordination_organization §5.13, negative controls + limitation classes карточки.
- **Rollback:** D-coordination_organization §5.13, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S54], [S17], [S01], [S55], [S27], [S48], [S57], [S15], [S63].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-227` D-92/M31: cell forge - остаток после T-124/T-126: builder/создание ячейки, cell.create, verify→каталог/карта; read-only spec+sandbox уже есть

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `coordination_organization`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0027`.
- **Limitation classes:** `OWNER_GATE_REQUIRED`, `SECURITY_BOUNDARY_UNVERIFIED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-coordination_organization §5.13, principle.
- **First-principles hypothesis:** D-coordination_organization §5.13, hypothesis для объекта заголовка.
- **Primary metric:** D-coordination_organization §5.13, metric set; card baseline в P-01.
- **Kill criterion:** D-coordination_organization §5.13, kill criterion.
- **Negative controls:** D-coordination_organization §5.13, negative controls + limitation classes карточки.
- **Rollback:** D-coordination_organization §5.13, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S54], [S17], [S01], [S55], [S27], [S48], [S57], [S15], [S63].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-232` Оркестрация контура: lock, coverage, ops-status, goal-review, CI-preflight, чистка таймеров

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `coordination_organization`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0032`.
- **Limitation classes:** `CI_LIMITED`, `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-coordination_organization §5.13, principle.
- **First-principles hypothesis:** D-coordination_organization §5.13, hypothesis для объекта заголовка.
- **Primary metric:** D-coordination_organization §5.13, metric set; card baseline в P-01.
- **Kill criterion:** D-coordination_organization §5.13, kill criterion.
- **Negative controls:** D-coordination_organization §5.13, negative controls + limitation classes карточки.
- **Rollback:** D-coordination_organization §5.13, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S54], [S17], [S01], [S55], [S27], [S48], [S57], [S15], [S63].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-247` D-100: карта агента, генерируемая кодом - Guide/JSON, guide tool/CLI, GET /v1/guide, кнопка UI; авто-обновление tool/grant/cell; per-cell; prompt без файла

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `coordination_organization`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0047`.
- **Limitation classes:** `LIVE_NOT_RUN`, `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-coordination_organization §5.13, principle.
- **First-principles hypothesis:** D-coordination_organization §5.13, hypothesis для объекта заголовка.
- **Primary metric:** D-coordination_organization §5.13, metric set; card baseline в P-01.
- **Kill criterion:** D-coordination_organization §5.13, kill criterion.
- **Negative controls:** D-coordination_organization §5.13, negative controls + limitation classes карточки.
- **Rollback:** D-coordination_organization §5.13, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S54], [S17], [S01], [S55], [S27], [S48], [S57], [S15], [S63].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-361` Subtree assignment S1: one/two-click «Назначить агента» on goal/subgoal/task in tree, graph, list, inspector; scope includes subtree, conflict/pause/cancel, free-task count (D-144)

- **Origin, status, verdict:** current; claimed; не задан.
- **Domain and disposition:** `coordination_organization`; `CLAIMED_ACTIVE`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** нет.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Claim требует сверки с фактическим исполнителем и evidence во избежание дубля.
- **Agent assignment:** A-CLAIM.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-CLAIM.
- **First principle:** D-coordination_organization §5.13, principle.
- **First-principles hypothesis:** D-coordination_organization §5.13, hypothesis для объекта заголовка.
- **Primary metric:** D-coordination_organization §5.13, metric set; card baseline в P-01.
- **Kill criterion:** D-coordination_organization §5.13, kill criterion.
- **Negative controls:** D-coordination_organization §5.13, negative controls + limitation classes карточки.
- **Rollback:** D-coordination_organization §5.13, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S54], [S17], [S01], [S55], [S27], [S48], [S57], [S15], [S63].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-365` Interactive/background scheduler R0: explicit owner turn state, interruptible bounded slices (Agent Environment R0 Phase 3; D-149)

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `coordination_organization`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `T-367`, `T-421`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `NOT_IMPLEMENTED`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=8; kinds=file:6,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Shadow scheduler не wired, не persistent и не реализует fair aging.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-coordination_organization §5.13, principle.
- **First-principles hypothesis:** D-coordination_organization §5.13, hypothesis для объекта заголовка.
- **Primary metric:** D-coordination_organization §5.13, metric set; card baseline в P-01.
- **Kill criterion:** D-coordination_organization §5.13, kill criterion.
- **Negative controls:** D-coordination_organization §5.13, negative controls + limitation classes карточки.
- **Rollback:** D-coordination_organization §5.13, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S54], [S17], [S01], [S55], [S27], [S48], [S57], [S15], [S63].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-431` Executor subagents R0: permanent queue consumers

- **Origin, status, verdict:** current; done; PARTIAL.
- **Domain and disposition:** `coordination_organization`; `PARTIAL`.
- **Canonical IDs:** `N-001`, `N-010`, `N-014`, `T-361`, `T-416`, `T-421`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=8; kinds=command:1,file:5,report:1,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Permanent executors остаются PARTIAL; coordination overhead, recovery proof и owner activation не закрыты.
- **Agent assignment:** Оставить PARTIAL. Не запускать permanent executors до измерения coordination overhead, recovery proof и явного owner activation.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-coordination_organization §5.13, principle.
- **First-principles hypothesis:** D-coordination_organization §5.13, hypothesis для объекта заголовка.
- **Primary metric:** D-coordination_organization §5.13, metric set; card baseline в P-01.
- **Kill criterion:** D-coordination_organization §5.13, kill criterion.
- **Negative controls:** D-coordination_organization §5.13, negative controls + limitation classes карточки.
- **Rollback:** D-coordination_organization §5.13, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S54], [S17], [S01], [S55], [S27], [S48], [S57], [S15], [S63].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

#### Домен `research_evaluation`

##### `T-137` D-92: научный отбор технологий - матрица компонентов/языков, prereg-эксперименты, PoC и ADR; Python/Rust - только гипотезы

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `research_evaluation`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `T-245`, `T-250`, `T-251`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `NOT_IMPLEMENTED`, `OWNER_GATE_REQUIRED`, `SECURITY_BOUNDARY_UNVERIFIED`, `SMALL_SAMPLE_OR_VARIANCE`.
- **Evidence metadata:** records=11; kinds=command:3,file:8; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** WASM/WASI, native kernel и hardware profiles остались отдельными экспериментами.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-research_evaluation §5.14, principle.
- **First-principles hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Primary metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-206` Первые научные записи: E-019, E-001, E-009, E-013

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `research_evaluation`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0006`.
- **Limitation classes:** `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-research_evaluation §5.14, principle.
- **First-principles hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Primary metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-220` E2E-тестирование харнесса через /ask (лид, D-50): исторические вопросы владельца + функциональные/границы/память/забывание/повторы; банк/раннер/прогон; E-036

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `research_evaluation`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** `N-007`. **Blocked by:** нет. **Open questions:** `Q-0020`.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `PROVIDER_OR_HOST_VARIANCE`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-research_evaluation §5.14, principle.
- **First-principles hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Primary metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-228` Экономия и анти-зацикливание (D-64A): cache-first, бюджеты/стопы, детекторы повторов/застоя, останов+отчёт, эволюционные уроки/аудит; E-047

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `research_evaluation`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** `N-004`. **Blocked by:** нет. **Open questions:** `Q-0028`.
- **Limitation classes:** `OWNER_GATE_REQUIRED`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-research_evaluation §5.14, principle.
- **First-principles hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Primary metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-370` Inbox R2 conservation gate + planted-defect probe + metrics (inbox_check/gate_probe inbox profile)

- **Origin, status, verdict:** current; done; PARTIAL.
- **Domain and disposition:** `research_evaluation`; `PARTIAL`.
- **Canonical IDs:** `N-007`, `N-013`, `N-014`, `T-365`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `SECURITY_BOUNDARY_UNVERIFIED`.
- **Evidence metadata:** records=29; kinds=command:3,file:21,test:5; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Offline structural gate и shadow projection не доказывают semantic enforcement, runtime lease revocation или latency thresholds.
- **Agent assignment:** Сохранить PARTIAL. Собрать runtime telemetry baseline до thresholds; structural conservation и regex probes не выдавать за semantic enforcement или real lease revocation.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-research_evaluation §5.14, principle.
- **First-principles hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Primary metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-400` Research hypotheses G-1..G-7 prereg/measurement plan (proof-state, continuity, bounded slices, attention debt, two projections, unknown, coordination latency)

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `research_evaluation`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `N-007`, `N-013`, `N-014`, `T-370`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `RED_OR_FAIL_PRESENT`, `SMALL_SAMPLE_OR_VARIANCE`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=9; kinds=command:4,file:5; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** PASS относится к plan и baseline, не к fresh-executor outcomes. G experiments и independent source verification остаются NOT_RUN.
- **Agent assignment:** Не переписывать narrow PASS для plan/baseline. Выполнить fresh-executor G experiments только после N-007/N-013; внешние references проверять по opened primary sources.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-research_evaluation §5.14, principle.
- **First-principles hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Primary metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-410` P2 requirement↔invariant relevance + META-RATCHET current-state bytes gate; witness matrix/gate ecology research

- **Origin, status, verdict:** current; done; PARTIAL.
- **Domain and disposition:** `research_evaluation`; `PARTIAL`.
- **Canonical IDs:** `N-007`, `N-013`, `N-014`, `T-405`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=3; kinds=file:2,report:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Lexical relevance и четыре unit tests не доказывают semantic classifier или integrated current-state bytes gate в CI.
- **Agent assignment:** Сохранить PARTIAL. Заменить lexical relevance semantic held-out evaluation и wire current-state bytes baseline в CI; небольшой unit suite не доказывает gate ecology.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-research_evaluation §5.14, principle.
- **First-principles hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Primary metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-423` Stream/test oracle: malformed/unpaired stream cases around last_tool; canonical Rust fixture exact expected events

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `research_evaluation`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `N-003`, `N-013`, `N-014`, `T-397`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=4; kinds=file:1,report:1,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** PASS относится к test-only Rust fixtures. Python fixture и production projection не изменены, поэтому broader fix не заявляется.
- **Agent assignment:** Не переписывать narrow PASS. Сверить Python noncanonical fixture и production projection; test-only Rust fixtures не доказывают fix, если defect не воспроизведён.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-research_evaluation §5.14, principle.
- **First-principles hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Primary metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-430` Triad research contour R0 - auto loop for new tools: market/harness scan + science scan + first-principles experiments with prereg/negative controls, scoring and winner selection; starting tools search/web/file-write/coding

- **Origin, status, verdict:** current; done; PARTIAL.
- **Domain and disposition:** `research_evaluation`; `PARTIAL`.
- **Canonical IDs:** `N-007`, `N-013`, `N-014`, `T-220`, `T-400`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `PROVIDER_OR_HOST_VARIANCE`, `RED_OR_FAIL_PRESENT`, `SECURITY_BOUNDARY_UNVERIFIED`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=18; kinds=file:9,report:8,test:1; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Research contour остаётся PARTIAL; этот аудит не запускает новую triad работу и не считает plan результатом.
- **Agent assignment:** Оставить PARTIAL и не запускать новую triad работу. Подготовить только owner decision и prereg возможного продолжения после N-007 и N-013; текущий аудит включает T-430 только как источник планов.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-research_evaluation §5.14, principle.
- **First-principles hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Primary metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

#### Домен `truth_evidence`

##### `T-317` QF living-organism gates: E1/E2/E6/E3 cheap refutations with kill criteria

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `truth_evidence`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `N-013`, `N-014`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `NOT_IMPLEMENTED`, `OWNER_GATE_REQUIRED`, `PROVIDER_OR_HOST_VARIANCE`, `RED_OR_FAIL_PRESENT`, `SECURITY_BOUNDARY_UNVERIFIED`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=8; kinds=file:7,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** PASS подтверждает завершение prereg/gates, но фактический QF результат NO-GO/BLOCKED 0/4; T-318 остаётся blocked и требует явного owner re-entry. Обратная ссылка оставлена только в blocked_by у T-318, чтобы не создавать cyclic dependency.
- **Agent assignment:** Сохранить различие между завершёнными prereg/gates и фактическим QF результатом NO-GO/BLOCKED 0/4. Не считать QF пройденным и не разблокировать T-318 автоматически.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-truth_evidence §5.15, principle.
- **First-principles hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Primary metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-359` Two-contour principle D-141: agent_impact gate/checklist - machine contract for every feature, symmetric with ui_impact

- **Origin, status, verdict:** current; done; PARTIAL.
- **Domain and disposition:** `truth_evidence`; `PARTIAL`.
- **Canonical IDs:** `N-013`, `N-014`, `T-399`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `NOT_IMPLEMENTED`, `RED_OR_FAIL_PRESENT`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=4; kinds=command:1,file:1,report:1,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Только finish gate slice: claim/assign gating, policy checklist и naturalness exam остаются не реализованными.
- **Agent assignment:** Сохранить PARTIAL. Расширить agent_impact gate от finish к claim/assign, добавить versioned checklist и naturalness exam с negative controls; legacy/unknown не считать yes.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-truth_evidence §5.15, principle.
- **First-principles hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Primary metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-371` Inbox↔history ack bridge: triage decisions append taskhistory comment/link, T-355 ack gate forces next executor to account

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `truth_evidence`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `T-368`, `T-372`, `T-376`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=9; kinds=file:8,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Ack bridge backend-only, без auto daemon/UI flow и CI claim.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-truth_evidence §5.15, principle.
- **First-principles hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Primary metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-399` P2 goal_step declaration vs verified completion (H-026 only; H-027 settings honesty in T-387)

- **Origin, status, verdict:** current; done; PARTIAL.
- **Domain and disposition:** `truth_evidence`; `PARTIAL`.
- **Canonical IDs:** `N-013`, `N-014`, `T-424`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `NOT_IMPLEMENTED`, `RED_OR_FAIL_PRESENT`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=5; kinds=file:2,report:1,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Verified/display marker не wired к real acceptance records; dedicated pending status и live CUA остаются открытыми.
- **Agent assignment:** Сохранить PARTIAL. Связать verified_complete с real acceptance records и dedicated pending status; agent-declared marker никогда не должен наследовать verified done.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-truth_evidence §5.15, principle.
- **First-principles hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Primary metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-417` Task protocol reject-path integrity: finish/submit rollback all fields, from_dict strict null/types, rejected visible/requeue, ui_impact unknown blocked

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `truth_evidence`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `T-416`, `T-421`, `N-013`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=9; kinds=file:8,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Legacy finish compatibility, requeue audit и acceptance oracle integration остаются.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-truth_evidence §5.15, principle.
- **First-principles hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Primary metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-422` Automation truth: lead_cycle E2E selection by content/run identity/verdict/freshness; Check ok/info/warn/unknown/not_run; overall not OK if deployed UI unverified

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `truth_evidence`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `N-009`, `N-013`, `N-014`, `T-421`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `RED_OR_FAIL_PRESENT`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=6; kinds=file:3,report:1,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Narrow PASS сохранён для automation-only lead_cycle slice. Actual release channel, deployed root и artifact custody не verified.
- **Agent assignment:** Не переписывать narrow PASS. Verify actual release channel/artifact и deployed root; local lead_cycle probe не закрывает release custody.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-truth_evidence §5.15, principle.
- **First-principles hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Primary metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-424` Evidence truth R1: proof states + validate content hashes, append-only supersedes old results, verification_record digest, verify_claims/journal SKIP/UNKNOWN nonzero, portable refs, T-338 result

- **Origin, status, verdict:** current; done; PARTIAL.
- **Domain and disposition:** `truth_evidence`; `PARTIAL`.
- **Canonical IDs:** `N-013`, `N-014`, `T-422`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `INDEPENDENT_REVIEW_MISSING`, `LIVE_NOT_RUN`, `RED_OR_FAIL_PRESENT`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=10; kinds=command:2,file:5,report:1,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Additive inspection имеет disclosed v2 regression; independent proof, supersedes integration и legacy migration не приняты.
- **Agent assignment:** Сохранить PARTIAL и disclosed v2 regression. Исправить v1/v2 compatibility до acceptance, затем independent proof/supersedes integration и legacy refs migration; никакого mass rewrite history.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-truth_evidence §5.15, principle.
- **First-principles hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Primary metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-434` Protocol, dispatch и evidence invariants: residual slices

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `truth_evidence`; `VERDICT_SCOPE_CONTRADICTION_REVIEW`.
- **Canonical IDs:** `N-014`, `N-013`, `T-424`, `T-421`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LOCAL_OR_TEMP_ONLY`, `NOT_IMPLEMENTED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=2; kinds=file:1,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Done/PASS противоположен собственному limitations: выполнен только slice 1/4, остальные P1 invariants NOT implemented и прямо оставлены открытыми. Full parent acceptance не доказан.
- **Agent assignment:** Не переписывать исторический PASS. Построить clause ledger для всех P1/P2 invariants и создать отдельные residual slices с prereg, negative controls и independent acceptance. Parent full scope остаётся не принятым, пока есть unaccepted mandatory clause.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** Каждый residual slice требует свой prereg и independent acceptance; parent reopen или verdict migration только через owner decision.
- **First principle:** D-truth_evidence §5.15, principle.
- **First-principles hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Primary metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

#### Домен `governance_planning`

##### `T-229` Глобальная цель G0 и периодический пересмотр (D-64B): версионируемая goal card, таймер/цепочка/события/адаптация, главный + sub-1 read-only, аудит/уроки; E-048

- **Origin, status, verdict:** current; blocked; не задан.
- **Domain and disposition:** `governance_planning`; `BLOCKED_OWNER_OR_DEPENDENCY`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** `Q-0029`.
- **Limitation classes:** `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Blocked запись требует разбора зависимостей или owner answer, а не автоматического dispatch.
- **Agent assignment:** A-BLOCKED.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-BLOCKED.
- **First principle:** D-governance_planning §5.16, principle.
- **First-principles hypothesis:** D-governance_planning §5.16, hypothesis для объекта заголовка.
- **Primary metric:** D-governance_planning §5.16, metric set; card baseline в P-01.
- **Kill criterion:** D-governance_planning §5.16, kill criterion.
- **Negative controls:** D-governance_planning §5.16, negative controls + limitation classes карточки.
- **Rollback:** D-governance_planning §5.16, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S15], [S22], [S86], [S63], [S23], [S14], [S56].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-408` P1 instruments inventory/apoptosis: bin/INVENTORY.md, caught_by, D-114 rent; parts CI/secrets check and flaky quarantine

- **Origin, status, verdict:** current; done; PARTIAL.
- **Domain and disposition:** `governance_planning`; `PARTIAL`.
- **Canonical IDs:** `N-010`, `N-014`, `T-398`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `NOT_IMPLEMENTED`, `SECURITY_BOUNDARY_UNVERIFIED`.
- **Evidence metadata:** records=4; kinds=file:2,report:1,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Text-scan inventory не равен call-graph coverage; parts CI, secrets, flaky quarantine и apoptosis не реализованы.
- **Agent assignment:** Сохранить PARTIAL. Заменить text-scan caught_by call-graph/coverage evidence и отдельно prereg parts CI, secrets и flaky quarantine; automatic apoptosis остаётся owner-gated.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-governance_planning §5.16, principle.
- **First-principles hypothesis:** D-governance_planning §5.16, hypothesis для объекта заголовка.
- **Primary metric:** D-governance_planning §5.16, metric set; card baseline в P-01.
- **Kill criterion:** D-governance_planning §5.16, kill criterion.
- **Negative controls:** D-governance_planning §5.16, negative controls + limitation classes карточки.
- **Rollback:** D-governance_planning §5.16, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S15], [S22], [S86], [S63], [S23], [S14], [S56].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-411` Continuous: настраиваемый предел последовательных отказов

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `governance_planning`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `T-382`, `T-377`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `RED_OR_FAIL_PRESENT`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=14; kinds=file:13,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Live CUA после deploy не выполнен.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-governance_planning §5.16, principle.
- **First-principles hypothesis:** D-governance_planning §5.16, hypothesis для объекта заголовка.
- **Primary metric:** D-governance_planning §5.16, metric set; card baseline в P-01.
- **Kill criterion:** D-governance_planning §5.16, kill criterion.
- **Negative controls:** D-governance_planning §5.16, negative controls + limitation classes карточки.
- **Rollback:** D-governance_planning §5.16, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S15], [S22], [S86], [S63], [S23], [S14], [S56].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-421` Governance/lifecycle automation: enforce 1MiB board save gate, hs.py cmd_live nonzero on flail/budget, WIP counts include submitted/verified/needs_revision, fairness/aging eligibility, question lifecycle/block reasons, rejected resubmit

- **Origin, status, verdict:** current; claimed; не задан.
- **Domain and disposition:** `governance_planning`; `CLAIMED_ACTIVE`.
- **Canonical IDs:** нет. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** нет.
- **Evidence metadata:** records=0; kinds=-; CI=0; digest=0; independent_rerun=0.
- **Why this disposition:** Claim требует сверки с фактическим исполнителем и evidence во избежание дубля.
- **Agent assignment:** A-CLAIM.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-CLAIM.
- **First principle:** D-governance_planning §5.16, principle.
- **First-principles hypothesis:** D-governance_planning §5.16, hypothesis для объекта заголовка.
- **Primary metric:** D-governance_planning §5.16, metric set; card baseline в P-01.
- **Kill criterion:** D-governance_planning §5.16, kill criterion.
- **Negative controls:** D-governance_planning §5.16, negative controls + limitation classes карточки.
- **Rollback:** D-governance_planning §5.16, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S15], [S22], [S86], [S63], [S23], [S14], [S56].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-426` External-audit auto-intake: watcher for docs/external-audits + lead wake rule (read, triage, no dropped claim)

- **Origin, status, verdict:** current; done; PASS.
- **Domain and disposition:** `governance_planning`; `FOLLOW_UP_REQUIRED`.
- **Canonical IDs:** `T-422`, `T-431`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=7; kinds=file:7; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Watcher зависит от periodic lead wake и не является automatic LLM processing.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-governance_planning §5.16, principle.
- **First-principles hypothesis:** D-governance_planning §5.16, hypothesis для объекта заголовка.
- **Primary metric:** D-governance_planning §5.16, metric set; card baseline в P-01.
- **Kill criterion:** D-governance_planning §5.16, kill criterion.
- **Negative controls:** D-governance_planning §5.16, negative controls + limitation classes карточки.
- **Rollback:** D-governance_planning §5.16, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S15], [S22], [S86], [S63], [S23], [S14], [S56].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

### 7.2. Исторические follow-up и PARTIAL cards

#### Домен `sandbox_security_identity`

##### `T-111` D-92/task-42 slice: owner-gated включение UI-модулей (по умолчанию выкл; enable/disable + аудит)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `sandbox_security_identity`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-226`, `T-419`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=5; kinds=command:2,file:3; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Человеческое нажатие не равно cryptographic authorization.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-sandbox_security_identity §5.1, principle.
- **First-principles hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Primary metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-116` D-92/task-42 security: обязательный digest UI-модуля (sha256 канонического манифеста без digest)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `sandbox_security_identity`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-419`, `N-002`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=6; kinds=command:2,file:4; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Digest не является подписью; нужны custody, rotation и canonicalization corpus.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-sandbox_security_identity §5.1, principle.
- **First-principles hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Primary metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-118` D-83/task-59 slice: owner-auth primitive - PBKDF2-хеш пароля владельца в ui-home (setup/verify/status; no plaintext)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `sandbox_security_identity`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-002`, `T-419`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `NOT_IMPLEMENTED`, `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=7; kinds=command:2,file:5; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Локальный password primitive не закрывает hardware custody и destructive integration.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-sandbox_security_identity §5.1, principle.
- **First-principles hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Primary metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-121` D-83/task-59: owner-auth-gated safe-mode --off - выключение safe-mode только с паролем владельца

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `sandbox_security_identity`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-001`, `N-002`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=6; kinds=command:2,file:4; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Safe-mode off требует production threat model и protected auth state.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-sandbox_security_identity §5.1, principle.
- **First-principles hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Primary metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-123` D-83/task-59: owner-auth-gated disable-extension - выключить UI-модуль из enabled-списка, LKG+аудит, манифест не удалять

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `sandbox_security_identity`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-001`, `T-226`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=5; kinds=command:1,file:4; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Disable extension не закрывает rollback и watchdog.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-sandbox_security_identity §5.1, principle.
- **First-principles hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Primary metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-124` D-92/task-43 slice 1: cell forge spec/owner-approval registry - strict capability manifest (read-only tools), propose/approve/revoke, audit; без исполнения

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `sandbox_security_identity`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-227`, `T-224`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=6; kinds=command:2,file:4; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Manifest registry не равен runtime capability enforcement.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-sandbox_security_identity §5.1, principle.
- **First-principles hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Primary metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-126` D-92/task-43 slice 2: sandbox-исполнение одобренной read-only ячейки - capabilities enforcement, timeout/budget, audit; без UI/сети/записи

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `sandbox_security_identity`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-227`, `N-005`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LOCAL_OR_TEMP_ONLY`, `SECURITY_BOUNDARY_UNVERIFIED`.
- **Evidence metadata:** records=10; kinds=command:3,file:7; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Python audit hook не является OS sandbox.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-sandbox_security_identity §5.1, principle.
- **First-principles hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Primary metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-313` P0 full enforcement coverage for active read/list/search - classification + exceed tests

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `sandbox_security_identity`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-414`, `T-419`, `T-396`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=16; kinds=file:15,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Enforcement coverage gaps требуют owner decision и runtime tests.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-sandbox_security_identity §5.1, principle.
- **First-principles hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Primary metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-319` P0 enforcement remediation after T-313: reconcile active read/list/search cards vs runtime + missing exceed tests

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `sandbox_security_identity`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-414`, `T-419`, `T-396`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=17; kinds=file:16,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Card truth edits были reverted; gaps требуют owner decision/waiver.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-sandbox_security_identity §5.1, principle.
- **First-principles hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Primary metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-348` F-AUD-1 P1: verify and close seccomp AF_PACKET/other-family bypass - allowlist patch + guest negative controls

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `sandbox_security_identity`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-005`, `T-242`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `RED_OR_FAIL_PRESENT`, `SECURITY_BOUNDARY_UNVERIFIED`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=47; kinds=file:46,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Socket allowlist slice не покрывает уже открытые descriptors и весь sandbox.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-sandbox_security_identity §5.1, principle.
- **First-principles hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Primary metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-349` F-AUD-2 P1: Landlock ruleset actually applied OR honest boundary docs; no false implication (openat2+seccomp)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `sandbox_security_identity`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-401`, `N-005`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `RED_OR_FAIL_PRESENT`, `SECURITY_BOUNDARY_UNVERIFIED`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=12; kinds=file:11,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Landlock availability probe не равен applied ruleset.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-sandbox_security_identity §5.1, principle.
- **First-principles hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Primary metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

#### Домен `coding_workbench`

##### `T-311` Safe temp runner для read-only baseline

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `coding_workbench`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-007`, `T-400`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `SMALL_SAMPLE_OR_VARIANCE`.
- **Evidence metadata:** records=29; kinds=file:28,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Малый baseline имеет UNJUDGED owner acceptance и infrastructure failure.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-coding_workbench §5.2, principle.
- **First-principles hypothesis:** D-coding_workbench §5.2, hypothesis для объекта заголовка.
- **Primary metric:** D-coding_workbench §5.2, metric set; card baseline в P-01.
- **Kill criterion:** D-coding_workbench §5.2, kill criterion.
- **Negative controls:** D-coding_workbench §5.2, negative controls + limitation classes карточки.
- **Rollback:** D-coding_workbench §5.2, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S27], [S28], [S40], [S33], [S43], [S51], [S52], [S37].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

#### Домен `web_browser_network`

##### `T-306` Audit 2 P0 security prereg: N-01 DNS pin/K-03, N-02 per-run net session, N-03 browser cookie copy removal, N-04 unify webfetch/net

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `web_browser_network`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-395`, `T-429`, `T-419`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=10; kinds=file:9,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Security предрегистрация не равен implementation и live network validation.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-web_browser_network §5.3, principle.
- **First-principles hypothesis:** D-web_browser_network §5.3, hypothesis для объекта заголовка.
- **Primary metric:** D-web_browser_network §5.3, metric set; card baseline в P-01.
- **Kill criterion:** D-web_browser_network §5.3, kill criterion.
- **Negative controls:** D-web_browser_network §5.3, negative controls + limitation classes карточки.
- **Rollback:** D-web_browser_network §5.3, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S29], [S41], [S53], [S32], [S24], [S49], [S82].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-312` P0 Model Egress / Data Disclosure Policy - design/prereg (project→LLM provider)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `web_browser_network`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-008`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `NOT_IMPLEMENTED`, `OWNER_GATE_REQUIRED`, `PROVIDER_OR_HOST_VARIANCE`, `RED_OR_FAIL_PRESENT`, `SECURITY_BOUNDARY_UNVERIFIED`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=6; kinds=file:5,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Egress policy существует как design/предрегистрация, не full gateway.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-web_browser_network §5.3, principle.
- **First-principles hypothesis:** D-web_browser_network §5.3, hypothesis для объекта заголовка.
- **Primary metric:** D-web_browser_network §5.3, metric set; card baseline в P-01.
- **Kill criterion:** D-web_browser_network §5.3, kill criterion.
- **Negative controls:** D-web_browser_network §5.3, negative controls + limitation classes карточки.
- **Rollback:** D-web_browser_network §5.3, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S29], [S41], [S53], [S32], [S24], [S49], [S82].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

#### Домен `ui_hci_accessibility`

##### `T-109` D-92/task-42 slice: декларативные UI-модули (JSON prompt-actions), панель «Модули», hot-reload без рестарта

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-226`, `T-240`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=6; kinds=command:2,file:4; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Декларативные prompt buttons не реализуют WASM, слоты или ui.edit.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-128` D-92/task-75: проектная структура UI - только главные вкладки, сабагенты в отдельной панели, задачи по главному/проекту, авто-разбор в рамках проекта

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-201`, `T-419`. **Blocked by:** `T-127`. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `NOT_IMPLEMENTED`, `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=10; kinds=command:3,file:6,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Self-spawn runtime tool и cross-project live path не реализованы этим UI slice.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-135` D-92/UI: компактные закрываемые вкладки проектов + профессиональная иерархия левой панели (сабагенты/задачи)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-382`, `T-394`. **Blocked by:** `T-134`. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`.
- **Evidence metadata:** records=13; kinds=command:3,file:9,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Cross-file archive operation не транзакционна и live clicks не полностью проверены.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-168` UI first slice after T-166: typography + keyboard/focus accessibility (no active deploy)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-377`, `T-378`. **Blocked by:** `T-163`, `T-166`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `PROVIDER_OR_HOST_VARIANCE`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=21; kinds=command:3,file:16,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Типографика и keyboard slice не равны полному WCAG audit.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-170` UI a11y follow-up after T-168: 115/150, accessible names/contrast/focus order checks

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-377`, `T-378`. **Blocked by:** `T-168`. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `PROVIDER_OR_HOST_VARIANCE`, `RED_OR_FAIL_PRESENT`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=19; kinds=command:3,file:14,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Screen-reader, все поверхности и реальный OS input не проверены.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-176` UI a11y: focus-trap overlay подсказки + возврат фокуса (после T-170 P2)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-377`, `T-378`. **Blocked by:** `T-170`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `PROVIDER_OR_HOST_VARIANCE`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=18; kinds=command:3,file:13,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Focus trap проверен synthetic keyboard only, pointer и screen reader вне evidence.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-181` Post-deploy G3 visual smoke: активное окно/чат GUI 8048 (d9d486e)

- **Origin, status, verdict:** archive; done; PARTIAL.
- **Domain and disposition:** `ui_hci_accessibility`; `PARTIAL_HISTORICAL`.
- **Canonical IDs:** `T-374`, `T-377`. **Blocked by:** `T-179`, `T-177`. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `RED_OR_FAIL_PRESENT`, `UNKNOWN_REMAINS`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=10; kinds=file:10; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** PARTIAL сохранён; более поздние записи не стирают историческое ограничение.
- **Agent assignment:** A-PARTIAL.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-299` Daily UI visual audit after latest UI changes: capture fresh temp-home screenshot set (no /ask/active)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-374`, `T-377`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `NOT_IMPLEMENTED`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `UNKNOWN_REMAINS`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=8; kinds=file:8; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Visual audit оставил открытые и unconfirmed findings.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-300` BUG-027 P2: fix plus-menu clipped below viewport at 1280x720 (VF-299-1), new screenshots/tests

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-374`, `T-377`. **Blocked by:** `T-299`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `RED_OR_FAIL_PRESENT`, `UNKNOWN_REMAINS`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=9; kinds=file:8,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Один menu fix не закрыл остальные visual findings.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-320` D-123 UI reframe: owner↔agent-mediator coordination surface - first concept/prototype for owner feedback

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-383`, `T-376`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=8; kinds=file:7,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Static coordination concept не реализован в продуктовом UI.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-321` D-124 UI v2: owner tasks ↔ agent results ↔ goal movement - simplified screens + simple questions

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-383`, `T-376`, `T-386`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=9; kinds=file:8,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Static v2 screens не содержат persisted decisions или acceptance write path.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-322` UI variant boards для owner selection

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-383`, `T-384`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=10; kinds=file:9,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Variant boards требуют owner selection и последующей реализации.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-323` D-126 UI v3: dense 100-task list, short result summary with collapsed details, one-click/batch decision queue

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-383`, `T-386`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=8; kinds=file:7,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Dense static v3 не реализует real decision queue и batch write path.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-324` Auto UI-variant proposals с owner choice и feedback

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-359`, `T-386`, `T-400`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `UNKNOWN_REMAINS`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=8; kinds=file:7,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Auto UI-variant proposal остаётся design с baseline NOT_RUN.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-326` D-128 implementation R0: accepted v3 UI baseline → first bounded slice in herness-ui-rs (dense tasks/short result/decision queue)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-009`, `T-383`, `T-386`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `NOT_IMPLEMENTED`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=9; kinds=file:8,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Local UI slice не pushed, remote CI не run, decision contract absent.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-327` D-129 self-test actual UI: deploy T-326 slice under active-guard, CUA screenshot, evaluate and iterate

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-009`, `T-377`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`.
- **Evidence metadata:** records=3; kinds=report:3; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** CUA interaction не подтверждена.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-328` D-130 Pilot A: owner-A test tasks ↔ agent-mediator; let the interface emerge from real work

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-007`, `T-376`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=3; kinds=report:3; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Role-play через room-ui не равен actual product pilot.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-329` D-130 follow-up: read-only «Результат» by clicking a task - short answer + collapsed details/evidence on existing TaskResult

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-009`, `T-376`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `NOT_IMPLEMENTED`, `RED_OR_FAIL_PRESENT`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=8; kinds=file:7,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Read-only result slice local-only и без structured citations/decisions.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-330` D-130 pilot task 2: one owner decision card on T-319 → Decision contract R0 (design only)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-418`, `T-386`, `T-419`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `NOT_IMPLEMENTED`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=8; kinds=file:7,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Decision contract R0 design-only и требует persisted owner-only write path.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-331` BUG T-329 live: row click does not open result (labels likely intercept pointer) - fix + tests

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-009`, `T-377`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `RED_OR_FAIL_PRESENT`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=9; kinds=file:8,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Local click fix требует live CUA и remote CI.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-332` D-129 UX polish: explicit «Мои задачи» entry + scrollable result details/evidence

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-009`, `T-377`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `RED_OR_FAIL_PRESENT`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=11; kinds=file:10,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Local UI polish требует live verification и release custody.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-337` D-131: Goal map UI directions - living tree, owner+agent edits, formulation revisions (design only)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-356`, `T-376`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `NOT_IMPLEMENTED`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=10; kinds=file:9,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Goal-map directions static; persisted store и write rights требуют отдельного contract.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-339` D-131 R1: goal map in herness-ui - real persisted tree + owner edit/revisions + agent-visible contract

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-009`, `T-376`, `T-424`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=15; kinds=file:14,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Goal Map R1 local-only и имеет limited editing/evidence/linking scope.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-342` D-137 Goal Map R2: clear hierarchy rails in tree + second view «Карта связей» (hierarchical node-link map, same goalmap data, shared inspector)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-374`, `T-377`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`.
- **Evidence metadata:** records=24; kinds=file:23,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Map read-only и live verification ограничена одним размером.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-343` D-77 daily visual audit 18.12: fresh temp-home screenshot set after T-340/T-342 (1280x720, 1536x864, narrow; changed Goal Map tabs + Inbox + core states)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-374`, `T-381`, `T-384`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `RED_OR_FAIL_PRESENT`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=16; kinds=file:15,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Visual audit оставил несколько open findings и непокрытые interactions.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-344` VF-343-1 P3 fix: narrow 900x700 Goal Map «Карта связей» hint clipped by toolbar - shorten/wrap/hide hint at narrow, new screenshot/regression

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-374`, `T-381`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=16; kinds=file:15,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Только один narrow hint fix закрыт.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-345` D-138 Goal Map R3: third tab «Очередь» + taskqueue.json + queue badges/spinner/waiting-owner/task summaries on tree and graph; drag/↑↓ reorder

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-361`, `T-374`, `T-421`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=28; kinds=file:27,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Live pointer reorder не подтверждён; worker launch отсутствует.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-354` Comments: убрать in-app voice-dictation toggle и hint

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-009`, `T-377`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=18; kinds=file:17,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Local UI commit требует live CUA и release custody.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-355` Goal/task history + quick comments with read/unread receipts in the same inspector (D-142)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-364`, `T-366`, `T-376`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=32; kinds=file:31,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Unified history имеет migration/concurrency и live verification границы.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-385` UI destructive actions: confirmation, archive, undo и save-error

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `ui_hci_accessibility`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-382`, `T-393`, `T-394`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=17; kinds=file:17; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Schedule archive/undo не persistent across restart, live destructive path не проверен.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-ui_hci_accessibility §5.4, principle.
- **First-principles hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Primary metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

#### Домен `release_supply_chain_provenance`

##### `T-178` Post-deploy P0: CI/root deep + rough-10/G2 validation

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `release_supply_chain_provenance`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-243`, `T-233`. **Blocked by:** `T-177`, `T-175`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `PROVIDER_OR_HOST_VARIANCE`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=14; kinds=command:1,file:10,test:3; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Функциональный rough suite не закрыл latency target.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-release_supply_chain_provenance §5.5, principle.
- **First-principles hypothesis:** D-release_supply_chain_provenance §5.5, hypothesis для объекта заголовка.
- **Primary metric:** D-release_supply_chain_provenance §5.5, metric set; card baseline в P-01.
- **Kill criterion:** D-release_supply_chain_provenance §5.5, kill criterion.
- **Negative controls:** D-release_supply_chain_provenance §5.5, negative controls + limitation classes карточки.
- **Rollback:** D-release_supply_chain_provenance §5.5, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S72], [S21], [S60], [S25], [S58], [S44], [S70], [S08].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-186` T-185 follow-up: CI 8721e18/162eca2 + rough-10 on current runtime (M1 overall)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `release_supply_chain_provenance`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-243`, `T-220`. **Blocked by:** `T-185`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `PROVIDER_OR_HOST_VARIANCE`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=13; kinds=command:3,file:8,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Rough run содержал functional FAIL и не закрыл M1.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-release_supply_chain_provenance §5.5, principle.
- **First-principles hypothesis:** D-release_supply_chain_provenance §5.5, hypothesis для объекта заголовка.
- **Primary metric:** D-release_supply_chain_provenance §5.5, metric set; card baseline в P-01.
- **Kill criterion:** D-release_supply_chain_provenance §5.5, kill criterion.
- **Negative controls:** D-release_supply_chain_provenance §5.5, negative controls + limitation classes карточки.
- **Rollback:** D-release_supply_chain_provenance §5.5, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S72], [S21], [S60], [S25], [S58], [S44], [S70], [S08].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-190` T-189 follow-up: CI a3dfd57/c2e1f54 + rough-10 current for M1 overall

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `release_supply_chain_provenance`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-243`, `T-233`. **Blocked by:** `T-189`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `PROVIDER_OR_HOST_VARIANCE`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=12; kinds=command:2,file:8,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Host-wide load и ambient variance оставили OPT open.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-release_supply_chain_provenance §5.5, principle.
- **First-principles hypothesis:** D-release_supply_chain_provenance §5.5, hypothesis для объекта заголовка.
- **Primary metric:** D-release_supply_chain_provenance §5.5, metric set; card baseline в P-01.
- **Kill criterion:** D-release_supply_chain_provenance §5.5, kill criterion.
- **Negative controls:** D-release_supply_chain_provenance §5.5, negative controls + limitation classes карточки.
- **Rollback:** D-release_supply_chain_provenance §5.5, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S72], [S21], [S60], [S25], [S58], [S44], [S70], [S08].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-272` Release automation: explicit STATUS tag families and CI-SHA validation with fixtures

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `release_supply_chain_provenance`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-236`, `T-425`. **Blocked by:** `T-266`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `INDEPENDENT_REVIEW_MISSING`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=10; kinds=file:8,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Offline release fixtures не равны live STATUS update и publish verification.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-release_supply_chain_provenance §5.5, principle.
- **First-principles hypothesis:** D-release_supply_chain_provenance §5.5, hypothesis для объекта заголовка.
- **Primary metric:** D-release_supply_chain_provenance §5.5, metric set; card baseline в P-01.
- **Kill criterion:** D-release_supply_chain_provenance §5.5, kill criterion.
- **Negative controls:** D-release_supply_chain_provenance §5.5, negative controls + limitation classes карточки.
- **Rollback:** D-release_supply_chain_provenance §5.5, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S72], [S21], [S60], [S25], [S58], [S44], [S70], [S08].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-298` Release candidate dry-run: build v0.2.2 full bundle with runtime d3220c8c + UI ui-v0.2.6 (no publish)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `release_supply_chain_provenance`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-236`, `T-425`. **Blocked by:** `T-296`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `PROVIDER_OR_HOST_VARIANCE`, `RED_OR_FAIL_PRESENT`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=18; kinds=file:16,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Release candidate dry-run не публиковался и public installer не verified.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-release_supply_chain_provenance §5.5, principle.
- **First-principles hypothesis:** D-release_supply_chain_provenance §5.5, hypothesis для объекта заголовка.
- **Primary metric:** D-release_supply_chain_provenance §5.5, metric set; card baseline в P-01.
- **Kill criterion:** D-release_supply_chain_provenance §5.5, kill criterion.
- **Negative controls:** D-release_supply_chain_provenance §5.5, negative controls + limitation classes карточки.
- **Rollback:** D-release_supply_chain_provenance §5.5, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S72], [S21], [S60], [S25], [S58], [S44], [S70], [S08].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

#### Домен `time_transparency_identity`

##### `T-309` P0 evidence root: host-anchored journal + pre/post evidence - prereg design (no implementation)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `time_transparency_identity`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-002`, `T-402`, `T-424`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=10; kinds=file:9,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Host anchor design требует separate implementation и owner custody decisions.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-time_transparency_identity §5.6, principle.
- **First-principles hypothesis:** D-time_transparency_identity §5.6, hypothesis для объекта заголовка.
- **Primary metric:** D-time_transparency_identity §5.6, metric set; card baseline в P-01.
- **Kill criterion:** D-time_transparency_identity §5.6, kill criterion.
- **Negative controls:** D-time_transparency_identity §5.6, negative controls + limitation classes карточки.
- **Rollback:** D-time_transparency_identity §5.6, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S62], [S61], [S21], [S44], [S69], [S70], [S59].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-338` D-132: non-currency blockchain audit R0 - 3 external models + literature; what (if anything) to test

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `time_transparency_identity`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-424`, `N-002`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `INDEPENDENT_REVIEW_MISSING`, `NOT_IMPLEMENTED`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=3; kinds=file:1,report:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** External model opinions не являются независимым audit; public chain deferred.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-time_transparency_identity §5.6, principle.
- **First-principles hypothesis:** D-time_transparency_identity §5.6, hypothesis для объекта заголовка.
- **Primary metric:** D-time_transparency_identity §5.6, metric set; card baseline в P-01.
- **Kill criterion:** D-time_transparency_identity §5.6, kill criterion.
- **Negative controls:** D-time_transparency_identity §5.6, negative controls + limitation classes карточки.
- **Rollback:** D-time_transparency_identity §5.6, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S62], [S61], [S21], [S44], [S69], [S70], [S59].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

#### Домен `formal_verification_policy`

##### `T-310` OrgKernel R0 minimal contract (docs-only): Cell/Run/Workspace/Operation/Artifact/Capability + materialized state

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `formal_verification_policy`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-398`, `T-410`, `T-224`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `NOT_IMPLEMENTED`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `SMALL_SAMPLE_OR_VARIANCE`, `UNKNOWN_REMAINS`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=7; kinds=file:6,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** OrgKernel R0 docs-only, runtime entities и authority не реализованы.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-formal_verification_policy §5.7, principle.
- **First-principles hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Primary metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-325` D-121 C1 P0: Rust↔Lean policy differential vector corpus with planted divergence tests

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `formal_verification_policy`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-405`, `T-424`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LOCAL_OR_TEMP_ONLY`, `RED_OR_FAIL_PRESENT`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=22; kinds=file:21,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Actual Lean differential NOT_RUN; stub oracle не заменяет toolchain.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-formal_verification_policy §5.7, principle.
- **First-principles hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Primary metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

#### Домен `durable_state_recovery`

##### `T-105` D-83/task-59 slice: read-only rescue CLI - status/logs/export-diagnostics/list-lkg; destructive owner-gated stubs

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `durable_state_recovery`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-001`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `INDEPENDENT_REVIEW_MISSING`, `NOT_IMPLEMENTED`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `SECURITY_BOUNDARY_UNVERIFIED`.
- **Evidence metadata:** records=8; kinds=command:4,file:4; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Read-only rescue не закрывает production launcher и owner-gated recovery.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-durable_state_recovery §5.8, principle.
- **First-principles hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Primary metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-106` D-83/task-59 slice: LKG-фолбэк UI state (state.json.lkg) при повреждении state

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `durable_state_recovery`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-001`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=3; kinds=command:2,file:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** LKG для UI state не закрывает root, modules и cross-store recovery.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-durable_state_recovery §5.8, principle.
- **First-principles hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Primary metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-107` D-83: rescue status видит UI state/LKG (read-only) - состояние и fallback-файл без секретов

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `durable_state_recovery`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-001`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=6; kinds=command:2,file:4; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Диагностика LKG не равна проверенному restore.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-durable_state_recovery §5.8, principle.
- **First-principles hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Primary metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-108` D-83/task-59 slice: LKG-образ root - acc.img.lkg перед заменой; rescue видит его

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `durable_state_recovery`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-001`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `NOT_IMPLEMENTED`, `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=9; kinds=command:4,file:5; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Один предыдущий образ не доказывает version chain и safe restore.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-durable_state_recovery §5.8, principle.
- **First-principles hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Primary metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-115` D-92/task-42 safety: LKG enabled-состояния UI-модулей - битый enabled.json откатывается на .lkg

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `durable_state_recovery`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-001`, `T-226`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=4; kinds=command:2,file:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** LKG enabled list не покрывает manifests и runtime state.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-durable_state_recovery §5.8, principle.
- **First-principles hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Primary metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-117` D-83/task-59 slice: safe mode - rescue safe-mode --on/--off и UI-флаг: модули/авто-ask/continuous/авто-цель отключены

- **Origin, status, verdict:** archive; done; PARTIAL.
- **Domain and disposition:** `durable_state_recovery`; `PARTIAL_HISTORICAL`.
- **Canonical IDs:** `N-001`, `T-235`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=10; kinds=command:3,file:7; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** PARTIAL сохранён; более поздние записи не стирают историческое ограничение.
- **Agent assignment:** A-PARTIAL.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-durable_state_recovery §5.8, principle.
- **First-principles hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Primary metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-119` D-83/T-117 closure: WSL восстановился - RESCUE docs, root rebuild/deep, деплой UI safe-mode; owner-auth описан

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `durable_state_recovery`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-001`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=8; kinds=command:4,file:4; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Закрытие отложенных docs/deploy шагов не закрывает полный recovery contour.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-durable_state_recovery §5.8, principle.
- **First-principles hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Primary metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-120` D-83/task-59: owner-auth-gated restore-ui-state - восстановление state.json из state.json.lkg с backup и аудитом

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `durable_state_recovery`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-001`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `NOT_IMPLEMENTED`, `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=7; kinds=command:2,file:5; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Restore UI state не покрывает image, history и cross-store consistency.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-durable_state_recovery §5.8, principle.
- **First-principles hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Primary metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-122` D-83/task-59: owner-auth-gated restore-image - откат acc.img на acc.img.lkg с backup, аудитом и снятием readiness-штампа

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `durable_state_recovery`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-001`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LOCAL_OR_TEMP_ONLY`, `NOT_IMPLEMENTED`, `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=6; kinds=command:2,file:4; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Restore image проверен только на temp и не доказывает production recovery.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-durable_state_recovery §5.8, principle.
- **First-principles hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Primary metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-254` Audit 17.12-3 P0: warm send outcome / no silent duplicate after possibly-sent

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `durable_state_recovery`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-407`, `T-422`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `RED_OR_FAIL_PRESENT`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=15; kinds=command:1,file:11,test:3; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Structured possibly-sent outcome требует live fault и recovery validation.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-durable_state_recovery §5.8, principle.
- **First-principles hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Primary metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-267` Audit 17.12-3 P2: finalization delivery/telemetry separated; no lost message on telemetry failure

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `durable_state_recovery`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-407`, `T-382`. **Blocked by:** `T-255`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `RED_OR_FAIL_PRESENT`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=13; kinds=file:13; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Recovery проверена на mocks, не на live late writers и production GUI.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-durable_state_recovery §5.8, principle.
- **First-principles hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Primary metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-273` D-83 task-59 recovery: gap assessment vs RECOVERY.md; first bounded slice/evidence (P1)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `durable_state_recovery`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-001`. **Blocked by:** `T-267`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=12; kinds=command:1,file:11; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Host-level recovery gap assessment и read-only rescue не закрывают production R1-R10.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-durable_state_recovery §5.8, principle.
- **First-principles hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Primary metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-280` BUG-014 P0 orphan-recovery backend after GUI deploy/restart: recover without new model call

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `durable_state_recovery`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-407`, `N-001`. **Blocked by:** `T-267`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=15; kinds=file:13,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Orphan backend не интегрирован в production и не доказывает cross-file crash atomicity.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-durable_state_recovery §5.8, principle.
- **First-principles hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Primary metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-281` BUG-014 hook integration: opt-in orphan recovery on host startup/restart before serving (temp only)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `durable_state_recovery`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-407`, `N-001`. **Blocked by:** `T-280`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=15; kinds=file:13,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Opt-in hook default OFF и требует owner-approved activation verification.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-durable_state_recovery §5.8, principle.
- **First-principles hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Primary metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-286` D-83 recovery first bounded slice (owner-authorized): launcher/safe-mode/LKG/watchdog foundation, temp+tests

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `durable_state_recovery`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-001`. **Blocked by:** `T-284`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `SECURITY_BOUNDARY_UNVERIFIED`.
- **Evidence metadata:** records=16; kinds=file:14,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Launcher/safe-mode/LKG/watchdog foundation не deployed и не production.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-durable_state_recovery §5.8, principle.
- **First-principles hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Primary metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-314` P1 evidence completeness + atomic Ledger/Artifact protocol (T-309 addendum, design only)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `durable_state_recovery`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-002`, `T-402`, `T-424`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=10; kinds=file:9,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Atomic Ledger/Artifact protocol остаётся design addendum.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-durable_state_recovery §5.8, principle.
- **First-principles hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Primary metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-346` Task lifecycle reliability: file lock, atomic dispatch outbox, lease/heartbeat, crash recovery

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `durable_state_recovery`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-416`, `T-421`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=17; kinds=file:16,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Только slice 1; outbox/lease были последующими отдельными slices.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-durable_state_recovery §5.8, principle.
- **First-principles hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Primary metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-352` T-346 slice 2: transactional claim+dispatch outbox, idempotent delivery/ack, lost-wake recovery probe

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `durable_state_recovery`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-416`, `T-421`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `NOT_IMPLEMENTED`.
- **Evidence metadata:** records=18; kinds=file:17,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Outbox slice не является multi-file atomic transaction или automatic delivery.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-durable_state_recovery §5.8, principle.
- **First-principles hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Primary metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-353` T-346 slice 3: lease/heartbeat/expiry + read-only stale-lease probe and explicit reaper (not auto)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `durable_state_recovery`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-416`, `T-421`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=18; kinds=file:17,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Lease reaper explicit, lease-aware dispatch и crash windows остаются.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-durable_state_recovery §5.8, principle.
- **First-principles hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Primary metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

#### Домен `memory_knowledge_context`

##### `T-340` D-135 R1: GTD «Входящие» - quick capture, persistent inbox, main-agent triage records, UI

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `memory_knowledge_context`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-009`, `T-364`, `T-368`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `UNKNOWN_REMAINS`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=10; kinds=file:9,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** GTD R1 local-only, без workers/auto-pool/cross-store checks.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-memory_knowledge_context §5.9, principle.
- **First-principles hypothesis:** D-memory_knowledge_context §5.9, hypothesis для объекта заголовка.
- **Primary metric:** D-memory_knowledge_context §5.9, metric set; card baseline в P-01.
- **Kill criterion:** D-memory_knowledge_context §5.9, kill criterion.
- **Negative controls:** D-memory_knowledge_context §5.9, negative controls + limitation classes карточки.
- **Rollback:** D-memory_knowledge_context §5.9, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S68], [S35], [S83], [S31], [S50], [S73], [S84], [S67].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-350` D-139 task comments: per-task chat-like comment thread incl. voice dictation + all comments in executor context pack

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `memory_knowledge_context`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-364`, `T-376`, `N-009`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=31; kinds=file:30,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Comments slice не имеет production deploy и полного live CUA.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-memory_knowledge_context §5.9, principle.
- **First-principles hypothesis:** D-memory_knowledge_context §5.9, hypothesis для объекта заголовка.
- **Primary metric:** D-memory_knowledge_context §5.9, metric set; card baseline в P-01.
- **Kill criterion:** D-memory_knowledge_context §5.9, kill criterion.
- **Negative controls:** D-memory_knowledge_context §5.9, negative controls + limitation classes карточки.
- **Rollback:** D-memory_knowledge_context §5.9, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S68], [S35], [S83], [S31], [S50], [S73], [S84], [S67].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-357` Unified Inbox R1: task|note atoms, auto-split owner chat/audit messages, Inbox triage flow; tasks first then knowledge (D-142)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `memory_knowledge_context`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-364`, `T-368`, `T-372`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=17; kinds=file:16,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Inbox R1 не автоматизирует owner presence, NL splitter или execution.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-memory_knowledge_context §5.9, principle.
- **First-principles hypothesis:** D-memory_knowledge_context §5.9, hypothesis для объекта заголовка.
- **Primary metric:** D-memory_knowledge_context §5.9, metric set; card baseline в P-01.
- **Kill criterion:** D-memory_knowledge_context §5.9, kill criterion.
- **Negative controls:** D-memory_knowledge_context §5.9, negative controls + limitation classes карточки.
- **Rollback:** D-memory_knowledge_context §5.9, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S68], [S35], [S83], [S31], [S50], [S73], [S84], [S67].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-360` Task↔knowledge references: task_refs/knowledge_refs, auto «Справочники по теме» in task inspector and executor context

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `memory_knowledge_context`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-356`, `T-364`, `T-376`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `OWNER_GATE_REQUIRED`, `UNKNOWN_REMAINS`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=30; kinds=file:29,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Provisional side index должен стать canonical writer после Knowledge Base schema.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-memory_knowledge_context §5.9, principle.
- **First-principles hypothesis:** D-memory_knowledge_context §5.9, hypothesis для объекта заголовка.
- **Primary metric:** D-memory_knowledge_context §5.9, metric set; card baseline в P-01.
- **Kill criterion:** D-memory_knowledge_context §5.9, kill criterion.
- **Negative controls:** D-memory_knowledge_context §5.9, negative controls + limitation classes карточки.
- **Rollback:** D-memory_knowledge_context §5.9, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S68], [S35], [S83], [S31], [S50], [S73], [S84], [S67].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

#### Домен `storage_logging_observability`

##### `T-110` D-92/task-42 slice: аудит действий UI-модулей (append-only JSONL, без prompt/секретов)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `storage_logging_observability`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-226`, `T-419`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `OWNER_GATE_REQUIRED`, `SECURITY_BOUNDARY_UNVERIFIED`.
- **Evidence metadata:** records=5; kinds=command:2,file:3; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Локальный append-only audit не является tamper-proof или cryptographic owner-auth.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-storage_logging_observability §5.11, principle.
- **First-principles hypothesis:** D-storage_logging_observability §5.11, hypothesis для объекта заголовка.
- **Primary metric:** D-storage_logging_observability §5.11, metric set; card baseline в P-01.
- **Kill criterion:** D-storage_logging_observability §5.11, kill criterion.
- **Negative controls:** D-storage_logging_observability §5.11, negative controls + limitation classes карточки.
- **Rollback:** D-storage_logging_observability §5.11, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S75], [S74], [S64], [S45], [S05], [S18], [S22], [S44].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-295` BUG-026 P1: calls metric undercounts 20 vs 21 raw llm_start/tool pairs in T-292 U09 stalled path

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `storage_logging_observability`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-424`, `N-013`. **Blocked by:** `T-293`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `PROVIDER_OR_HOST_VARIANCE`.
- **Evidence metadata:** records=27; kinds=file:25,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Calls metric fix требует единой semantics и live verification.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-storage_logging_observability §5.11, principle.
- **First-principles hypothesis:** D-storage_logging_observability §5.11, hypothesis для объекта заголовка.
- **Primary metric:** D-storage_logging_observability §5.11, metric set; card baseline в P-01.
- **Kill criterion:** D-storage_logging_observability §5.11, kill criterion.
- **Negative controls:** D-storage_logging_observability §5.11, negative controls + limitation classes карточки.
- **Rollback:** D-storage_logging_observability §5.11, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S75], [S74], [S64], [S45], [S05], [S18], [S22], [S44].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-335` HP-42/Q-18: normal-row calls undercount (e.g. 3 llm_start vs calls=2) - audit and bounded fix

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `storage_logging_observability`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-013`, `T-424`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `INDEPENDENT_REVIEW_MISSING`, `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `PROVIDER_OR_HOST_VARIANCE`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=20; kinds=file:19,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Calls semantics документированы, единый all-attempts metric остаётся owner decision.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-storage_logging_observability §5.11, principle.
- **First-principles hypothesis:** D-storage_logging_observability §5.11, hypothesis для объекта заголовка.
- **Primary metric:** D-storage_logging_observability §5.11, metric set; card baseline в P-01.
- **Kill criterion:** D-storage_logging_observability §5.11, kill criterion.
- **Negative controls:** D-storage_logging_observability §5.11, negative controls + limitation classes карточки.
- **Rollback:** D-storage_logging_observability §5.11, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S75], [S74], [S64], [S45], [S05], [S18], [S22], [S44].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

#### Домен `inference_performance_small_models`

##### `T-112` D-56/speed: тёплый путь - реальный python вместо WindowsApps-шима (HERNESS_PYTHON), build_room/extract_journal остаются через runtime-шим

- **Origin, status, verdict:** archive; done; PARTIAL.
- **Domain and disposition:** `inference_performance_small_models`; `PARTIAL_HISTORICAL`.
- **Canonical IDs:** `T-243`, `T-233`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `PROVIDER_OR_HOST_VARIANCE`, `SMALL_SAMPLE_OR_VARIANCE`.
- **Evidence metadata:** records=5; kinds=command:2,file:3; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** PARTIAL сохранён; более поздние записи не стирают историческое ограничение.
- **Agent assignment:** A-PARTIAL.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-inference_performance_small_models §5.12, principle.
- **First-principles hypothesis:** D-inference_performance_small_models §5.12, hypothesis для объекта заголовка.
- **Primary metric:** D-inference_performance_small_models §5.12, metric set; card baseline в P-01.
- **Kill criterion:** D-inference_performance_small_models §5.12, kill criterion.
- **Negative controls:** D-inference_performance_small_models §5.12, negative controls + limitation classes карточки.
- **Rollback:** D-inference_performance_small_models §5.12, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S79], [S47], [S34], [S77], [S30], [S65], [S85], [S03].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-113` D-56/speed: build_room --check пишет room-check.ok; первый ask после проверки не платит ~0.73с WSL-loop

- **Origin, status, verdict:** archive; done; PARTIAL.
- **Domain and disposition:** `inference_performance_small_models`; `PARTIAL_HISTORICAL`.
- **Canonical IDs:** `T-243`, `T-233`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `PROVIDER_OR_HOST_VARIANCE`, `SMALL_SAMPLE_OR_VARIANCE`.
- **Evidence metadata:** records=4; kinds=command:2,file:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** PARTIAL сохранён; более поздние записи не стирают историческое ограничение.
- **Agent assignment:** A-PARTIAL.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-inference_performance_small_models §5.12, principle.
- **First-principles hypothesis:** D-inference_performance_small_models §5.12, hypothesis для объекта заголовка.
- **Primary metric:** D-inference_performance_small_models §5.12, metric set; card baseline в P-01.
- **Kill criterion:** D-inference_performance_small_models §5.12, kill criterion.
- **Negative controls:** D-inference_performance_small_models §5.12, negative controls + limitation classes карточки.
- **Rollback:** D-inference_performance_small_models §5.12, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S79], [S47], [S34], [S77], [S30], [S65], [S85], [S03].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-175` M1 speed: простой чат 5.1с > цели ≤4с - разбор и минимальное безопасное ускорение

- **Origin, status, verdict:** archive; done; PARTIAL.
- **Domain and disposition:** `inference_performance_small_models`; `PARTIAL_HISTORICAL`.
- **Canonical IDs:** `T-243`, `T-233`. **Blocked by:** `T-173`, `T-174`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `PROVIDER_OR_HOST_VARIANCE`, `RED_OR_FAIL_PRESENT`, `SMALL_SAMPLE_OR_VARIANCE`.
- **Evidence metadata:** records=16; kinds=command:2,file:11,test:3; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** PARTIAL сохранён; более поздние записи не стирают историческое ограничение.
- **Agent assignment:** A-PARTIAL.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-inference_performance_small_models §5.12, principle.
- **First-principles hypothesis:** D-inference_performance_small_models §5.12, hypothesis для объекта заголовка.
- **Primary metric:** D-inference_performance_small_models §5.12, metric set; card baseline в P-01.
- **Kill criterion:** D-inference_performance_small_models §5.12, kill criterion.
- **Negative controls:** D-inference_performance_small_models §5.12, negative controls + limitation classes карточки.
- **Rollback:** D-inference_performance_small_models §5.12, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S79], [S47], [S34], [S77], [S30], [S65], [S85], [S03].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-180` M1/G2 E-0195: остаточный host-overhead простого чата (rough-10) → ≤4с или честный provider-bound

- **Origin, status, verdict:** archive; done; PARTIAL.
- **Domain and disposition:** `inference_performance_small_models`; `PARTIAL_HISTORICAL`.
- **Canonical IDs:** `T-243`, `T-233`, `N-001`. **Blocked by:** `T-178`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `NOT_IMPLEMENTED`, `OWNER_GATE_REQUIRED`, `PROVIDER_OR_HOST_VARIANCE`, `RED_OR_FAIL_PRESENT`, `SMALL_SAMPLE_OR_VARIANCE`.
- **Evidence metadata:** records=16; kinds=command:3,file:11,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** PARTIAL сохранён; более поздние записи не стирают историческое ограничение.
- **Agent assignment:** A-PARTIAL.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-inference_performance_small_models §5.12, principle.
- **First-principles hypothesis:** D-inference_performance_small_models §5.12, hypothesis для объекта заголовка.
- **Primary metric:** D-inference_performance_small_models §5.12, metric set; card baseline в P-01.
- **Kill criterion:** D-inference_performance_small_models §5.12, kill criterion.
- **Negative controls:** D-inference_performance_small_models §5.12, negative controls + limitation classes карточки.
- **Rollback:** D-inference_performance_small_models §5.12, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S79], [S47], [S34], [S77], [S30], [S65], [S85], [S03].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-182` M1 host overhead после T-180: 6/10 host+provider - минимальное безопасное сокращение

- **Origin, status, verdict:** archive; done; PARTIAL.
- **Domain and disposition:** `inference_performance_small_models`; `PARTIAL_HISTORICAL`.
- **Canonical IDs:** `T-243`, `T-233`. **Blocked by:** `T-180`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `PROVIDER_OR_HOST_VARIANCE`.
- **Evidence metadata:** records=17; kinds=command:2,file:12,test:3; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** PARTIAL сохранён; более поздние записи не стирают историческое ограничение.
- **Agent assignment:** A-PARTIAL.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-inference_performance_small_models §5.12, principle.
- **First-principles hypothesis:** D-inference_performance_small_models §5.12, hypothesis для объекта заголовка.
- **Primary metric:** D-inference_performance_small_models §5.12, metric set; card baseline в P-01.
- **Kill criterion:** D-inference_performance_small_models §5.12, kill criterion.
- **Negative controls:** D-inference_performance_small_models §5.12, negative controls + limitation classes карточки.
- **Rollback:** D-inference_performance_small_models §5.12, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S79], [S47], [S34], [S77], [S30], [S65], [S85], [S03].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-183` M1 host: next candidate after fast-stamp - accept-run pre/post / enqueue

- **Origin, status, verdict:** archive; done; PARTIAL.
- **Domain and disposition:** `inference_performance_small_models`; `PARTIAL_HISTORICAL`.
- **Canonical IDs:** `T-243`, `T-233`. **Blocked by:** `T-182`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `PROVIDER_OR_HOST_VARIANCE`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=17; kinds=command:3,file:12,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** PARTIAL сохранён; более поздние записи не стирают историческое ограничение.
- **Agent assignment:** A-PARTIAL.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-inference_performance_small_models §5.12, principle.
- **First-principles hypothesis:** D-inference_performance_small_models §5.12, hypothesis для объекта заголовка.
- **Primary metric:** D-inference_performance_small_models §5.12, metric set; card baseline в P-01.
- **Kill criterion:** D-inference_performance_small_models §5.12, kill criterion.
- **Negative controls:** D-inference_performance_small_models §5.12, negative controls + limitation classes карточки.
- **Rollback:** D-inference_performance_small_models §5.12, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S79], [S47], [S34], [S77], [S30], [S65], [S85], [S03].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-185` M1 host next after T-183: enqueue / pre-ask overhead - один безопасный кандидат

- **Origin, status, verdict:** archive; done; PARTIAL.
- **Domain and disposition:** `inference_performance_small_models`; `PARTIAL_HISTORICAL`.
- **Canonical IDs:** `T-243`, `T-233`. **Blocked by:** `T-183`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `PROVIDER_OR_HOST_VARIANCE`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=18; kinds=command:2,file:13,test:3; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** PARTIAL сохранён; более поздние записи не стирают историческое ограничение.
- **Agent assignment:** A-PARTIAL.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-inference_performance_small_models §5.12, principle.
- **First-principles hypothesis:** D-inference_performance_small_models §5.12, hypothesis для объекта заголовка.
- **Primary metric:** D-inference_performance_small_models §5.12, metric set; card baseline в P-01.
- **Kill criterion:** D-inference_performance_small_models §5.12, kill criterion.
- **Negative controls:** D-inference_performance_small_models §5.12, negative controls + limitation classes карточки.
- **Rollback:** D-inference_performance_small_models §5.12, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S79], [S47], [S34], [S77], [S30], [S65], [S85], [S03].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-189` M1 host round 3 после T-185: остаточные enqueue/pre-ask/accept-run - безопасный кандидат

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `inference_performance_small_models`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-243`, `T-233`. **Blocked by:** `T-186`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `PROVIDER_OR_HOST_VARIANCE`, `RED_OR_FAIL_PRESENT`, `SMALL_SAMPLE_OR_VARIANCE`.
- **Evidence metadata:** records=17; kinds=command:3,file:12,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Локальный candidate improvement требует controlled replication.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-inference_performance_small_models §5.12, principle.
- **First-principles hypothesis:** D-inference_performance_small_models §5.12, hypothesis для объекта заголовка.
- **Primary metric:** D-inference_performance_small_models §5.12, metric set; card baseline в P-01.
- **Kill criterion:** D-inference_performance_small_models §5.12, kill criterion.
- **Negative controls:** D-inference_performance_small_models §5.12, negative controls + limitation classes карточки.
- **Rollback:** D-inference_performance_small_models §5.12, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S79], [S47], [S34], [S77], [S30], [S65], [S85], [S03].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-192` OPT-022 idle retest: rough-10 current runtime без host-wide нагрузки

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `inference_performance_small_models`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-243`, `T-233`. **Blocked by:** `T-190`, `T-191`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `PROVIDER_OR_HOST_VARIANCE`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=12; kinds=command:3,file:8,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Idle retest не объяснил полностью host inflation.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-inference_performance_small_models §5.12, principle.
- **First-principles hypothesis:** D-inference_performance_small_models §5.12, hypothesis для объекта заголовка.
- **Primary metric:** D-inference_performance_small_models §5.12, metric set; card baseline в P-01.
- **Kill criterion:** D-inference_performance_small_models §5.12, kill criterion.
- **Negative controls:** D-inference_performance_small_models §5.12, negative controls + limitation classes карточки.
- **Rollback:** D-inference_performance_small_models §5.12, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S79], [S47], [S34], [S77], [S30], [S65], [S85], [S03].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-193` OPT-022 A/B: rough-10 pre-T-189 (162eca2) vs current c2e1f54/5e65e55 idle - T-189 regression?

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `inference_performance_small_models`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-243`, `T-233`. **Blocked by:** `T-192`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `PROVIDER_OR_HOST_VARIANCE`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=13; kinds=command:3,file:9,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** A/B не воспроизвёл регрессию, но intermittent ambient issue остался.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-inference_performance_small_models §5.12, principle.
- **First-principles hypothesis:** D-inference_performance_small_models §5.12, hypothesis для объекта заголовка.
- **Primary metric:** D-inference_performance_small_models §5.12, metric set; card baseline в P-01.
- **Kill criterion:** D-inference_performance_small_models §5.12, kill criterion.
- **Negative controls:** D-inference_performance_small_models §5.12, negative controls + limitation classes карточки.
- **Rollback:** D-inference_performance_small_models §5.12, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S79], [S47], [S34], [S77], [S30], [S65], [S85], [S03].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-194` OPT-022/M1: почему e2e-headless 03:07 снова 9.9/10.3/17.1с vs A/B T-193 4.0-4.6с

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `inference_performance_small_models`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-243`, `T-233`. **Blocked by:** `T-193`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `NOT_IMPLEMENTED`, `PROVIDER_OR_HOST_VARIANCE`.
- **Evidence metadata:** records=9; kinds=command:3,file:5,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Cold/warm и provider/tool-loop factors требуют дальнейшего controlled split.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-inference_performance_small_models §5.12, principle.
- **First-principles hypothesis:** D-inference_performance_small_models §5.12, hypothesis для объекта заголовка.
- **Primary metric:** D-inference_performance_small_models §5.12, metric set; card baseline в P-01.
- **Kill criterion:** D-inference_performance_small_models §5.12, kill criterion.
- **Negative controls:** D-inference_performance_small_models §5.12, negative controls + limitation classes карточки.
- **Rollback:** D-inference_performance_small_models §5.12, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S79], [S47], [S34], [S77], [S30], [S65], [S85], [S03].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-195` OPT-023: count task 4 LLM calls/provider/tool-loop - безопасный prompt/tool-loop кандидат

- **Origin, status, verdict:** archive; done; PARTIAL.
- **Domain and disposition:** `inference_performance_small_models`; `PARTIAL_HISTORICAL`.
- **Canonical IDs:** `N-004`, `N-013`. **Blocked by:** `T-194`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `PROVIDER_OR_HOST_VARIANCE`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=10; kinds=command:3,file:6,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** PARTIAL сохранён; более поздние записи не стирают историческое ограничение.
- **Agent assignment:** A-PARTIAL.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-inference_performance_small_models §5.12, principle.
- **First-principles hypothesis:** D-inference_performance_small_models §5.12, hypothesis для объекта заголовка.
- **Primary metric:** D-inference_performance_small_models §5.12, metric set; card baseline в P-01.
- **Kill criterion:** D-inference_performance_small_models §5.12, kill criterion.
- **Negative controls:** D-inference_performance_small_models §5.12, negative controls + limitation classes карточки.
- **Rollback:** D-inference_performance_small_models §5.12, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S79], [S47], [S34], [S77], [S30], [S65], [S85], [S03].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-268` M1 remaining >4s: analyze latest telemetry / controlled latency next step after audit fixes

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `inference_performance_small_models`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-243`, `T-233`. **Blocked by:** `T-267`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `NOT_IMPLEMENTED`, `PROVIDER_OR_HOST_VARIANCE`.
- **Evidence metadata:** records=9; kinds=file:7,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Controlled plan не равен executed provider/host experiment.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-inference_performance_small_models §5.12, principle.
- **First-principles hypothesis:** D-inference_performance_small_models §5.12, hypothesis для объекта заголовка.
- **Primary metric:** D-inference_performance_small_models §5.12, metric set; card baseline в P-01.
- **Kill criterion:** D-inference_performance_small_models §5.12, kill criterion.
- **Negative controls:** D-inference_performance_small_models §5.12, negative controls + limitation classes карточки.
- **Rollback:** D-inference_performance_small_models §5.12, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S79], [S47], [S34], [S77], [S30], [S65], [S85], [S03].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-269` E-0209 controlled M1 latency split: execute mock/real blocks with phase timestamps (no threshold relax)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `inference_performance_small_models`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-243`, `T-233`. **Blocked by:** `T-268`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `NOT_IMPLEMENTED`, `PROVIDER_OR_HOST_VARIANCE`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=10; kinds=file:7,test:3; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Provider-bound decision не закрывает host optimization и M1.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-inference_performance_small_models §5.12, principle.
- **First-principles hypothesis:** D-inference_performance_small_models §5.12, hypothesis для объекта заголовка.
- **Primary metric:** D-inference_performance_small_models §5.12, metric set; card baseline в P-01.
- **Kill criterion:** D-inference_performance_small_models §5.12, kill criterion.
- **Negative controls:** D-inference_performance_small_models §5.12, negative controls + limitation classes карточки.
- **Rollback:** D-inference_performance_small_models §5.12, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S79], [S47], [S34], [S77], [S30], [S65], [S85], [S03].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-270` E-0209 follow-up: provider/effort candidate prereg for M1 (controlled, no default change yet)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `inference_performance_small_models`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-243`, `T-233`. **Blocked by:** `T-269`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `PROVIDER_OR_HOST_VARIANCE`, `RED_OR_FAIL_PRESENT`, `SECURITY_BOUNDARY_UNVERIFIED`, `SMALL_SAMPLE_OR_VARIANCE`.
- **Evidence metadata:** records=9; kinds=file:6,test:3; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Prereg plan не меняет default и не даёт pilot signal.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-inference_performance_small_models §5.12, principle.
- **First-principles hypothesis:** D-inference_performance_small_models §5.12, hypothesis для объекта заголовка.
- **Primary metric:** D-inference_performance_small_models §5.12, metric set; card baseline в P-01.
- **Kill criterion:** D-inference_performance_small_models §5.12, kill criterion.
- **Negative controls:** D-inference_performance_small_models §5.12, negative controls + limitation classes карточки.
- **Rollback:** D-inference_performance_small_models §5.12, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S79], [S47], [S34], [S77], [S30], [S65], [S85], [S03].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-271` Execute sealed E-0210 pilot: default vs low reasoning_effort, n=4/arm, quality/cost guards

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `inference_performance_small_models`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-243`, `T-233`. **Blocked by:** `T-270`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `INDEPENDENT_REVIEW_MISSING`, `LOCAL_OR_TEMP_ONLY`, `PROVIDER_OR_HOST_VARIANCE`, `RED_OR_FAIL_PRESENT`, `SMALL_SAMPLE_OR_VARIANCE`.
- **Evidence metadata:** records=9; kinds=file:7,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Pilot signal отсутствовал, quality review не был независимым и blind.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-inference_performance_small_models §5.12, principle.
- **First-principles hypothesis:** D-inference_performance_small_models §5.12, hypothesis для объекта заголовка.
- **Primary metric:** D-inference_performance_small_models §5.12, metric set; card baseline в P-01.
- **Kill criterion:** D-inference_performance_small_models §5.12, kill criterion.
- **Negative controls:** D-inference_performance_small_models §5.12, negative controls + limitation classes карточки.
- **Rollback:** D-inference_performance_small_models §5.12, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S79], [S47], [S34], [S77], [S30], [S65], [S85], [S03].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-275` M1 host-worker/Python launcher separate feasibility + sealed prereg (no active change)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `inference_performance_small_models`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-243`, `T-233`. **Blocked by:** `T-273`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `PROVIDER_OR_HOST_VARIANCE`, `RED_OR_FAIL_PRESENT`, `SMALL_SAMPLE_OR_VARIANCE`.
- **Evidence metadata:** records=13; kinds=file:11,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Persistent worker является только предрегистрация с owner/auth/recovery risks.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-inference_performance_small_models §5.12, principle.
- **First-principles hypothesis:** D-inference_performance_small_models §5.12, hypothesis для объекта заголовка.
- **Primary metric:** D-inference_performance_small_models §5.12, metric set; card baseline в P-01.
- **Kill criterion:** D-inference_performance_small_models §5.12, kill criterion.
- **Negative controls:** D-inference_performance_small_models §5.12, negative controls + limitation classes карточки.
- **Rollback:** D-inference_performance_small_models §5.12, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S79], [S47], [S34], [S77], [S30], [S65], [S85], [S03].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

#### Домен `coordination_organization`

##### `T-104` D-101/D-100: автономный исполнитель task-цикла - next→claim→attempt→stuck/finish; видимость как у Morphogenesis

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `coordination_organization`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-421`, `T-431`. **Blocked by:** `T-103`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `INDEPENDENT_REVIEW_MISSING`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=10; kinds=command:3,file:7; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Внешний executor и owner budgets требуют производственной интеграции и измеренного wake path.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-coordination_organization §5.13, principle.
- **First-principles hypothesis:** D-coordination_organization §5.13, hypothesis для объекта заголовка.
- **Primary metric:** D-coordination_organization §5.13, metric set; card baseline в P-01.
- **Kill criterion:** D-coordination_organization §5.13, kill criterion.
- **Negative controls:** D-coordination_organization §5.13, negative controls + limitation classes карточки.
- **Rollback:** D-coordination_organization §5.13, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S54], [S17], [S01], [S55], [S27], [S48], [S57], [S15], [S63].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-125` Авtodispatcher доски с round-robin assignment и dispatch receipt

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `coordination_organization`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-421`, `T-431`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=8; kinds=command:2,file:5,log:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Round-robin assignment не вызывает LLM и не доказывает актуальный dispatch.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-coordination_organization §5.13, principle.
- **First-principles hypothesis:** D-coordination_organization §5.13, hypothesis для объекта заголовка.
- **Primary metric:** D-coordination_organization §5.13, metric set; card baseline в P-01.
- **Kill criterion:** D-coordination_organization §5.13, kill criterion.
- **Negative controls:** D-coordination_organization §5.13, negative controls + limitation classes карточки.
- **Rollback:** D-coordination_organization §5.13, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S54], [S17], [S01], [S55], [S27], [S48], [S57], [S15], [S63].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-130` D-92/task-75 follow-up: self-spawn сабагента главным - owner-gated runtime/UI-протокол с лимитами и аудитом, без прямого доступа к state

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `coordination_organization`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-201`, `T-419`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `NOT_IMPLEMENTED`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=8; kinds=command:4,file:4; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Host broker не подключён к runtime/UI и требует CAS и activation review.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-coordination_organization §5.13, principle.
- **First-principles hypothesis:** D-coordination_organization §5.13, hypothesis для объекта заголовка.
- **Primary metric:** D-coordination_organization §5.13, metric set; card baseline в P-01.
- **Kill criterion:** D-coordination_organization §5.13, kill criterion.
- **Negative controls:** D-coordination_organization §5.13, negative controls + limitation classes карточки.
- **Rollback:** D-coordination_organization §5.13, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S54], [S17], [S01], [S55], [S27], [S48], [S57], [S15], [S63].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-133` D-92/task-75: self-spawn runtime/host hook - маркер главного → pending-заявка T-130 через request_from_markers; владелец одобряет CLI; без прямого state

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `coordination_organization`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-201`, `T-419`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=10; kinds=command:4,file:6; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Marker hook отключён по умолчанию и не доказывает end-to-end self-spawn.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-coordination_organization §5.13, principle.
- **First-principles hypothesis:** D-coordination_organization §5.13, hypothesis для объекта заголовка.
- **Primary metric:** D-coordination_organization §5.13, metric set; card baseline в P-01.
- **Kill criterion:** D-coordination_organization §5.13, kill criterion.
- **Negative controls:** D-coordination_organization §5.13, negative controls + limitation classes карточки.
- **Rollback:** D-coordination_organization §5.13, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S54], [S17], [S01], [S55], [S27], [S48], [S57], [S15], [S63].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-134` D-92/task-75: UI self-spawn queue - показать pending/approved заявки из data/self-spawn/requests, обновить state после owner-CLI approve; tests/screenshot; без прямого approve

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `coordination_organization`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-201`, `T-382`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `SECURITY_BOUNDARY_UNVERIFIED`.
- **Evidence metadata:** records=10; kinds=command:3,file:6,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** UI queue read-only и имеет reload/draft risks.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-coordination_organization §5.13, principle.
- **First-principles hypothesis:** D-coordination_organization §5.13, hypothesis для объекта заголовка.
- **Primary metric:** D-coordination_organization §5.13, metric set; card baseline в P-01.
- **Kill criterion:** D-coordination_organization §5.13, kill criterion.
- **Negative controls:** D-coordination_organization §5.13, negative controls + limitation classes карточки.
- **Rollback:** D-coordination_organization §5.13, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S54], [S17], [S01], [S55], [S27], [S48], [S57], [S15], [S63].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-351` Auto-pool design со scoped worker slots и owner activation

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `coordination_organization`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-361`, `T-431`, `T-224`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=3; kinds=file:3; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Auto-pool остаётся design; activation owner-gated.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-coordination_organization §5.13, principle.
- **First-principles hypothesis:** D-coordination_organization §5.13, hypothesis для объекта заголовка.
- **Primary metric:** D-coordination_organization §5.13, metric set; card baseline в P-01.
- **Kill criterion:** D-coordination_organization §5.13, kill criterion.
- **Negative controls:** D-coordination_organization §5.13, negative controls + limitation classes карточки.
- **Rollback:** D-coordination_organization §5.13, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S54], [S17], [S01], [S55], [S27], [S48], [S57], [S15], [S63].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

#### Домен `research_evaluation`

##### `T-155` D-92: независимое полное QA herness - все элементы, 5 больших read-only задач, негативные сценарии; дефекты/быстрые фиксы/отчёт

- **Origin, status, verdict:** archive; done; PARTIAL.
- **Domain and disposition:** `research_evaluation`; `PARTIAL_HISTORICAL`.
- **Canonical IDs:** `T-374`, `T-377`, `N-007`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=6; kinds=command:3,file:3; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** PARTIAL сохранён; более поздние записи не стирают историческое ограничение.
- **Agent assignment:** A-PARTIAL.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-research_evaluation §5.14, principle.
- **First-principles hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Primary metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-157` QA follow-up: большие read-only задачи (Q1-Q5) - anti-stagnation/шаги/рамки; отдельный разбор

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `research_evaluation`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-004`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `PROVIDER_OR_HOST_VARIANCE`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=34; kinds=command:8,file:26; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Live provider rerun после изменения не доказывает решение больших задач.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-research_evaluation §5.14, principle.
- **First-principles hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Primary metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-162` T-157 follow-up (herness-dev): live provider anti-stagnation/limits rerun on temp

- **Origin, status, verdict:** archive; done; PARTIAL.
- **Domain and disposition:** `research_evaluation`; `PARTIAL_HISTORICAL`.
- **Canonical IDs:** `N-004`. **Blocked by:** `T-157`. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `PROVIDER_OR_HOST_VARIANCE`, `RED_OR_FAIL_PRESENT`, `SMALL_SAMPLE_OR_VARIANCE`.
- **Evidence metadata:** records=15; kinds=command:4,file:9,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** PARTIAL сохранён; более поздние записи не стирают историческое ограничение.
- **Agent assignment:** A-PARTIAL.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-research_evaluation §5.14, principle.
- **First-principles hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Primary metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-164` T-162 follow-up (herness-dev): OPT-021 anti-stagnation false/fair stop

- **Origin, status, verdict:** archive; done; PARTIAL.
- **Domain and disposition:** `research_evaluation`; `PARTIAL_HISTORICAL`.
- **Canonical IDs:** `N-004`. **Blocked by:** `T-162`. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `RED_OR_FAIL_PRESENT`, `SMALL_SAMPLE_OR_VARIANCE`.
- **Evidence metadata:** records=14; kinds=command:2,file:10,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** PARTIAL сохранён; более поздние записи не стирают историческое ограничение.
- **Agent assignment:** A-PARTIAL.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-research_evaluation §5.14, principle.
- **First-principles hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Primary metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-167` OPT-021 follow-up: long-task repeated reads after T-164 prompt mitigation

- **Origin, status, verdict:** archive; done; PARTIAL.
- **Domain and disposition:** `research_evaluation`; `PARTIAL_HISTORICAL`.
- **Canonical IDs:** `N-004`. **Blocked by:** `T-164`. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=18; kinds=command:1,file:13,test:4; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** PARTIAL сохранён; более поздние записи не стирают историческое ограничение.
- **Agent assignment:** A-PARTIAL.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-research_evaluation §5.14, principle.
- **First-principles hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Primary metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-171` OPT-021 architecture decision: sealed successor vs task decomposition

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `research_evaluation`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-004`. **Blocked by:** `T-167`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `NOT_IMPLEMENTED`, `OWNER_GATE_REQUIRED`, `SECURITY_BOUNDARY_UNVERIFIED`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=11; kinds=command:2,file:8,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Architecture decision не реализует path B и не подтверждает его эффективность.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-research_evaluation §5.14, principle.
- **First-principles hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Primary metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-263` OPT-024 P1: strict count regression after T-262 - answer has DONE explanation; enforce strict in headless E2E

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `research_evaluation`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-013`. **Blocked by:** `T-262`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=15; kinds=file:12,test:3; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Strict projection выявила open format problem и stale binary confound.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-research_evaluation §5.14, principle.
- **First-principles hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Primary metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-278` B1 E-0208 held-out validation: offline audit on saved T-172 answers + bounded real-run plan (no rollout)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `research_evaluation`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-006`. **Blocked by:** `T-266`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `NOT_IMPLEMENTED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=12; kinds=file:10,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Offline audit показал NO-GO для текущего live held-out без prompt/adapter wiring.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-research_evaluation §5.14, principle.
- **First-principles hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Primary metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-285` Live dev на существующих parents с stop conditions и call caps

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `research_evaluation`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-006`. **Blocked by:** `T-284`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `INDEPENDENT_REVIEW_MISSING`, `LOCAL_OR_TEMP_ONLY`, `RED_OR_FAIL_PRESENT`, `SMALL_SAMPLE_OR_VARIANCE`.
- **Evidence metadata:** records=30; kinds=file:28,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Live dev stop conditions сработали; результат не является held-out или rollout.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-research_evaluation §5.14, principle.
- **First-principles hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Primary metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-287` EXTERNAL-USE-1: build bank from Harness history (owner: take real questions from history, turn into tasks)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `research_evaluation`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-007`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `SECURITY_BOUNDARY_UNVERIFIED`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=9; kinds=file:9; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** History bank содержит derived replacements и не был live validated как fresh unseen benchmark.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-research_evaluation §5.14, principle.
- **First-principles hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Primary metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-288` EXTERNAL-USE-1 dev batch: execute 6 history-sourced U01..U06 on temp herness (owner-authorized)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `research_evaluation`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-007`. **Blocked by:** `T-286`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=13; kinds=file:13; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Dev batch требует отдельной adjudication и не доказывает impact.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-research_evaluation §5.14, principle.
- **First-principles hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Primary metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-289` EXTERNAL-USE-1 dev adjudication: score T-288 U01..U06 against bank acceptance (no rerun)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `research_evaluation`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-007`. **Blocked by:** `T-288`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `INDEPENDENT_REVIEW_MISSING`, `LIVE_NOT_RUN`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `SMALL_SAMPLE_OR_VARIANCE`.
- **Evidence metadata:** records=38; kinds=file:36,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Single-reviewer non-blind adjudication ограничивает выводы.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-research_evaluation §5.14, principle.
- **First-principles hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Primary metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-292` EXTERNAL-USE-1 holdout batch: execute U07..U12 (6 history-sourced tasks) after BUG-024 fix

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `research_evaluation`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-007`, `N-013`. **Blocked by:** `T-291`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=14; kinds=file:14; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Holdout execution имела path contamination и не равна clean validation.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-research_evaluation §5.14, principle.
- **First-principles hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Primary metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-293` EXTERNAL-USE-1 holdout adjudication: score T-292 U07..U12 against bank acceptance (no rerun)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `research_evaluation`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-007`, `N-013`. **Blocked by:** `T-292`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `INDEPENDENT_REVIEW_MISSING`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `SMALL_SAMPLE_OR_VARIANCE`.
- **Evidence metadata:** records=38; kinds=file:36,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Path mismatch и single reviewer требуют fresh bank и independent adjudication.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-research_evaluation §5.14, principle.
- **First-principles hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Primary metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-294` BUG-025 P1: EXTERNAL-USE-1 bank room-path audit + corrected v2 bank (no frozen-data rewrite)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `research_evaluation`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-007`. **Blocked by:** `T-293`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `CONTAMINATION_RISK`, `LIVE_NOT_RUN`, `RED_OR_FAIL_PRESENT`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=19; kinds=file:17,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Corrected v2 bank не запускалась и не может считаться unseen holdout.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-research_evaluation §5.14, principle.
- **First-principles hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Primary metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-297` EXTERNAL-USE-1 final results synthesis + owner decisions reconciliation (docs only, no calls)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `research_evaluation`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-007`, `N-010`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `CONTAMINATION_RISK`, `INDEPENDENT_REVIEW_MISSING`, `LIVE_NOT_RUN`, `OWNER_GATE_REQUIRED`, `PROVIDER_OR_HOST_VARIANCE`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=13; kinds=file:11,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Final synthesis сохраняет contamination и owner decision boundaries.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-research_evaluation §5.14, principle.
- **First-principles hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Primary metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-303` AUDIT 3 - architecture/experiments audit + ordering of CELL-TOOLS-R1 ideas (no implementation)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `research_evaluation`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-400`, `T-410`. **Blocked by:** `T-300`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `INDEPENDENT_REVIEW_MISSING`, `LIVE_NOT_RUN`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=6; kinds=file:6; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** 114 ideas требуют canonical crosswalk, а не автоматического revival.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-research_evaluation §5.14, principle.
- **First-principles hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Primary metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-308` S1 envelope+grep prereg (no new powers; blocked_by T-307): spec update from T-302 facts

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `research_evaluation`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-400`, `T-414`. **Blocked by:** `T-307`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `INDEPENDENT_REVIEW_MISSING`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `NOT_IMPLEMENTED`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `SMALL_SAMPLE_OR_VARIANCE`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=6; kinds=file:5,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** S1 envelope+grep существует только как предрегистрация и не разблокирован автоматически.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-research_evaluation §5.14, principle.
- **First-principles hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Primary metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-315` P1 EXTERNAL-USE-2 - genuinely new frozen benchmark design (distinct from v2)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `research_evaluation`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-007`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `PROVIDER_OR_HOST_VARIANCE`, `RED_OR_FAIL_PRESENT`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=8; kinds=file:7,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** EXTERNAL-USE-2 protocol не содержит authored/frozen/run bank.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-research_evaluation §5.14, principle.
- **First-principles hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Primary metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-334` OPT-026: edge boundary prompts → generic «Не понял задачу»/FAIL and calls=0 with llm_start - investigate/fix

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `research_evaluation`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-013`, `T-382`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `OWNER_GATE_REQUIRED`, `PROVIDER_OR_HOST_VARIANCE`, `RED_OR_FAIL_PRESENT`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=25; kinds=file:24,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Safe refusal display fix не меняет PASS policy и не закрывает общий calls undercount.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-research_evaluation §5.14, principle.
- **First-principles hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Primary metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

#### Домен `truth_evidence`

##### `T-101` D-101: task/verdict protocol - код, CLI, тесты, docs; общий список с обязательным вердиктом

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `truth_evidence`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-420`, `T-425`, `T-424`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `INDEPENDENT_REVIEW_MISSING`, `NOT_IMPLEMENTED`, `OWNER_GATE_REQUIRED`.
- **Evidence metadata:** records=7; kinds=ci:1,command:2,file:4; CI=1; digest=1; independent_rerun=0.
- **Why this disposition:** Автоматический replay, hashing и независимая приёмка требуют сверки с более поздними контурами.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-truth_evidence §5.15, principle.
- **First-principles hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Primary metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-172` OPT-021 path B Phase 0: host-side task decomposition/scope guard prototype

- **Origin, status, verdict:** archive; done; PARTIAL.
- **Domain and disposition:** `truth_evidence`; `PARTIAL_HISTORICAL`.
- **Canonical IDs:** `N-004`, `N-006`. **Blocked by:** `T-171`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=17; kinds=command:2,file:13,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** PARTIAL сохранён; более поздние записи не стирают историческое ограничение.
- **Agent assignment:** A-PARTIAL.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-truth_evidence §5.15, principle.
- **First-principles hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Primary metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-196` Adopt E-0197: canonical count-question instruction suffix (3 calls instead of 4)

- **Origin, status, verdict:** archive; done; PARTIAL.
- **Domain and disposition:** `truth_evidence`; `PARTIAL_HISTORICAL`.
- **Canonical IDs:** `N-013`, `T-220`. **Blocked by:** `T-195`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=16; kinds=command:2,file:12,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** PARTIAL сохранён; более поздние записи не стирают историческое ограничение.
- **Agent assignment:** A-PARTIAL.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-PARTIAL.
- **First principle:** D-truth_evidence §5.15, principle.
- **First-principles hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Primary metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-255` Audit 17.12-3 P1: BUG-022 human message - missing path reason, not generic clarification

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `truth_evidence`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-382`, `T-422`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `RED_OR_FAIL_PRESENT`, `SMALL_SAMPLE_OR_VARIANCE`.
- **Evidence metadata:** records=13; kinds=file:13; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Fresh live E2E и visual projection не запускались.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-truth_evidence §5.15, principle.
- **First-principles hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Primary metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-256` Audit 17.12-3 P0: citation path ambiguity - independent RED + successor prereg (no loopmod edit)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `truth_evidence`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-424`. **Blocked by:** `T-254`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `INDEPENDENT_REVIEW_MISSING`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=10; kinds=command:2,file:7,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Independent RED и предрегистрация требуют successor evidence в canonical evidence truth contour.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-truth_evidence §5.15, principle.
- **First-principles hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Primary metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-257` T-256 successor: cited source canonical path + per-citation outcomes (E-0198 sealed)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `truth_evidence`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-424`, `T-422`. **Blocked by:** `T-256`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=13; kinds=command:2,file:10,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Successor fix требует сверки окончательного CI и integrated citation outcomes.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-truth_evidence §5.15, principle.
- **First-principles hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Primary metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-261` Audit 17.12-3 P1: truncated read digest covers non-shown lines - independent RED + prereg

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `truth_evidence`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-414`, `T-424`. **Blocked by:** `T-257`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `INDEPENDENT_REVIEW_MISSING`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=11; kinds=command:1,file:9,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Isolated model не равен full runtime integration.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-truth_evidence §5.15, principle.
- **First-principles hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Primary metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-262` T-261 successor E-0202: separate read window from full-file digest/total scan (sealed successor)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `truth_evidence`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-414`, `T-422`. **Blocked by:** `T-261`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=19; kinds=command:1,file:16,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Новый read metadata требует окончательного CI и consumer parity.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-truth_evidence §5.15, principle.
- **First-principles hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Primary metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-264` OPT-024 fix: make count answer strictly numeric while keeping evidence separate (prompt/format, sealed successor if needed)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `truth_evidence`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-013`, `T-220`. **Blocked by:** `T-263`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `RED_OR_FAIL_PRESENT`, `SMALL_SAMPLE_OR_VARIANCE`.
- **Evidence metadata:** records=16; kinds=command:1,file:12,test:3; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Три fresh samples недостаточны для обобщения strict format stability.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-truth_evidence §5.15, principle.
- **First-principles hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Primary metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-265` Audit 17.12-3 P1: composite task_scope - JSON null→'None' PASS, duplicate IDs; B1 schema/RED

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `truth_evidence`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-006`, `N-013`. **Blocked by:** `T-264`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `INDEPENDENT_REVIEW_MISSING`, `RED_OR_FAIL_PRESENT`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=14; kinds=file:11,test:3; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Narrow null/duplicate fix не реализует полную semantic slot validation.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-truth_evidence §5.15, principle.
- **First-principles hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Primary metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-266` E-0208 successor: B1 5+5 source slots - parent requirement validation (opt-in prototype)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `truth_evidence`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-006`. **Blocked by:** `T-265`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=14; kinds=file:11,test:3; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Host slot validator не измерен на real held-out LLM answers.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-truth_evidence §5.15, principle.
- **First-principles hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Primary metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-274` T-267 follow-up: UI finalization failure visibility - exit7 / finalization.json, no fake UNKNOWN

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `truth_evidence`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-382`, `T-407`. **Blocked by:** `T-267`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `RED_OR_FAIL_PRESENT`, `UNKNOWN_REMAINS`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=11; kinds=file:11; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** UI finalization visibility проверена на temp/mocked paths только.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-truth_evidence §5.15, principle.
- **First-principles hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Primary metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-279` E-0208 follow-up: opt-in B1 slot contract prompt + host adapter (default unchanged, no live calls)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `truth_evidence`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-006`. **Blocked by:** `T-278`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=17; kinds=file:15,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Opt-in slot contract не подключён к live pipeline и не выполнен на unseen parents.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-truth_evidence §5.15, principle.
- **First-principles hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Primary metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-290` BUG-024 P0 false-ready: raw DSML/tool markup or unexecuted read command marked PASS/ok (EXTERNAL-USE-1 U03/U04)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `truth_evidence`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-008`, `N-013`. **Blocked by:** `T-289`. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `RED_OR_FAIL_PRESENT`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=24; kinds=file:22,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Host finalization fix не изменяет sealed core/legacy accept path.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-truth_evidence §5.15, principle.
- **First-principles hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Primary metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-301` Owner-directed audit-first pass: trace D-103/D-104 + CELL-TOOLS-R1 into plan; audit capability/network/coding claims

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `truth_evidence`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-396`, `T-400`, `T-419`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`.
- **Evidence metadata:** records=19; kinds=file:17,test:2; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Audit-only task не реализует proposed capabilities.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-truth_evidence §5.15, principle.
- **First-principles hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Primary metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-302` AUDIT 2 - code/security factual audit of CELL-TOOLS-R1 claims (read-only)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `truth_evidence`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-396`, `T-419`, `T-424`. **Blocked by:** `T-301`. **Open questions:** нет.
- **Limitation classes:** `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=19; kinds=file:18,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Часть time-sensitive claims осталась unverified и local replay не был полностью green.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-truth_evidence §5.15, principle.
- **First-principles hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Primary metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-305` Audit 2 P0 fixes: head run_tool_g dispatch + HSJ3/HSJ2 docs + stale surfaces + matrix/guard notes + E-0126 local 4/6 triage

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `truth_evidence`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-396`, `T-419`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LOCAL_OR_TEMP_ONLY`, `NOT_IMPLEMENTED`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=17; kinds=file:16,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Docs/triage не реализуют head dispatch и sealed successor fix.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-truth_evidence §5.15, principle.
- **First-principles hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Primary metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-336` BUG: T-334 fix not in /ask response path - result rows still generic «Не понял задачу» (user-message.json correct)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `truth_evidence`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-013`, `T-382`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `LIVE_NOT_RUN`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=32; kinds=file:31,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Один live edge rerun не доказывает стабильность model behavior.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-truth_evidence §5.15, principle.
- **First-principles hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Primary metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-347` Independent acceptance: SUBMITTED → VERIFIED → ACCEPTED with separate verifier (design + slice)

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `truth_evidence`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-418`, `T-421`, `T-424`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `INDEPENDENT_REVIEW_MISSING`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=14; kinds=file:13,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Legacy finish смешивает submit/accept, actor strings не cryptographic identity.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-truth_evidence §5.15, principle.
- **First-principles hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Primary metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

#### Домен `governance_planning`

##### `T-103` D-101: вопросы-очередь, stuck-guard (3 одинаковых провала/нет нового числа), codegen worklist/AGENT_STATE

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `governance_planning`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-421`, `T-431`. **Blocked by:** `T-101`. **Open questions:** нет.
- **Limitation classes:** `INDEPENDENT_REVIEW_MISSING`, `LOCAL_OR_TEMP_ONLY`, `NOT_IMPLEMENTED`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=9; kinds=command:3,file:6; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Автономный scheduler и семантический stuck-guard не должны считаться закрытыми ранним CLI slice.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-governance_planning §5.16, principle.
- **First-principles hypothesis:** D-governance_planning §5.16, hypothesis для объекта заголовка.
- **Primary metric:** D-governance_planning §5.16, metric set; card baseline в P-01.
- **Kill criterion:** D-governance_planning §5.16, kill criterion.
- **Negative controls:** D-governance_planning §5.16, negative controls + limitation classes карточки.
- **Rollback:** D-governance_planning §5.16, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S15], [S22], [S86], [S63], [S23], [S14], [S56].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-304` AUDIT integration - merge all findings/ideas into plan, no silent discard

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `governance_planning`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `T-400`, `T-410`, `N-010`. **Blocked by:** `T-302`, `T-303`. **Open questions:** нет.
- **Limitation classes:** `RED_OR_FAIL_PRESENT`.
- **Evidence metadata:** records=15; kinds=file:14,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Integration plan требует проверки, что каждый idea имеет текущий disposition.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-governance_planning §5.16, principle.
- **First-principles hypothesis:** D-governance_planning §5.16, hypothesis для объекта заголовка.
- **Primary metric:** D-governance_planning §5.16, metric set; card baseline в P-01.
- **Kill criterion:** D-governance_planning §5.16, kill criterion.
- **Negative controls:** D-governance_planning §5.16, negative controls + limitation classes карточки.
- **Rollback:** D-governance_planning §5.16, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S15], [S22], [S86], [S63], [S23], [S14], [S56].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-307` Owner-gated measurement и inventory решений без новых powers

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `governance_planning`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-007`, `T-400`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `INDEPENDENT_REVIEW_MISSING`, `LIVE_NOT_RUN`, `LOCAL_OR_TEMP_ONLY`, `NOT_IMPLEMENTED`, `OWNER_GATE_REQUIRED`, `RED_OR_FAIL_PRESENT`, `SMALL_SAMPLE_OR_VARIANCE`, `UNKNOWN_REMAINS`.
- **Evidence metadata:** records=9; kinds=file:8,test:1; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** Live baseline NOT_RUN и rho не измерен.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-governance_planning §5.16, principle.
- **First-principles hypothesis:** D-governance_planning §5.16, hypothesis для объекта заголовка.
- **Primary metric:** D-governance_planning §5.16, metric set; card baseline в P-01.
- **Kill criterion:** D-governance_planning §5.16, kill criterion.
- **Negative controls:** D-governance_planning §5.16, negative controls + limitation classes карточки.
- **Rollback:** D-governance_planning §5.16, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S15], [S22], [S86], [S63], [S23], [S14], [S56].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

##### `T-362` Agent Environment R0 Phase 0: coverage audit, call graph, authoritative writers and T-*/tq-* identity/dependency reconciliation

- **Origin, status, verdict:** archive; done; PASS.
- **Domain and disposition:** `governance_planning`; `FOLLOW_UP_REQUIRED_HISTORICAL`.
- **Canonical IDs:** `N-010`, `T-364`, `T-398`. **Blocked by:** нет. **Open questions:** нет.
- **Limitation classes:** `CI_LIMITED`, `LIVE_NOT_RUN`, `OWNER_GATE_REQUIRED`, `VISUAL_OR_DOCS_ONLY`.
- **Evidence metadata:** records=4; kinds=file:4; CI=0; digest=1; independent_rerun=0.
- **Why this disposition:** R0 audit выявил absent identity/dependency/raw-before-LLM и concurrency gaps.
- **Agent assignment:** A-FOLLOWUP.
- **Dependencies:** canonical и blocked_by выше; additional=нет.
- **Owner gate:** G-HIST.
- **First principle:** D-governance_planning §5.16, principle.
- **First-principles hypothesis:** D-governance_planning §5.16, hypothesis для объекта заголовка.
- **Primary metric:** D-governance_planning §5.16, metric set; card baseline в P-01.
- **Kill criterion:** D-governance_planning §5.16, kill criterion.
- **Negative controls:** D-governance_planning §5.16, negative controls + limitation classes карточки.
- **Rollback:** D-governance_planning §5.16, rollback.
- **Prereg:** P-01; card baseline, arms, sample, caps, stop conditions и evidence digests фиксируются до прогона.
- **Evidence required:** E-01 + raw results, negative-control outcomes, limitations и independent acceptance.
- **External sources:** [S15], [S22], [S86], [S63], [S23], [S14], [S56].
- **Dispatchable now:** `false`; audit-only rule в §2, не claim/activation/live/board permission.

## 8. Не-action исторический регистр

Эти записи не получают новый dispatch и искусственную гипотезу только для шаблона. Их scope, verdict и limitations остаются историческими. Alias не является независимой задачей. T-432 остаётся закрытым intake, но его identifier collision требует N-010.

| ID | Sanitized title | Origin | Status | Verdict | Domain | Disposition | Canonical | Граница |
|---|---|---|---|---|---|---|---|---|
| T-102 | D-101: перенести активную lab-очередь на taskboard/вердикты (по решению владельца; legacy не переписывать) | archive | done | PASS | governance_planning | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-114 | D-71/G2: rough-10 после BUG-015/016 - 9 PASS + известный #9 blocked (6.9с, без reset/UNKNOWN) | archive | done | PASS | research_evaluation | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-127 | D-85/task-66: UI-панель «Модули» - журнал последних действий (ui-module-actions.jsonl), read-only, без prompt/секретов; тесты/скриншот | archive | done | PASS | storage_logging_observability | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-129 | D-92/T-126 follow-up: CI allowlist - легализовать синтетический generic_secret в tests/cell_forge_cases.py, вернуть gates/негативы в зелёный | archive | done | PASS | release_supply_chain_provenance | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-131 | D-92 lead-cycle: общая проверка готовности в каждом цикле - root/lab/board/UI/активный GUI + отчёт и правило | archive | done | PASS | governance_planning | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-132 | CI fix: убрать абсолютные пути чекаутов из lead_cycle | archive | done | PASS | release_supply_chain_provenance | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-136 | D-92/T-131 fix: lead-cycle UI freshness по mtime исходников, а не по времени коммита; убрать false positive T-135 | archive | done | PASS | truth_evidence | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-145 | D-92: README/архитектурный контур - гражданин-ячейка, правовые части, API provider, GAS/GOS/GUS; текущая цель vs глобальная; docs/LAW-AND-CELLS.md | archive | done | PASS | p2p_interoperability | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-147 | D-92/T-145 correction: текущая ячейка = один гражданин; Domus/household не базовый тип; Union/Charter - будущий слой; обновить README/LAW/API/CITIZEN/GAS proposal и GOAL | archive | done | PASS | coordination_organization | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-148 | D-92/M7/M32: подробное сообщение GAS/GOS/GUS - кто мы/кто они, несостыковки, потенциал, repo-координация; citizen cell vs GAS/GOS/GUS | archive | done | PASS | p2p_interoperability | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-150 | D-92: coordination/ - папка обмена herness↔GAS/GOS/GUS, инструкция, lead-cycle авто-чтение inbox; первое приближение | archive | done | PASS | p2p_interoperability | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-151 | D-92: research/design - план-чеклист и полоса активности в herness (DSH todo_write; board-планы; D-38; научные ориентиры); без кода | archive | done | PASS | ui_hci_accessibility | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-153 | D-92/CI: починить link-gate после T-142/T-150/T-235/T-240 - root-relative ссылки pilot/coordination, API deed, RECOVERY/SELF-EXTENSION future paths; CI green | archive | done | PASS | release_supply_chain_provenance | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-156 | D-92/QA BUG-019: TOOL после преамбулы не исполнялся + ложный PASS; parser fix+тесты | archive | done | PASS | truth_evidence | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-158 | D-92/QA BUG-021: accept-run preflight FAIL - $criteriaPath до определения → --criteria expected one argument | archive | done | PASS | coding_workbench | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-159 | License и owner decisions: зафиксировать принятые решения | archive | done | PASS | governance_planning | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-160 | D-92: стандартный ask-user в herness - встроенный инструмент + неблокирующие карточки в чате; варианты/свой ответ; ответы позже (batch); owner-gated | archive | done | PASS | ui_hci_accessibility | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-161 | T-160 follow-up (room-ui): ask-user UI roundtrip + live refresh on temp | archive | done | PASS | ui_hci_accessibility | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-163 | T-161 follow-up (room-ui): fix UI CI on Windows bin tests | archive | done | PASS | release_supply_chain_provenance | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-165 | Root readiness: rebuild/deep after docs+T-163/T-164; resolve rebuild guard without deleting pending intake | archive | done | PASS | release_supply_chain_provenance | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-166 | UI deploy preflight 928b011: full tests, temp screenshots, candidate build; no active deploy | archive | done | PASS | release_supply_chain_provenance | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-169 | Root readiness after T-168: rebuild/deep; investigate a00f903 CI C-0147 | archive | done | PASS | release_supply_chain_provenance | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-173 | UI deploy-preflight after T-170: candidate build/tests/hashes on 6d1b6a1 (no deploy) | archive | done | PASS | release_supply_chain_provenance | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-174 | Root readiness after T-170/T-172: rebuild/deep; verify addcae7 CI and pending intake | archive | done | PASS | release_supply_chain_provenance | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-177 | UI deploy-preflight after T-176: текущий UI d9d486e, candidate/hashes (no deploy) | archive | done | PASS | release_supply_chain_provenance | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-179 | Post-deploy G3 UI smoke: active GUI 8048 / d9d486e (no CUA bypass) | archive | done | PASS | ui_hci_accessibility | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-184 | Active-window visual smoke: использование owner-approved restart/in-app screenshot (T-181 unblocked path) | archive | done | PASS | ui_hci_accessibility | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-187 | BUG-022 triage: r-missing-file PASS→FAIL/blocked в rough-10 (T-186) | archive | done | PASS | truth_evidence | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-188 | BUG-022 rubric: honest blocked/clarify for r-missing-file (prereg + negative controls) | archive | done | PASS | research_evaluation | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-191 | UI docs sync after T-184: UI-REVIEW/STATE/открытые UI-дефекты (без deploy) | archive | done | PASS | ui_hci_accessibility | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-258 | T-257 CI integration: authorize new loopmod pin via proper W03/W18 successor, no gate weakening | archive | done | PASS | release_supply_chain_provenance | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-259 | Audit 17.12-3 P1: strict numeric count + answer vs evidence - test must enforce its own requirement | archive | done | PASS | truth_evidence | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-260 | Audit 17.12-3 P2: UI live stream can miss equal/longer overwrite or done-before-stop | archive | done | PASS | durable_state_recovery | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-276 | Ops bug: build_room --check leaves room-check.ok not strictly newer than acc.img → fast root readiness fails | archive | done | PASS | release_supply_chain_provenance | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-277 | BUG-023 P0: E2E regression after T-274/T-276 - all tasks FAIL/error calls0; isolate & fix | archive | done | PASS | research_evaluation | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-282 | OPT-025 investigate r-typo-short extra call (1→2) in fresh rough-10 after T-264/T-277 | archive | done | PASS | research_evaluation | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-283 | ISSUES register audit: verify remaining BUG-003/006/007/009 statuses and close stale fixed ones honestly | archive | done | PASS | truth_evidence | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-284 | BUG-014 activation: enable opt-in orphan recovery hook on active root/GUI with active-guard + verify | archive | done | PASS | durable_state_recovery | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-291 | Deploy BUG-024 host false-ready fix to active GUI under active-guard + verify startup/hook | archive | done | PASS | release_supply_chain_provenance | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-296 | Activate T-295 calls-metric host fix on active room_ui under active-guard (preserve orphan hook), verify | archive | done | PASS | release_supply_chain_provenance | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-333 | CI flake: test_bridge shutdown(SHUT_WR) ENOTCONN after server close - make harness robust | archive | done | PASS | release_supply_chain_provenance | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-341 | D-136 UI-impact gate: ui_impact/ui_note on new tasks, lead_cycle fail on unknown, ui_evidence for yes at close; human-mediated shell testing policy | archive | done | PASS | truth_evidence | CLOSED_SCOPE_HISTORICAL | нет | Задача закрыта в заявленном узком scope; limitations остаются частью записи и не превращаются автоматически в новую задачу. |
| T-358 | [MERGED -> T-383] Main-screen navigation: 3 top-level buttons Задачи / Знания / Входящие; remove crowded left expandable sidebar (D-142) | current | blocked | нет | ui_hci_accessibility | ALIAS_DO_NOT_DISPATCH | `T-383` | Merged alias не является независимой задачей. |
| T-369 | [MERGED -> T-390] Reproducible UI source snapshots/patches for archived herness-ui-rs commits (67ffc3e and related) in evidence (audit P0) | current | blocked | нет | release_supply_chain_provenance | ALIAS_DO_NOT_DISPATCH | `T-390` | Merged alias не является независимой задачей. |
| T-373 | [MERGED -> T-359] Agent naturalness exam prereg: fresh executor with state+unread+legal_moves only, planted packet, protocol weight, kill criteria (T-359 core) | current | blocked | нет | research_evaluation | ALIAS_DO_NOT_DISPATCH | `T-359` | Merged alias не является независимой задачей. |
| T-375 | [MERGED -> T-381] UI P1/P2 fixes: scroll/overflow affordances (VF-343-2/-3/-6), active tab visibility (VF-343-5), narrow Goal Map hint/zoom verify (VF-343-1) | current | blocked | нет | ui_hci_accessibility | ALIAS_DO_NOT_DISPATCH | `T-381`, `N-010` | Не dispatch по merged alias. Сначала через N-010 сверить scope scroll/tabs с canonical T-381, который явно оставил этот scope нетронутым. |
| T-388 | [MERGED -> T-378] UI P2 composer focus/border contrast: FOCUS 2px, TEXT_CAPTION on S3, focus vs nonfocus 1.5, blended style-variable tests | current | blocked | нет | ui_hci_accessibility | ALIAS_DO_NOT_DISPATCH | `T-378` | Merged alias не является независимой задачей. |
| T-389 | [MERGED -> T-377] UI style gate artifact integration + P1/P2/P3 patches: theme blended contrast, composer relief contract, primary_btn galley; nightly→CI after fixes | current | blocked | нет | ui_hci_accessibility | ALIAS_DO_NOT_DISPATCH | `T-377` | Merged alias не является независимой задачей. |
| T-432 | Intake предыдущего внешнего аудита и crosswalk находок | current | done | PASS | truth_evidence | CLOSED_SCOPE | `T-433`, `T-434`, `T-435`, `T-436`, `N-010` | Сохранить закрытый intake только в его узком scope. Перед любым dispatch разрешить через N-010 collision с документом autodispatch, который использует тот же identifier для другой работы; crosswalk вести на T-433..T-436. |

## 9. Questions, registry, adoptions, deferred lanes и legacy aliases

### 9.1. Все 53 questions

Raw question и answer не воспроизводятся. Open status сам по себе не доказывает актуальность owner question.

| Question | Task | Status | Stale with done/PASS | Domain | Disposition | Canonical | Action refs |
|---|---|---|---|---|---|---|---|
| Q-0001 | T-201 | open | False | coordination_organization | OPEN_OWNER_GATE | `T-201` | `T-201` |
| Q-0002 | T-202 | open | False | ui_hci_accessibility | OPEN_OWNER_GATE | `T-202` | `T-202` |
| Q-0003 | T-203 | open | False | inference_performance_small_models | OPEN_OWNER_GATE | `T-203` | `T-203` |
| Q-0004 | T-204 | open | False | memory_knowledge_context | OPEN_OWNER_GATE | `T-204` | `T-204` |
| Q-0005 | T-205 | open | False | p2p_interoperability | OPEN_OWNER_GATE | `T-205` | `T-205` |
| Q-0006 | T-206 | open | False | research_evaluation | OPEN_OWNER_GATE | `T-206` | `T-206` |
| Q-0007 | T-207 | open | False | formal_verification_policy | OPEN_OWNER_GATE | `T-207` | `T-207` |
| Q-0008 | T-208 | open | False | p2p_interoperability | OPEN_OWNER_GATE | `T-208`, `N-011` | `T-208` |
| Q-0009 | T-209 | open | False | sandbox_security_identity | OPEN_OWNER_GATE | `T-209`, `N-011` | `T-209` |
| Q-0010 | T-210 | open | False | ui_hci_accessibility | OPEN_OWNER_GATE | `T-210` | `T-210` |
| Q-0011 | T-211 | open | False | ui_hci_accessibility | OPEN_OWNER_GATE | `T-211` | `T-211` |
| Q-0012 | T-212 | open | False | formal_verification_policy | OPEN_OWNER_GATE | `T-212` | `T-212` |
| Q-0013 | T-213 | open | False | coordination_organization | OPEN_OWNER_GATE | `T-213` | `T-213` |
| Q-0014 | T-214 | open | False | p2p_interoperability | OPEN_OWNER_GATE | `T-214` | `T-214` |
| Q-0015 | T-215 | open | False | coordination_organization | OPEN_OWNER_GATE | `T-215` | `T-215` |
| Q-0016 | T-216 | open | False | coordination_organization | OPEN_OWNER_GATE | `T-216` | `T-216` |
| Q-0017 | T-217 | open | False | coordination_organization | OPEN_OWNER_GATE | `T-217` | `T-217` |
| Q-0018 | T-218 | open | False | ui_hci_accessibility | OPEN_OWNER_GATE | `T-218` | `T-218` |
| Q-0019 | T-219 | open | False | memory_knowledge_context | OPEN_OWNER_GATE | `T-219` | `T-219` |
| Q-0020 | T-220 | open | False | research_evaluation | OPEN_OWNER_GATE | `T-220`, `N-007` | `T-220` |
| Q-0021 | T-221 | open | False | sandbox_security_identity | OPEN_OWNER_GATE | `T-221`, `N-007` | `T-221` |
| Q-0022 | T-222 | open | False | coordination_organization | OPEN_OWNER_GATE | `T-222` | `T-222` |
| Q-0023 | T-223 | open | False | inference_performance_small_models | OPEN_OWNER_GATE | `T-223` | `T-223` |
| Q-0024 | T-224 | open | False | sandbox_security_identity | OPEN_OWNER_GATE | `T-224` | `T-224` |
| Q-0025 | T-225 | open | False | ui_hci_accessibility | OPEN_OWNER_GATE | `T-225` | `T-225` |
| Q-0026 | T-226 | open | False | ui_hci_accessibility | OPEN_OWNER_GATE | `T-226` | `T-226` |
| Q-0027 | T-227 | open | False | coordination_organization | OPEN_OWNER_GATE | `T-227` | `T-227` |
| Q-0028 | T-228 | open | False | research_evaluation | OPEN_OWNER_GATE | `T-228`, `N-004` | `T-228` |
| Q-0029 | T-229 | open | False | governance_planning | OPEN_OWNER_GATE | `T-229` | `T-229` |
| Q-0030 | T-230 | open | False | sandbox_security_identity | OPEN_OWNER_GATE | `T-230` | `T-230` |
| Q-0031 | T-231 | open | False | ui_hci_accessibility | OPEN_OWNER_GATE | `T-231` | `T-231` |
| Q-0032 | T-232 | open | False | coordination_organization | OPEN_OWNER_GATE | `T-232` | `T-232` |
| Q-0033 | T-233 | open | False | inference_performance_small_models | OPEN_OWNER_GATE | `T-233`, `N-007` | `T-233` |
| Q-0034 | T-234 | open | False | inference_performance_small_models | OPEN_OWNER_GATE | `T-234` | `T-234` |
| Q-0035 | T-235 | open | True | durable_state_recovery | STALE_OPEN_QUESTION_RECONCILE | `T-235`, `N-001`, `N-010` | `T-235`, `N-010` |
| Q-0036 | T-236 | open | False | release_supply_chain_provenance | OPEN_OWNER_GATE | `T-236` | `T-236` |
| Q-0037 | T-237 | open | False | memory_knowledge_context | OPEN_OWNER_GATE | `T-237` | `T-237` |
| Q-0038 | T-238 | open | False | durable_state_recovery | OPEN_OWNER_GATE | `T-238` | `T-238` |
| Q-0039 | T-239 | open | False | durable_state_recovery | OPEN_OWNER_GATE | `T-239` | `T-239` |
| Q-0040 | T-240 | open | True | sandbox_security_identity | STALE_OPEN_QUESTION_RECONCILE | `T-240`, `T-226`, `T-227`, `T-241`, `T-242`, `N-010` | `T-240`, `N-010` |
| Q-0041 | T-241 | open | False | formal_verification_policy | OPEN_OWNER_GATE | `T-241` | `T-241` |
| Q-0042 | T-242 | open | False | formal_verification_policy | OPEN_OWNER_GATE | `T-242` | `T-242` |
| Q-0043 | T-243 | open | False | inference_performance_small_models | OPEN_OWNER_GATE | `T-243`, `N-007` | `T-243` |
| Q-0044 | T-244 | open | False | storage_logging_observability | OPEN_OWNER_GATE | `T-244` | `T-244` |
| Q-0045 | T-245 | open | False | formal_verification_policy | OPEN_OWNER_GATE | `T-245` | `T-245` |
| Q-0046 | T-246 | open | False | ui_hci_accessibility | OPEN_OWNER_GATE | `T-246` | `T-246` |
| Q-0047 | T-247 | open | False | coordination_organization | OPEN_OWNER_GATE | `T-247` | `T-247` |
| Q-0048 | T-248 | open | False | storage_logging_observability | OPEN_OWNER_GATE | `T-248` | `T-248` |
| Q-0049 | T-249 | open | False | formal_verification_policy | OPEN_OWNER_GATE | `T-249` | `T-249` |
| Q-0050 | T-250 | open | False | formal_verification_policy | OPEN_OWNER_GATE | `T-250` | `T-250` |
| Q-0051 | T-251 | open | False | sandbox_security_identity | OPEN_OWNER_GATE | `T-251` | `T-251` |
| Q-0052 | T-252 | open | True | coding_workbench | STALE_OPEN_QUESTION_RECONCILE | `T-252`, `N-005`, `T-414`, `T-420`, `N-010` | `T-252`, `N-010` |
| Q-0053 | T-253 | open | False | coding_workbench | OPEN_OWNER_GATE | `T-253` | `T-253` |

### 9.2. Все 213 registry records

Raw registry title, hypothesis и note не воспроизводятся. Общий owner gate: running/open/case требует reconciliation и evidence, не считается активным выполнением; historical records не dispatch.

| Registry | Status | Domain | Disposition | Canonical | Action refs |
|---|---|---|---|---|---|
| E-0001 | retro | governance_planning | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0002 | retro | governance_planning | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0003 | retro | governance_planning | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0004 | case | governance_planning | REGISTRY_STALE_RECONCILE | `N-007`, `T-400`, `N-010` | `N-010`, `N-007` |
| E-0005 | closed | governance_planning | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0006 | closed | governance_planning | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0007 | case | governance_planning | REGISTRY_STALE_RECONCILE | `T-421`, `T-431`, `N-010` | `N-010` |
| E-0008 | closed | governance_planning | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0009 | case | time_transparency_identity | REGISTRY_STALE_RECONCILE | `N-007`, `T-400`, `N-010` | `N-010`, `N-007` |
| E-0010 | closed | governance_planning | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0011 | case | coding_workbench | REGISTRY_STALE_RECONCILE | `T-406`, `T-424`, `N-010` | `N-010` |
| E-0012 | closed | governance_planning | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0013 | closed | governance_planning | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0014 | closed | governance_planning | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0015 | closed | web_browser_network | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0016 | closed | governance_planning | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0017 | closed | truth_evidence | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0018 | closed | coding_workbench | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0019 | closed | durable_state_recovery | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0020 | closed | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0021 | closed | truth_evidence | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0022 | closed | sandbox_security_identity | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0023 | closed | truth_evidence | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0024 | retro | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0025 | closed | release_supply_chain_provenance | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0026 | retro | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0027 | closed | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0028 | closed | coding_workbench | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0029 | closed | inference_performance_small_models | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0030 | closed | coding_workbench | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0031 | closed | sandbox_security_identity | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0032 | closed | sandbox_security_identity | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0033 | retro | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0034 | retro | coding_workbench | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0035 | closed | sandbox_security_identity | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0036 | closed | sandbox_security_identity | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0037 | closed | web_browser_network | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0038 | closed | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0039 | closed | sandbox_security_identity | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0040 | closed | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0041 | closed | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0042 | closed | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0043 | closed | sandbox_security_identity | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0044 | closed | coding_workbench | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0045 | closed | coding_workbench | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0047 | closed | web_browser_network | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0046 | closed | web_browser_network | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0048 | closed | web_browser_network | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0049 | closed | sandbox_security_identity | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0050 | closed | storage_logging_observability | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0051 | closed | storage_logging_observability | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0052 | closed | time_transparency_identity | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0053 | closed | storage_logging_observability | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0054 | closed | storage_logging_observability | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0055 | closed | storage_logging_observability | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0056 | closed | durable_state_recovery | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0057 | closed | storage_logging_observability | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0058 | closed | sandbox_security_identity | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0059 | closed | storage_logging_observability | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0060 | closed | storage_logging_observability | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0061 | closed | storage_logging_observability | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0062 | closed | storage_logging_observability | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0063 | closed | storage_logging_observability | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0064 | closed | storage_logging_observability | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0065 | closed | storage_logging_observability | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0066 | closed | research_evaluation | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0067 | closed | research_evaluation | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0068 | closed | truth_evidence | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0069 | closed | truth_evidence | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0070 | closed | truth_evidence | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0071 | closed | governance_planning | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0072 | closed | governance_planning | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0073 | closed | coding_workbench | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0074 | closed | governance_planning | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0075 | closed | research_evaluation | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0076 | closed | research_evaluation | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0077 | closed | release_supply_chain_provenance | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0078 | closed | coding_workbench | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0079 | closed | coding_workbench | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0080 | closed | release_supply_chain_provenance | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0081 | closed | release_supply_chain_provenance | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0082 | closed | release_supply_chain_provenance | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0083 | closed | release_supply_chain_provenance | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0084 | closed | release_supply_chain_provenance | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0085 | closed | release_supply_chain_provenance | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0086 | closed | research_evaluation | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0087 | closed | coding_workbench | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0088 | closed | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0089 | closed | coding_workbench | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0090 | closed | release_supply_chain_provenance | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0091 | closed | release_supply_chain_provenance | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0092 | closed | coding_workbench | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0093 | closed | coding_workbench | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0094 | closed | research_evaluation | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0095 | closed | research_evaluation | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0096 | closed | truth_evidence | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0097 | closed | research_evaluation | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0098 | closed | governance_planning | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0099 | closed | research_evaluation | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0100 | closed | research_evaluation | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0101 | closed | governance_planning | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0102 | closed | truth_evidence | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0105 | closed | research_evaluation | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0106 | closed | research_evaluation | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0107 | closed | coordination_organization | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0108 | closed | research_evaluation | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0109 | closed | release_supply_chain_provenance | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0110 | closed | coding_workbench | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0111 | closed | research_evaluation | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0112 | closed | release_supply_chain_provenance | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0113 | closed | sandbox_security_identity | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0103 | closed | governance_planning | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0114 | closed | governance_planning | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0104 | closed | sandbox_security_identity | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0115 | closed | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0116 | closed | storage_logging_observability | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0117 | closed | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0118 | closed | storage_logging_observability | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0119 | closed | coding_workbench | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0120 | closed | truth_evidence | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0121 | closed | research_evaluation | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0122 | closed | governance_planning | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0123 | closed | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0124 | closed | research_evaluation | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0125 | closed | governance_planning | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0126 | closed | truth_evidence | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0127 | closed | truth_evidence | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0128 | closed | governance_planning | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0129 | closed | release_supply_chain_provenance | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0130 | closed | research_evaluation | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0131 | closed | governance_planning | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0132 | closed | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0133 | closed | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0134 | closed | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0135 | closed | coding_workbench | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0136 | closed | release_supply_chain_provenance | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0137 | closed | storage_logging_observability | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0138 | closed | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0139 | closed | truth_evidence | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0140 | closed | durable_state_recovery | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0141 | closed | research_evaluation | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0142 | closed | research_evaluation | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0143 | closed | research_evaluation | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0144 | closed | research_evaluation | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0145 | closed | governance_planning | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0146 | closed | coding_workbench | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0147 | closed | release_supply_chain_provenance | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0148 | closed | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0149 | closed | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0150 | closed | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0151 | closed | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0152 | closed | storage_logging_observability | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0153 | closed | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0154 | closed | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0155 | closed | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0156 | closed | storage_logging_observability | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0157 | closed | governance_planning | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0158 | closed | storage_logging_observability | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0159 | closed | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0160 | closed | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0161 | closed | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0162 | closed | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0163 | closed | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0164 | closed | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0165 | closed | ui_hci_accessibility | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0166 | closed | coding_workbench | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0167 | closed | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0168 | closed | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0169 | closed | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0170 | closed | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0171 | closed | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0172 | closed | governance_planning | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0173 | closed | formal_verification_policy | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0174 | running | sandbox_security_identity | REGISTRY_STALE_RECONCILE | `T-205`, `T-207`, `T-242`, `N-010` | `N-010` |
| E-0175 | closed | truth_evidence | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0176 | closed | coding_workbench | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0177 | closed | governance_planning | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0178 | closed | governance_planning | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0179 | closed | governance_planning | HISTORICAL_NO_DISPATCH | нет | нет |
| E-033 | closed | inference_performance_small_models | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0180 | closed | inference_performance_small_models | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0181 | closed | governance_planning | HISTORICAL_NO_DISPATCH | нет | нет |
| E-037 | running | inference_performance_small_models | REGISTRY_STALE_RECONCILE | `T-223`, `T-234`, `T-243`, `N-010` | `N-010` |
| E-0182 | running | release_supply_chain_provenance | REGISTRY_STALE_RECONCILE | `T-223`, `T-234`, `N-010` | `N-010` |
| E-0183 | running | release_supply_chain_provenance | REGISTRY_STALE_RECONCILE | `T-223`, `T-234`, `N-010` | `N-010` |
| E-0184 | running | release_supply_chain_provenance | REGISTRY_STALE_RECONCILE | `T-223`, `T-234`, `N-010` | `N-010` |
| E-0185 | running | release_supply_chain_provenance | REGISTRY_STALE_RECONCILE | `T-223`, `T-234`, `N-010` | `N-010` |
| E-0188 | running | governance_planning | REGISTRY_STALE_RECONCILE | `T-223`, `T-234`, `N-010` | `N-010` |
| E-0189 | running | governance_planning | REGISTRY_STALE_RECONCILE | `T-223`, `T-234`, `N-010` | `N-010` |
| E-0190 | running | time_transparency_identity | REGISTRY_STALE_RECONCILE | `T-223`, `T-234`, `N-010` | `N-010` |
| E-0191 | running | time_transparency_identity | REGISTRY_STALE_RECONCILE | `T-223`, `T-234`, `N-010` | `N-010` |
| E-038 | running | inference_performance_small_models | REGISTRY_STALE_RECONCILE | `T-233`, `T-243`, `N-010` | `N-010` |
| E-0192 | running | time_transparency_identity | REGISTRY_STALE_RECONCILE | `N-004`, `N-010` | `N-010`, `N-004` |
| E-0193 | running | release_supply_chain_provenance | REGISTRY_STALE_RECONCILE | `N-004`, `N-010` | `N-010`, `N-004` |
| E-0194 | running | release_supply_chain_provenance | REGISTRY_STALE_RECONCILE | `N-004`, `N-006`, `N-010` | `N-010`, `N-004`, `N-006` |
| E-0195 | running | inference_performance_small_models | REGISTRY_STALE_RECONCILE | `T-233`, `T-243`, `N-010` | `N-010` |
| E-0196 | running | research_evaluation | REGISTRY_STALE_RECONCILE | `T-220`, `N-013`, `N-010` | `N-010`, `N-013` |
| E-0197 | running | governance_planning | REGISTRY_STALE_RECONCILE | `N-004`, `N-013`, `N-010` | `N-010`, `N-004`, `N-013` |
| E-0198 | open | truth_evidence | REGISTRY_STALE_RECONCILE | `T-257`, `T-424`, `N-010` | `N-010` |
| E-0199 | running | truth_evidence | REGISTRY_STALE_RECONCILE | `T-257`, `T-424`, `N-010` | `N-010` |
| E-0200 | running | truth_evidence | REGISTRY_STALE_RECONCILE | `T-257`, `T-258`, `T-424`, `N-010` | `N-010` |
| E-0201 | running | truth_evidence | REGISTRY_STALE_RECONCILE | `T-257`, `T-258`, `T-424`, `N-010` | `N-010` |
| E-0202 | open | research_evaluation | REGISTRY_STALE_RECONCILE | `T-262`, `T-414`, `N-010` | `N-010` |
| E-0203 | running | governance_planning | REGISTRY_STALE_RECONCILE | `T-262`, `T-414`, `N-010` | `N-010` |
| E-0204 | running | release_supply_chain_provenance | REGISTRY_STALE_RECONCILE | `T-262`, `T-414`, `N-010` | `N-010` |
| E-0205 | running | truth_evidence | REGISTRY_STALE_RECONCILE | `T-264`, `N-013`, `N-010` | `N-010`, `N-013` |
| E-0206 | running | truth_evidence | REGISTRY_STALE_RECONCILE | `T-264`, `N-013`, `N-010` | `N-010`, `N-013` |
| E-0207 | running | release_supply_chain_provenance | REGISTRY_STALE_RECONCILE | `T-264`, `N-013`, `N-010` | `N-010`, `N-013` |
| E-0208 | running | research_evaluation | REGISTRY_STALE_RECONCILE | `N-006`, `N-010` | `N-010`, `N-006` |
| E-0209 | closed | inference_performance_small_models | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0210 | closed | inference_performance_small_models | HISTORICAL_NO_DISPATCH | нет | нет |
| E-0211 | open | inference_performance_small_models | REGISTRY_STALE_RECONCILE | `T-233`, `T-243`, `N-010` | `N-010` |
| E-0212 | closed | p2p_interoperability | HISTORICAL_NO_DISPATCH | нет | нет |

### 9.3. Все 45 adoption records

| Adoption | Status | Sanitized title | Domain | Disposition | Canonical | Action refs |
|---|---|---|---|---|---|---|
| A-0001 | adopted | Adoption record A-0001; raw mechanism не воспроизводится в Zone A | governance_planning | ADOPTED_HISTORICAL_WITH_LATER_NOTES | нет | нет |
| A-0002 | adopted | Adoption record A-0002; raw mechanism не воспроизводится в Zone A | governance_planning | ADOPTED_HISTORICAL_WITH_LATER_NOTES | нет | нет |
| A-0003 | adopted | Adoption record A-0003; raw mechanism не воспроизводится в Zone A | research_evaluation | ADOPTED_HISTORICAL_WITH_LATER_NOTES | нет | нет |
| A-0004 | adopted | Adoption record A-0004; raw mechanism не воспроизводится в Zone A | governance_planning | ADOPTED_HISTORICAL_WITH_LATER_NOTES | нет | нет |
| A-0005 | adopted | Adoption record A-0005; raw mechanism не воспроизводится в Zone A | governance_planning | ADOPTED_HISTORICAL_WITH_LATER_NOTES | нет | нет |
| A-0006 | rejected | Prompt-only подсказка о тупике, rejected в пользу механизмного счётчика | research_evaluation | REJECTED_DO_NOT_REVIVE | `T-228`, `N-004` | `T-228`, `N-004` |
| A-0007 | planned | Clarify как отдельный шаг после тупика | coordination_organization | PLANNED_CROSSWALK_REQUIRED | `T-418`, `T-359`, `T-372` | `T-418`, `T-359`, `T-372`, `T-421`, `N-010` |
| A-0008 | adopted | Adoption record A-0008; raw mechanism не воспроизводится в Zone A | research_evaluation | ADOPTED_HISTORICAL_WITH_LATER_NOTES | нет | нет |
| A-0009 | adopted | Adoption record A-0009; raw mechanism не воспроизводится в Zone A | release_supply_chain_provenance | ADOPTED_HISTORICAL_WITH_LATER_NOTES | нет | нет |
| A-0010 | adopted | Adoption record A-0010; raw mechanism не воспроизводится в Zone A | governance_planning | ADOPTED_HISTORICAL_WITH_LATER_NOTES | нет | нет |
| A-0011 | planned | Напоминание об остатке шагов как сигнал, не как обрыв | research_evaluation | PLANNED_CROSSWALK_REQUIRED | `T-228`, `T-233`, `N-004` | `T-228`, `T-233`, `N-004`, `N-007`, `N-013` |
| A-0012 | planned | Dev-комната с toolchain внутри изоляции | coding_workbench | PLANNED_CROSSWALK_REQUIRED | `T-316`, `T-227`, `N-005` | `T-316`, `T-227`, `N-005` |
| A-0013 | planned | Замороженный held-out набор до self-hosting | research_evaluation | PLANNED_CROSSWALK_REQUIRED | `T-220`, `T-315`, `N-007` | `T-220`, `T-315`, `N-007`, `N-013` |
| A-0014 | planned | Разделять молчание, отказ и DONE без опоры | truth_evidence | PLANNED_CROSSWALK_REQUIRED | `T-417`, `T-424`, `N-013` | `T-417`, `T-424`, `N-013`, `N-014` |
| A-0015 | adopted | Adoption record A-0015; raw mechanism не воспроизводится в Zone A | research_evaluation | ADOPTED_HISTORICAL_WITH_LATER_NOTES | нет | нет |
| A-0016 | planned | Исторический контекст других агентов с privacy gate | memory_knowledge_context | PLANNED_CROSSWALK_REQUIRED | `T-208`, `T-220`, `N-007` | `T-208`, `T-220`, `N-007`, `T-360`, `N-010` |
| A-0017 | planned | Детектор застоя по новизне данных | research_evaluation | PLANNED_CROSSWALK_REQUIRED | `T-228`, `N-004` | `T-228`, `N-004`, `N-007`, `N-013` |
| A-0018 | planned | Источник ответа в DONE с проверяемой ссылкой | truth_evidence | PLANNED_CROSSWALK_REQUIRED | `T-424`, `T-256`, `T-257` | `T-424`, `T-256`, `T-257`, `N-013`, `N-014` |
| A-0019 | adopted | Adoption record A-0019; raw mechanism не воспроизводится в Zone A | coding_workbench | ADOPTED_HISTORICAL_WITH_LATER_NOTES | нет | нет |
| A-0021 | adopted | Adoption record A-0021; raw mechanism не воспроизводится в Zone A | governance_planning | ADOPTED_HISTORICAL_WITH_LATER_NOTES | нет | нет |
| A-0022 | adopted | Adoption record A-0022; raw mechanism не воспроизводится в Zone A | governance_planning | ADOPTED_HISTORICAL_WITH_LATER_NOTES | нет | нет |
| A-0023 | adopted | Adoption record A-0023; raw mechanism не воспроизводится в Zone A | truth_evidence | ADOPTED_HISTORICAL_WITH_LATER_NOTES | нет | нет |
| A-0024 | adopted | Adoption record A-0024; raw mechanism не воспроизводится в Zone A | governance_planning | ADOPTED_HISTORICAL_WITH_LATER_NOTES | нет | нет |
| A-0025 | adopted | Adoption record A-0025; raw mechanism не воспроизводится в Zone A | governance_planning | ADOPTED_HISTORICAL_WITH_LATER_NOTES | нет | нет |
| A-0026 | adopted | Adoption record A-0026; raw mechanism не воспроизводится в Zone A | governance_planning | ADOPTED_HISTORICAL_WITH_LATER_NOTES | нет | нет |
| A-0027 | planned | Ответ получен инструментом, но ещё не принят | truth_evidence | PLANNED_CROSSWALK_REQUIRED | `T-417`, `T-424`, `N-013` | `T-417`, `T-424`, `N-013`, `N-014` |
| A-0028 | adopted | Adoption record A-0028; raw mechanism не воспроизводится в Zone A | governance_planning | ADOPTED_HISTORICAL_WITH_LATER_NOTES | нет | нет |
| A-0029 | planned | Сверка числа требует завершённого прогона | research_evaluation | PLANNED_CROSSWALK_REQUIRED | `T-335`, `T-424`, `N-013` | `T-335`, `T-424`, `N-013`, `N-007` |
| A-0030 | adopted | Adoption record A-0030; raw mechanism не воспроизводится в Zone A | storage_logging_observability | ADOPTED_HISTORICAL_WITH_LATER_NOTES | нет | нет |
| A-0031 | planned | Режимы план, автономное выполнение и долгосрочная цель | governance_planning | PLANNED_CROSSWALK_REQUIRED | `T-229`, `T-351`, `T-365`, `T-431` | `T-229`, `T-351`, `T-365`, `T-431`, `N-010` |
| A-0032 | planned | Раунды с ручным лимитом и контролируемым продлением | governance_planning | PLANNED_CROSSWALK_REQUIRED | `T-216`, `T-421`, `T-411`, `T-412` | `T-216`, `T-421`, `T-411`, `T-412`, `N-010` |
| A-0033 | adopted | Adoption record A-0033; raw mechanism не воспроизводится в Zone A | release_supply_chain_provenance | ADOPTED_HISTORICAL_WITH_LATER_NOTES | нет | нет |
| A-0034 | planned | Выбор моделей по стоимости требует отдельного owner decision | inference_performance_small_models | PLANNED_CROSSWALK_REQUIRED | `T-233`, `T-243` | `T-233`, `T-243`, `N-007` |
| A-0035 | adopted | Adoption record A-0035; raw mechanism не воспроизводится в Zone A | governance_planning | ADOPTED_HISTORICAL_WITH_LATER_NOTES | нет | нет |
| A-0036 | adopted | Adoption record A-0036; raw mechanism не воспроизводится в Zone A | governance_planning | ADOPTED_HISTORICAL_WITH_LATER_NOTES | нет | нет |
| A-0037 | planned | Отложенный conformance инструмента до повторного использования | coding_workbench | PLANNED_CROSSWALK_REQUIRED | `T-397`, `T-414`, `T-424` | `T-397`, `T-414`, `T-424`, `N-005` |
| A-0038 | planned | Отказ как протокол для невыполнимой задачи | truth_evidence | PLANNED_CROSSWALK_REQUIRED | `T-417`, `T-424`, `N-013` | `T-417`, `T-424`, `N-013`, `N-014` |
| A-0039 | adopted | Adoption record A-0039; raw mechanism не воспроизводится в Zone A | storage_logging_observability | ADOPTED_HISTORICAL_WITH_LATER_NOTES | нет | нет |
| A-0040 | adopted | Adoption record A-0040; raw mechanism не воспроизводится в Zone A | governance_planning | ADOPTED_HISTORICAL_WITH_LATER_NOTES | нет | нет |
| A-0041 | planned | Программный вызов инструментов одним кодовым блоком | coding_workbench | PLANNED_CROSSWALK_REQUIRED | `T-316`, `T-397`, `N-005` | `T-316`, `T-397`, `N-005` |
| A-0042 | planned | Контракт инструмента с примерами вызова | coding_workbench | PLANNED_CROSSWALK_REQUIRED | `T-397`, `T-398`, `T-414` | `T-397`, `T-398`, `T-414`, `N-005` |
| A-0043 | planned | Условная композиция после stepwise baseline | coding_workbench | PLANNED_CROSSWALK_REQUIRED | `T-397`, `T-316`, `N-005`, `T-430` | `T-397`, `T-316`, `N-005`, `T-430` |
| A-0044 | adopted | Adoption record A-0044; raw mechanism не воспроизводится в Zone A | coding_workbench | ADOPTED_HISTORICAL_WITH_LATER_NOTES | нет | нет |
| A-0045 | adopted | Adoption record A-0045; raw mechanism не воспроизводится в Zone A | coding_workbench | ADOPTED_HISTORICAL_WITH_LATER_NOTES | нет | нет |
| A-0046 | adopted | Adoption record A-0046; raw mechanism не воспроизводится в Zone A | coding_workbench | ADOPTED_HISTORICAL_WITH_LATER_NOTES | нет | нет |

#### Planned adoption hypothesis cards

Planned adoption не является разрешением. Prereg P-01 и evidence E-01 наследуются из canonical cards после duplicate crosswalk.

##### `A-0007` Clarify как отдельный шаг после тупика

- **Disposition:** `PLANNED_CROSSWALK_REQUIRED`. **Canonical:** `T-418`, `T-359`, `T-372`. **Owner gate:** Planned adoption не является разрешением на execution; требуются duplicate crosswalk и owner/lead gate.
- **Principle:** D-coordination_organization §5.13, principle.
- **Hypothesis:** D-coordination_organization §5.13, hypothesis для объекта заголовка.
- **Metric:** D-coordination_organization §5.13, metric set; card baseline в P-01.
- **Kill criterion:** D-coordination_organization §5.13, kill criterion.
- **Negative controls:** D-coordination_organization §5.13, negative controls + limitation classes карточки.
- **Rollback:** D-coordination_organization §5.13, rollback.
- **Sources:** [S54], [S17], [S01], [S55], [S27], [S48], [S57], [S15], [S63].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 плюс canonical raw results и independent acceptance. **Dispatchable now:** `false`.

##### `A-0011` Напоминание об остатке шагов как сигнал, не как обрыв

- **Disposition:** `PLANNED_CROSSWALK_REQUIRED`. **Canonical:** `T-228`, `T-233`, `N-004`. **Owner gate:** Planned adoption не является разрешением на execution; требуются duplicate crosswalk и owner/lead gate.
- **Principle:** D-research_evaluation §5.14, principle.
- **Hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 плюс canonical raw results и independent acceptance. **Dispatchable now:** `false`.

##### `A-0012` Dev-комната с toolchain внутри изоляции

- **Disposition:** `PLANNED_CROSSWALK_REQUIRED`. **Canonical:** `T-316`, `T-227`, `N-005`. **Owner gate:** Planned adoption не является разрешением на execution; требуются duplicate crosswalk и owner/lead gate.
- **Principle:** D-coding_workbench §5.2, principle.
- **Hypothesis:** D-coding_workbench §5.2, hypothesis для объекта заголовка.
- **Metric:** D-coding_workbench §5.2, metric set; card baseline в P-01.
- **Kill criterion:** D-coding_workbench §5.2, kill criterion.
- **Negative controls:** D-coding_workbench §5.2, negative controls + limitation classes карточки.
- **Rollback:** D-coding_workbench §5.2, rollback.
- **Sources:** [S27], [S28], [S40], [S33], [S43], [S51], [S52], [S37].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 плюс canonical raw results и independent acceptance. **Dispatchable now:** `false`.

##### `A-0013` Замороженный held-out набор до self-hosting

- **Disposition:** `PLANNED_CROSSWALK_REQUIRED`. **Canonical:** `T-220`, `T-315`, `N-007`. **Owner gate:** Planned adoption не является разрешением на execution; требуются duplicate crosswalk и owner/lead gate.
- **Principle:** D-research_evaluation §5.14, principle.
- **Hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 плюс canonical raw results и independent acceptance. **Dispatchable now:** `false`.

##### `A-0014` Разделять молчание, отказ и DONE без опоры

- **Disposition:** `PLANNED_CROSSWALK_REQUIRED`. **Canonical:** `T-417`, `T-424`, `N-013`. **Owner gate:** Planned adoption не является разрешением на execution; требуются duplicate crosswalk и owner/lead gate.
- **Principle:** D-truth_evidence §5.15, principle.
- **Hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 плюс canonical raw results и independent acceptance. **Dispatchable now:** `false`.

##### `A-0016` Исторический контекст других агентов с privacy gate

- **Disposition:** `PLANNED_CROSSWALK_REQUIRED`. **Canonical:** `T-208`, `T-220`, `N-007`. **Owner gate:** Planned adoption не является разрешением на execution; требуются duplicate crosswalk и owner/lead gate.
- **Principle:** D-memory_knowledge_context §5.9, principle.
- **Hypothesis:** D-memory_knowledge_context §5.9, hypothesis для объекта заголовка.
- **Metric:** D-memory_knowledge_context §5.9, metric set; card baseline в P-01.
- **Kill criterion:** D-memory_knowledge_context §5.9, kill criterion.
- **Negative controls:** D-memory_knowledge_context §5.9, negative controls + limitation classes карточки.
- **Rollback:** D-memory_knowledge_context §5.9, rollback.
- **Sources:** [S68], [S35], [S83], [S31], [S50], [S73], [S84], [S67].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 плюс canonical raw results и independent acceptance. **Dispatchable now:** `false`.

##### `A-0017` Детектор застоя по новизне данных

- **Disposition:** `PLANNED_CROSSWALK_REQUIRED`. **Canonical:** `T-228`, `N-004`. **Owner gate:** Planned adoption не является разрешением на execution; требуются duplicate crosswalk и owner/lead gate.
- **Principle:** D-research_evaluation §5.14, principle.
- **Hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 плюс canonical raw results и independent acceptance. **Dispatchable now:** `false`.

##### `A-0018` Источник ответа в DONE с проверяемой ссылкой

- **Disposition:** `PLANNED_CROSSWALK_REQUIRED`. **Canonical:** `T-424`, `T-256`, `T-257`. **Owner gate:** Planned adoption не является разрешением на execution; требуются duplicate crosswalk и owner/lead gate.
- **Principle:** D-truth_evidence §5.15, principle.
- **Hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 плюс canonical raw results и independent acceptance. **Dispatchable now:** `false`.

##### `A-0027` Ответ получен инструментом, но ещё не принят

- **Disposition:** `PLANNED_CROSSWALK_REQUIRED`. **Canonical:** `T-417`, `T-424`, `N-013`. **Owner gate:** Planned adoption не является разрешением на execution; требуются duplicate crosswalk и owner/lead gate.
- **Principle:** D-truth_evidence §5.15, principle.
- **Hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 плюс canonical raw results и independent acceptance. **Dispatchable now:** `false`.

##### `A-0029` Сверка числа требует завершённого прогона

- **Disposition:** `PLANNED_CROSSWALK_REQUIRED`. **Canonical:** `T-335`, `T-424`, `N-013`. **Owner gate:** Planned adoption не является разрешением на execution; требуются duplicate crosswalk и owner/lead gate.
- **Principle:** D-research_evaluation §5.14, principle.
- **Hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 плюс canonical raw results и independent acceptance. **Dispatchable now:** `false`.

##### `A-0031` Режимы план, автономное выполнение и долгосрочная цель

- **Disposition:** `PLANNED_CROSSWALK_REQUIRED`. **Canonical:** `T-229`, `T-351`, `T-365`, `T-431`. **Owner gate:** Planned adoption не является разрешением на execution; требуются duplicate crosswalk и owner/lead gate.
- **Principle:** D-governance_planning §5.16, principle.
- **Hypothesis:** D-governance_planning §5.16, hypothesis для объекта заголовка.
- **Metric:** D-governance_planning §5.16, metric set; card baseline в P-01.
- **Kill criterion:** D-governance_planning §5.16, kill criterion.
- **Negative controls:** D-governance_planning §5.16, negative controls + limitation classes карточки.
- **Rollback:** D-governance_planning §5.16, rollback.
- **Sources:** [S15], [S22], [S86], [S63], [S23], [S14], [S56].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 плюс canonical raw results и independent acceptance. **Dispatchable now:** `false`.

##### `A-0032` Раунды с ручным лимитом и контролируемым продлением

- **Disposition:** `PLANNED_CROSSWALK_REQUIRED`. **Canonical:** `T-216`, `T-421`, `T-411`, `T-412`. **Owner gate:** Planned adoption не является разрешением на execution; требуются duplicate crosswalk и owner/lead gate.
- **Principle:** D-governance_planning §5.16, principle.
- **Hypothesis:** D-governance_planning §5.16, hypothesis для объекта заголовка.
- **Metric:** D-governance_planning §5.16, metric set; card baseline в P-01.
- **Kill criterion:** D-governance_planning §5.16, kill criterion.
- **Negative controls:** D-governance_planning §5.16, negative controls + limitation classes карточки.
- **Rollback:** D-governance_planning §5.16, rollback.
- **Sources:** [S15], [S22], [S86], [S63], [S23], [S14], [S56].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 плюс canonical raw results и independent acceptance. **Dispatchable now:** `false`.

##### `A-0034` Выбор моделей по стоимости требует отдельного owner decision

- **Disposition:** `PLANNED_CROSSWALK_REQUIRED`. **Canonical:** `T-233`, `T-243`. **Owner gate:** Planned adoption не является разрешением на execution; требуются duplicate crosswalk и owner/lead gate.
- **Principle:** D-inference_performance_small_models §5.12, principle.
- **Hypothesis:** D-inference_performance_small_models §5.12, hypothesis для объекта заголовка.
- **Metric:** D-inference_performance_small_models §5.12, metric set; card baseline в P-01.
- **Kill criterion:** D-inference_performance_small_models §5.12, kill criterion.
- **Negative controls:** D-inference_performance_small_models §5.12, negative controls + limitation classes карточки.
- **Rollback:** D-inference_performance_small_models §5.12, rollback.
- **Sources:** [S79], [S47], [S34], [S77], [S30], [S65], [S85], [S03].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 плюс canonical raw results и independent acceptance. **Dispatchable now:** `false`.

##### `A-0037` Отложенный conformance инструмента до повторного использования

- **Disposition:** `PLANNED_CROSSWALK_REQUIRED`. **Canonical:** `T-397`, `T-414`, `T-424`. **Owner gate:** Planned adoption не является разрешением на execution; требуются duplicate crosswalk и owner/lead gate.
- **Principle:** D-coding_workbench §5.2, principle.
- **Hypothesis:** D-coding_workbench §5.2, hypothesis для объекта заголовка.
- **Metric:** D-coding_workbench §5.2, metric set; card baseline в P-01.
- **Kill criterion:** D-coding_workbench §5.2, kill criterion.
- **Negative controls:** D-coding_workbench §5.2, negative controls + limitation classes карточки.
- **Rollback:** D-coding_workbench §5.2, rollback.
- **Sources:** [S27], [S28], [S40], [S33], [S43], [S51], [S52], [S37].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 плюс canonical raw results и independent acceptance. **Dispatchable now:** `false`.

##### `A-0038` Отказ как протокол для невыполнимой задачи

- **Disposition:** `PLANNED_CROSSWALK_REQUIRED`. **Canonical:** `T-417`, `T-424`, `N-013`. **Owner gate:** Planned adoption не является разрешением на execution; требуются duplicate crosswalk и owner/lead gate.
- **Principle:** D-truth_evidence §5.15, principle.
- **Hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 плюс canonical raw results и independent acceptance. **Dispatchable now:** `false`.

##### `A-0041` Программный вызов инструментов одним кодовым блоком

- **Disposition:** `PLANNED_CROSSWALK_REQUIRED`. **Canonical:** `T-316`, `T-397`, `N-005`. **Owner gate:** Planned adoption не является разрешением на execution; требуются duplicate crosswalk и owner/lead gate.
- **Principle:** D-coding_workbench §5.2, principle.
- **Hypothesis:** D-coding_workbench §5.2, hypothesis для объекта заголовка.
- **Metric:** D-coding_workbench §5.2, metric set; card baseline в P-01.
- **Kill criterion:** D-coding_workbench §5.2, kill criterion.
- **Negative controls:** D-coding_workbench §5.2, negative controls + limitation classes карточки.
- **Rollback:** D-coding_workbench §5.2, rollback.
- **Sources:** [S27], [S28], [S40], [S33], [S43], [S51], [S52], [S37].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 плюс canonical raw results и independent acceptance. **Dispatchable now:** `false`.

##### `A-0042` Контракт инструмента с примерами вызова

- **Disposition:** `PLANNED_CROSSWALK_REQUIRED`. **Canonical:** `T-397`, `T-398`, `T-414`. **Owner gate:** Planned adoption не является разрешением на execution; требуются duplicate crosswalk и owner/lead gate.
- **Principle:** D-coding_workbench §5.2, principle.
- **Hypothesis:** D-coding_workbench §5.2, hypothesis для объекта заголовка.
- **Metric:** D-coding_workbench §5.2, metric set; card baseline в P-01.
- **Kill criterion:** D-coding_workbench §5.2, kill criterion.
- **Negative controls:** D-coding_workbench §5.2, negative controls + limitation classes карточки.
- **Rollback:** D-coding_workbench §5.2, rollback.
- **Sources:** [S27], [S28], [S40], [S33], [S43], [S51], [S52], [S37].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 плюс canonical raw results и independent acceptance. **Dispatchable now:** `false`.

##### `A-0043` Условная композиция после stepwise baseline

- **Disposition:** `PLANNED_CROSSWALK_REQUIRED`. **Canonical:** `T-397`, `T-316`, `N-005`, `T-430`. **Owner gate:** Planned adoption не является разрешением на execution; требуются duplicate crosswalk и owner/lead gate.
- **Principle:** D-coding_workbench §5.2, principle.
- **Hypothesis:** D-coding_workbench §5.2, hypothesis для объекта заголовка.
- **Metric:** D-coding_workbench §5.2, metric set; card baseline в P-01.
- **Kill criterion:** D-coding_workbench §5.2, kill criterion.
- **Negative controls:** D-coding_workbench §5.2, negative controls + limitation classes карточки.
- **Rollback:** D-coding_workbench §5.2, rollback.
- **Sources:** [S27], [S28], [S40], [S33], [S43], [S51], [S52], [S37].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 плюс canonical raw results и independent acceptance. **Dispatchable now:** `false`.

### 9.4. Все 22 deferred lanes

##### `cslib-probe`

- **Disposition:** `DEFERRED_NO_DISPATCH`. **Domain:** `formal_verification_policy`. **Canonical:** `T-245`, `T-250`, `T-242`. **Owner gate:** Сохранить deferred. Raw resource trigger, pin и owner instruction не воспроизводятся; разблокировка только явным owner decision.
- **Principle:** D-formal_verification_policy §5.7, principle.
- **Hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Prereg и evidence:** не начинать пока deferred; при явном owner re-entry использовать canonical cards, P-01 и E-01. **Dispatchable now:** `false`.

##### `mathlib-theorems`

- **Disposition:** `DEFERRED_NO_DISPATCH`. **Domain:** `formal_verification_policy`. **Canonical:** `T-245`, `T-250`, `T-242`. **Owner gate:** Сохранить deferred. Raw resource trigger, pin и owner instruction не воспроизводятся; разблокировка только явным owner decision.
- **Principle:** D-formal_verification_policy §5.7, principle.
- **Hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Prereg и evidence:** не начинать пока deferred; при явном owner re-entry использовать canonical cards, P-01 и E-01. **Dispatchable now:** `false`.

##### `lean-social-choice-port`

- **Disposition:** `DEFERRED_NO_DISPATCH`. **Domain:** `formal_verification_policy`. **Canonical:** `T-242`, `T-249`. **Owner gate:** Сохранить deferred. Raw resource trigger, pin и owner instruction не воспроизводятся; разблокировка только явным owner decision.
- **Principle:** D-formal_verification_policy §5.7, principle.
- **Hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Prereg и evidence:** не начинать пока deferred; при явном owner re-entry использовать canonical cards, P-01 и E-01. **Dispatchable now:** `false`.

##### `verus-z3`

- **Disposition:** `DEFERRED_NO_DISPATCH`. **Domain:** `formal_verification_policy`. **Canonical:** `T-245`, `T-250`. **Owner gate:** Сохранить deferred. Raw resource trigger, pin и owner instruction не воспроизводятся; разблокировка только явным owner decision.
- **Principle:** D-formal_verification_policy §5.7, principle.
- **Hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Prereg и evidence:** не начинать пока deferred; при явном owner re-entry использовать canonical cards, P-01 и E-01. **Dispatchable now:** `false`.

##### `kani-cbmc`

- **Disposition:** `DEFERRED_NO_DISPATCH`. **Domain:** `formal_verification_policy`. **Canonical:** `T-245`, `T-250`. **Owner gate:** Сохранить deferred. Raw resource trigger, pin и owner instruction не воспроизводятся; разблокировка только явным owner decision.
- **Principle:** D-formal_verification_policy §5.7, principle.
- **Hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Prereg и evidence:** не начинать пока deferred; при явном owner re-entry использовать canonical cards, P-01 и E-01. **Dispatchable now:** `false`.

##### `aeneas-charon`

- **Disposition:** `DEFERRED_NO_DISPATCH`. **Domain:** `formal_verification_policy`. **Canonical:** `T-245`, `T-250`. **Owner gate:** Сохранить deferred. Raw resource trigger, pin и owner instruction не воспроизводятся; разблокировка только явным owner decision.
- **Principle:** D-formal_verification_policy §5.7, principle.
- **Hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Prereg и evidence:** не начинать пока deferred; при явном owner re-entry использовать canonical cards, P-01 и E-01. **Dispatchable now:** `false`.

##### `hax`

- **Disposition:** `DEFERRED_NO_DISPATCH`. **Domain:** `formal_verification_policy`. **Canonical:** `T-245`, `T-250`. **Owner gate:** Сохранить deferred. Raw resource trigger, pin и owner instruction не воспроизводятся; разблокировка только явным owner decision.
- **Principle:** D-formal_verification_policy §5.7, principle.
- **Hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Prereg и evidence:** не начинать пока deferred; при явном owner re-entry использовать canonical cards, P-01 и E-01. **Dispatchable now:** `false`.

##### `tla-tlc`

- **Disposition:** `DEFERRED_NO_DISPATCH`. **Domain:** `formal_verification_policy`. **Canonical:** `T-242`, `T-405`. **Owner gate:** Сохранить deferred. Raw resource trigger, pin и owner instruction не воспроизводятся; разблокировка только явным owner decision.
- **Principle:** D-formal_verification_policy §5.7, principle.
- **Hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Prereg и evidence:** не начинать пока deferred; при явном owner re-entry использовать canonical cards, P-01 и E-01. **Dispatchable now:** `false`.

##### `alloy-6`

- **Disposition:** `DEFERRED_NO_DISPATCH`. **Domain:** `formal_verification_policy`. **Canonical:** `T-242`, `T-405`. **Owner gate:** Сохранить deferred. Raw resource trigger, pin и owner instruction не воспроизводятся; разблокировка только явным owner decision.
- **Principle:** D-formal_verification_policy §5.7, principle.
- **Hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Prereg и evidence:** не начинать пока deferred; при явном owner re-entry использовать canonical cards, P-01 и E-01. **Dispatchable now:** `false`.

##### `spin-nusmv`

- **Disposition:** `DEFERRED_NO_DISPATCH`. **Domain:** `formal_verification_policy`. **Canonical:** `T-242`, `T-405`. **Owner gate:** Сохранить deferred. Raw resource trigger, pin и owner instruction не воспроизводятся; разблокировка только явным owner decision.
- **Principle:** D-formal_verification_policy §5.7, principle.
- **Hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Prereg и evidence:** не начинать пока deferred; при явном owner re-entry использовать canonical cards, P-01 и E-01. **Dispatchable now:** `false`.

##### `qemu-kernel`

- **Disposition:** `DEFERRED_NO_DISPATCH`. **Domain:** `sandbox_security_identity`. **Canonical:** `T-137`, `T-201`, `T-250`. **Owner gate:** Сохранить deferred. Raw resource trigger, pin и owner instruction не воспроизводятся; разблокировка только явным owner decision.
- **Principle:** D-sandbox_security_identity §5.1, principle.
- **Hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Prereg и evidence:** не начинать пока deferred; при явном owner re-entry использовать canonical cards, P-01 и E-01. **Dispatchable now:** `false`.

##### `gates-full-mutation`

- **Disposition:** `DEFERRED_NO_DISPATCH`. **Domain:** `research_evaluation`. **Canonical:** `T-422`, `T-425`, `N-013`. **Owner gate:** Сохранить deferred. Raw resource trigger, pin и owner instruction не воспроизводятся; разблокировка только явным owner decision.
- **Principle:** D-research_evaluation §5.14, principle.
- **Hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Prereg и evidence:** не начинать пока deferred; при явном owner re-entry использовать canonical cards, P-01 и E-01. **Dispatchable now:** `false`.

##### `catala`

- **Disposition:** `DEFERRED_NO_DISPATCH`. **Domain:** `formal_verification_policy`. **Canonical:** `T-142`, `T-242`, `T-249`. **Owner gate:** Сохранить deferred. Raw resource trigger, pin и owner instruction не воспроизводятся; разблокировка только явным owner decision.
- **Principle:** D-formal_verification_policy §5.7, principle.
- **Hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Prereg и evidence:** не начинать пока deferred; при явном owner re-entry использовать canonical cards, P-01 и E-01. **Dispatchable now:** `false`.

##### `coq-vst-certikos`

- **Disposition:** `DEFERRED_NO_DISPATCH`. **Domain:** `formal_verification_policy`. **Canonical:** `T-242`, `T-245`. **Owner gate:** Сохранить deferred. Raw resource trigger, pin и owner instruction не воспроизводятся; разблокировка только явным owner decision.
- **Principle:** D-formal_verification_policy §5.7, principle.
- **Hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Prereg и evidence:** не начинать пока deferred; при явном owner re-entry использовать canonical cards, P-01 и E-01. **Dispatchable now:** `false`.

##### `dafny-z3`

- **Disposition:** `DEFERRED_NO_DISPATCH`. **Domain:** `formal_verification_policy`. **Canonical:** `T-242`, `T-245`. **Owner gate:** Сохранить deferred. Raw resource trigger, pin и owner instruction не воспроизводятся; разблокировка только явным owner decision.
- **Principle:** D-formal_verification_policy §5.7, principle.
- **Hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Prereg и evidence:** не начинать пока deferred; при явном owner re-entry использовать canonical cards, P-01 и E-01. **Dispatchable now:** `false`.

##### `sel4-study`

- **Disposition:** `DEFERRED_NO_DISPATCH`. **Domain:** `formal_verification_policy`. **Canonical:** `T-242`, `T-245`. **Owner gate:** Сохранить deferred. Raw resource trigger, pin и owner instruction не воспроизводятся; разблокировка только явным owner decision.
- **Principle:** D-formal_verification_policy §5.7, principle.
- **Hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Prereg и evidence:** не начинать пока deferred; при явном owner re-entry использовать canonical cards, P-01 и E-01. **Dispatchable now:** `false`.

##### `compcert-study`

- **Disposition:** `DEFERRED_NO_DISPATCH`. **Domain:** `formal_verification_policy`. **Canonical:** `T-242`, `T-245`. **Owner gate:** Сохранить deferred. Raw resource trigger, pin и owner instruction не воспроизводятся; разблокировка только явным owner decision.
- **Principle:** D-formal_verification_policy §5.7, principle.
- **Hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Prereg и evidence:** не начинать пока deferred; при явном owner re-entry использовать canonical cards, P-01 и E-01. **Dispatchable now:** `false`.

##### `muen-study`

- **Disposition:** `DEFERRED_NO_DISPATCH`. **Domain:** `sandbox_security_identity`. **Canonical:** `T-137`, `T-242`. **Owner gate:** Сохранить deferred. Raw resource trigger, pin и owner instruction не воспроизводятся; разблокировка только явным owner decision.
- **Principle:** D-sandbox_security_identity §5.1, principle.
- **Hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Prereg и evidence:** не начинать пока deferred; при явном owner re-entry использовать canonical cards, P-01 и E-01. **Dispatchable now:** `false`.

##### `bao-study`

- **Disposition:** `DEFERRED_NO_DISPATCH`. **Domain:** `sandbox_security_identity`. **Canonical:** `T-137`, `T-242`. **Owner gate:** Сохранить deferred. Raw resource trigger, pin и owner instruction не воспроизводятся; разблокировка только явным owner decision.
- **Principle:** D-sandbox_security_identity §5.1, principle.
- **Hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Prereg и evidence:** не начинать пока deferred; при явном owner re-entry использовать canonical cards, P-01 и E-01. **Dispatchable now:** `false`.

##### `sel4-vmm`

- **Disposition:** `DEFERRED_NO_DISPATCH`. **Domain:** `sandbox_security_identity`. **Canonical:** `T-137`, `T-242`, `T-250`. **Owner gate:** Сохранить deferred. Raw resource trigger, pin и owner instruction не воспроизводятся; разблокировка только явным owner decision.
- **Principle:** D-sandbox_security_identity §5.1, principle.
- **Hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Prereg и evidence:** не начинать пока deferred; при явном owner re-entry использовать canonical cards, P-01 и E-01. **Dispatchable now:** `false`.

##### `firecracker-cloudhypervisor`

- **Disposition:** `DEFERRED_NO_DISPATCH`. **Domain:** `sandbox_security_identity`. **Canonical:** `T-137`, `T-242`, `N-005`. **Owner gate:** Сохранить deferred. Raw resource trigger, pin и owner instruction не воспроизводятся; разблокировка только явным owner decision.
- **Principle:** D-sandbox_security_identity §5.1, principle.
- **Hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Prereg и evidence:** не начинать пока deferred; при явном owner re-entry использовать canonical cards, P-01 и E-01. **Dispatchable now:** `false`.

##### `real-hardware`

- **Disposition:** `DEFERRED_NO_DISPATCH`. **Domain:** `sandbox_security_identity`. **Canonical:** `T-137`, `T-242`, `N-005`. **Owner gate:** Сохранить deferred. Raw resource trigger, pin и owner instruction не воспроизводятся; разблокировка только явным owner decision.
- **Principle:** D-sandbox_security_identity §5.1, principle.
- **Hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Prereg и evidence:** не начинать пока deferred; при явном owner re-entry использовать canonical cards, P-01 и E-01. **Dispatchable now:** `false`.

### 9.5. Все 53 legacy aliases

| Legacy ID | Task | Legacy status | Domain | Disposition | Canonical | Action refs |
|---|---|---|---|---|---|---|
| task-5 | T-201 | pending | coordination_organization | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-201` | `T-201` |
| task-6 | T-202 | in_progress | ui_hci_accessibility | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-202` | `T-202` |
| task-7 | T-203 | pending | inference_performance_small_models | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-203` | `T-203` |
| task-8 | T-204 | in_progress | memory_knowledge_context | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-204` | `T-204` |
| task-9 | T-205 | in_progress | p2p_interoperability | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-205` | `T-205` |
| task-10 | T-206 | in_progress | research_evaluation | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-206` | `T-206` |
| task-11 | T-207 | in_progress | formal_verification_policy | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-207` | `T-207` |
| task-12 | T-208 | pending | p2p_interoperability | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-208` | `T-208` |
| task-13 | T-209 | pending | sandbox_security_identity | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-209` | `T-209` |
| task-14 | T-210 | in_progress | ui_hci_accessibility | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-210` | `T-210` |
| task-15 | T-211 | in_progress | ui_hci_accessibility | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-211` | `T-211` |
| task-17 | T-212 | pending | formal_verification_policy | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-212` | `T-212` |
| task-19 | T-213 | pending | coordination_organization | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-213` | `T-213` |
| task-21 | T-214 | pending | p2p_interoperability | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-214` | `T-214` |
| task-22 | T-215 | pending | coordination_organization | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-215` | `T-215` |
| task-23 | T-216 | pending | coordination_organization | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-216` | `T-216` |
| task-24 | T-217 | pending | coordination_organization | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-217` | `T-217` |
| task-27 | T-218 | pending | ui_hci_accessibility | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-218` | `T-218` |
| task-28 | T-219 | pending | memory_knowledge_context | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-219` | `T-219` |
| task-30 | T-220 | in_progress | research_evaluation | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-220` | `T-220` |
| task-31 | T-221 | pending | sandbox_security_identity | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-221` | `T-221` |
| task-32 | T-222 | pending | coordination_organization | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-222` | `T-222` |
| task-37 | T-223 | in_progress | inference_performance_small_models | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-223` | `T-223` |
| task-40 | T-224 | pending | sandbox_security_identity | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-224` | `T-224` |
| task-41 | T-225 | pending | ui_hci_accessibility | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-225` | `T-225` |
| task-42 | T-226 | pending | ui_hci_accessibility | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-226` | `T-226` |
| task-43 | T-227 | pending | coordination_organization | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-227` | `T-227` |
| task-45 | T-228 | pending | research_evaluation | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-228` | `T-228` |
| task-46 | T-229 | pending | governance_planning | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-229` | `T-229` |
| task-47 | T-230 | pending | sandbox_security_identity | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-230` | `T-230` |
| task-48 | T-231 | pending | ui_hci_accessibility | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-231` | `T-231` |
| task-53 | T-232 | in_progress | coordination_organization | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-232` | `T-232` |
| task-54 | T-233 | in_progress | inference_performance_small_models | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-233` | `T-233` |
| task-57 | T-234 | in_progress | inference_performance_small_models | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-234` | `T-234` |
| task-59 | T-235 | pending | durable_state_recovery | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-235` | `T-235` |
| task-65 | T-236 | in_progress | release_supply_chain_provenance | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-236` | `T-236` |
| task-69 | T-237 | pending | memory_knowledge_context | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-237` | `T-237` |
| task-73 | T-238 | in_progress | durable_state_recovery | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-238` | `T-238` |
| task-74 | T-239 | in_progress | durable_state_recovery | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-239` | `T-239` |
| task-76 | T-240 | in_progress | sandbox_security_identity | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-240` | `T-240` |
| task-80 | T-241 | in_progress | formal_verification_policy | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-241` | `T-241` |
| task-81 | T-242 | in_progress | formal_verification_policy | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-242` | `T-242` |
| task-82 | T-243 | in_progress | inference_performance_small_models | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-243` | `T-243` |
| task-83 | T-244 | in_progress | storage_logging_observability | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-244` | `T-244` |
| task-84 | T-245 | in_progress | formal_verification_policy | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-245` | `T-245` |
| task-85 | T-246 | in_progress | ui_hci_accessibility | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-246` | `T-246` |
| task-87 | T-247 | pending | coordination_organization | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-247` | `T-247` |
| task-91 | T-248 | pending | storage_logging_observability | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-248` | `T-248` |
| task-93 | T-249 | pending | formal_verification_policy | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-249` | `T-249` |
| task-95 | T-250 | in_progress | formal_verification_policy | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-250` | `T-250` |
| task-96 | T-251 | pending | sandbox_security_identity | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-251` | `T-251` |
| owner-q1 | T-252 | owner_gated | coding_workbench | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-252` | `T-252` |
| root-fix | T-253 | pending | coding_workbench | LEGACY_ALIAS_CROSSWALK_NO_SEPARATE_DISPATCH | `T-253` | `T-253` |

## 10. Документные планы и crosswalk

### 10.1. Curated document plan packages

Документный пункт не создаёт duplicate task. Assignment ссылается на canonical cards; P-01/E-01 наследуются из них. Уникальный gap может стать N-task только после повторного crosswalk на свежем HEAD.

##### `HB-EXP-00` Инвентарь механизмов и enforcement matrix

- **Kind and disposition:** `HB-EXP`; `CROSSWALK_THROUGH_CANONICAL_IDS`. **Domain:** `truth_evidence`.
- **Canonical IDs:** `T-313`, `T-319`, `T-395`, `T-401`, `T-410`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-truth_evidence §5.15, principle.
- **Hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `HB-EXP-01` Когнитивный канал, streaming и model gateway

- **Kind and disposition:** `HB-EXP`; `CROSSWALK_THROUGH_CANONICAL_IDS`. **Domain:** `web_browser_network`.
- **Canonical IDs:** `T-223`, `T-234`, `T-243`, `N-003`, `N-008`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-web_browser_network §5.3, principle.
- **Hypothesis:** D-web_browser_network §5.3, hypothesis для объекта заголовка.
- **Metric:** D-web_browser_network §5.3, metric set; card baseline в P-01.
- **Kill criterion:** D-web_browser_network §5.3, kill criterion.
- **Negative controls:** D-web_browser_network §5.3, negative controls + limitation classes карточки.
- **Rollback:** D-web_browser_network §5.3, rollback.
- **Sources:** [S29], [S41], [S53], [S32], [S24], [S49], [S82].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `HB-EXP-02` Enforcement tier и conformance corpus

- **Kind and disposition:** `HB-EXP`; `CROSSWALK_THROUGH_CANONICAL_IDS`. **Domain:** `formal_verification_policy`.
- **Canonical IDs:** `T-242`, `T-395`, `T-414`, `T-419`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-formal_verification_policy §5.7, principle.
- **Hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `HB-EXP-03` Canonical authority envelope

- **Kind and disposition:** `HB-EXP`; `CROSSWALK_THROUGH_CANONICAL_IDS`. **Domain:** `formal_verification_policy`.
- **Canonical IDs:** `T-224`, `T-347`, `T-419`, `T-424`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-formal_verification_policy §5.7, principle.
- **Hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `HB-EXP-04` Revocation, trusted time, replay и crash

- **Kind and disposition:** `HB-EXP`; `CROSSWALK_THROUGH_CANONICAL_IDS`. **Domain:** `durable_state_recovery`.
- **Canonical IDs:** `T-407`, `T-416`, `T-419`, `N-001`, `N-002`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-durable_state_recovery §5.8, principle.
- **Hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `HB-EXP-05` Data lineage и anti-degeneracy

- **Kind and disposition:** `HB-EXP`; `CROSSWALK_THROUGH_CANONICAL_IDS`. **Domain:** `truth_evidence`.
- **Canonical IDs:** `T-403`, `T-424`, `N-008`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-truth_evidence §5.15, principle.
- **Hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `HB-EXP-06` Journal privacy, digest privacy и retraction

- **Kind and disposition:** `HB-EXP`; `CROSSWALK_THROUGH_CANONICAL_IDS`. **Domain:** `storage_logging_observability`.
- **Canonical IDs:** `T-244`, `T-248`, `T-409`, `T-424`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-storage_logging_observability §5.11, principle.
- **Hypothesis:** D-storage_logging_observability §5.11, hypothesis для объекта заголовка.
- **Metric:** D-storage_logging_observability §5.11, metric set; card baseline в P-01.
- **Kill criterion:** D-storage_logging_observability §5.11, kill criterion.
- **Negative controls:** D-storage_logging_observability §5.11, negative controls + limitation classes карточки.
- **Rollback:** D-storage_logging_observability §5.11, rollback.
- **Sources:** [S75], [S74], [S64], [S45], [S05], [S18], [S22], [S44].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `HB-EXP-07` Независимость verifier

- **Kind and disposition:** `HB-EXP`; `CROSSWALK_THROUGH_CANONICAL_IDS`. **Domain:** `truth_evidence`.
- **Canonical IDs:** `T-347`, `T-402`, `T-407`, `T-424`, `N-001`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-truth_evidence §5.15, principle.
- **Hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `HB-EXP-08` Owner approval и injection

- **Kind and disposition:** `HB-EXP`; `CROSSWALK_THROUGH_CANONICAL_IDS`. **Domain:** `ui_hci_accessibility`.
- **Canonical IDs:** `T-418`, `T-382`, `T-387`, `N-012`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-ui_hci_accessibility §5.4, principle.
- **Hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `HB-EXP-09` Самоизменение и subagent attenuation

- **Kind and disposition:** `HB-EXP`; `CROSSWALK_THROUGH_CANONICAL_IDS`. **Domain:** `coordination_organization`.
- **Canonical IDs:** `T-226`, `T-227`, `T-240`, `T-351`, `T-419`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-coordination_organization §5.13, principle.
- **Hypothesis:** D-coordination_organization §5.13, hypothesis для объекта заголовка.
- **Metric:** D-coordination_organization §5.13, metric set; card baseline в P-01.
- **Kill criterion:** D-coordination_organization §5.13, kill criterion.
- **Negative controls:** D-coordination_organization §5.13, negative controls + limitation classes карточки.
- **Rollback:** D-coordination_organization §5.13, rollback.
- **Sources:** [S54], [S17], [S01], [S55], [S27], [S48], [S57], [S15], [S63].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `HB-EXP-10` Workbench feasibility gate

- **Kind and disposition:** `HB-EXP`; `CROSSWALK_THROUGH_CANONICAL_IDS`. **Domain:** `coding_workbench`.
- **Canonical IDs:** `T-316`, `T-427`, `T-428`, `N-005`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-coding_workbench §5.2, principle.
- **Hypothesis:** D-coding_workbench §5.2, hypothesis для объекта заголовка.
- **Metric:** D-coding_workbench §5.2, metric set; card baseline в P-01.
- **Kill criterion:** D-coding_workbench §5.2, kill criterion.
- **Negative controls:** D-coding_workbench §5.2, negative controls + limitation classes карточки.
- **Rollback:** D-coding_workbench §5.2, rollback.
- **Sources:** [S27], [S28], [S40], [S33], [S43], [S51], [S52], [S37].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `HB-EXP-11` A0/A/B product evaluation

- **Kind and disposition:** `HB-EXP`; `CROSSWALK_THROUGH_CANONICAL_IDS`. **Domain:** `research_evaluation`.
- **Canonical IDs:** `T-220`, `T-233`, `T-315`, `N-007`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-research_evaluation §5.14, principle.
- **Hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `HB-EXP-12` Anchoring, reproducibility и false denials

- **Kind and disposition:** `HB-EXP`; `CROSSWALK_THROUGH_CANONICAL_IDS`. **Domain:** `release_supply_chain_provenance`.
- **Canonical IDs:** `T-402`, `T-424`, `T-425`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-release_supply_chain_provenance §5.5, principle.
- **Hypothesis:** D-release_supply_chain_provenance §5.5, hypothesis для объекта заголовка.
- **Metric:** D-release_supply_chain_provenance §5.5, metric set; card baseline в P-01.
- **Kill criterion:** D-release_supply_chain_provenance §5.5, kill criterion.
- **Negative controls:** D-release_supply_chain_provenance §5.5, negative controls + limitation classes карточки.
- **Rollback:** D-release_supply_chain_provenance §5.5, rollback.
- **Sources:** [S72], [S21], [S60], [S25], [S58], [S44], [S70], [S08].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `HB-EXP-13` Desk-only ToS survey для agent identity

- **Kind and disposition:** `HB-EXP`; `CROSSWALK_THROUGH_CANONICAL_IDS`. **Domain:** `p2p_interoperability`.
- **Canonical IDs:** `T-208`, `T-209`, `N-011`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-p2p_interoperability §5.10, principle.
- **Hypothesis:** D-p2p_interoperability §5.10, hypothesis для объекта заголовка.
- **Metric:** D-p2p_interoperability §5.10, metric set; card baseline в P-01.
- **Kill criterion:** D-p2p_interoperability §5.10, kill criterion.
- **Negative controls:** D-p2p_interoperability §5.10, negative controls + limitation classes карточки.
- **Rollback:** D-p2p_interoperability §5.10, rollback.
- **Sources:** [S36], [S01], [S55], [S31], [S83], [S57], [S15].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `HB-EXP-14` Классификация и профиль network

- **Kind and disposition:** `HB-EXP`; `CROSSWALK_THROUGH_CANONICAL_IDS`. **Domain:** `web_browser_network`.
- **Canonical IDs:** `T-395`, `T-429`, `T-414`, `N-008`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-web_browser_network §5.3, principle.
- **Hypothesis:** D-web_browser_network §5.3, hypothesis для объекта заголовка.
- **Metric:** D-web_browser_network §5.3, metric set; card baseline в P-01.
- **Kill criterion:** D-web_browser_network §5.3, kill criterion.
- **Negative controls:** D-web_browser_network §5.3, negative controls + limitation classes карточки.
- **Rollback:** D-web_browser_network §5.3, rollback.
- **Sources:** [S29], [S41], [S53], [S32], [S24], [S49], [S82].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `HB-EXP-15` Prompt injection через external read

- **Kind and disposition:** `HB-EXP`; `CROSSWALK_THROUGH_CANONICAL_IDS`. **Domain:** `sandbox_security_identity`.
- **Canonical IDs:** `T-403`, `T-418`, `T-429`, `N-012`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-sandbox_security_identity §5.1, principle.
- **Hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `HB-EXP-16` Confinement escape, IPC и независимость verifier

- **Kind and disposition:** `HB-EXP`; `CROSSWALK_THROUGH_CANONICAL_IDS`. **Domain:** `sandbox_security_identity`.
- **Canonical IDs:** `T-242`, `T-252`, `T-427`, `T-428`, `N-005`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-sandbox_security_identity §5.1, principle.
- **Hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `HB-EXP-17` Immutable artifact snapshot и handoff race

- **Kind and disposition:** `HB-EXP`; `CROSSWALK_THROUGH_CANONICAL_IDS`. **Domain:** `coding_workbench`.
- **Canonical IDs:** `T-402`, `T-407`, `T-409`, `T-427`, `T-428`, `N-005`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-coding_workbench §5.2, principle.
- **Hypothesis:** D-coding_workbench §5.2, hypothesis для объекта заголовка.
- **Metric:** D-coding_workbench §5.2, metric set; card baseline в P-01.
- **Kill criterion:** D-coding_workbench §5.2, kill criterion.
- **Negative controls:** D-coding_workbench §5.2, negative controls + limitation classes карточки.
- **Rollback:** D-coding_workbench §5.2, rollback.
- **Sources:** [S27], [S28], [S40], [S33], [S43], [S51], [S52], [S37].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `HB-EXP-18` Host bridge route isolation и delegated capability

- **Kind and disposition:** `HB-EXP`; `CROSSWALK_THROUGH_CANONICAL_IDS`. **Domain:** `p2p_interoperability`.
- **Canonical IDs:** `T-205`, `T-209`, `T-224`, `T-396`, `T-419`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-p2p_interoperability §5.10, principle.
- **Hypothesis:** D-p2p_interoperability §5.10, hypothesis для объекта заголовка.
- **Metric:** D-p2p_interoperability §5.10, metric set; card baseline в P-01.
- **Kill criterion:** D-p2p_interoperability §5.10, kill criterion.
- **Negative controls:** D-p2p_interoperability §5.10, negative controls + limitation classes карточки.
- **Rollback:** D-p2p_interoperability §5.10, rollback.
- **Sources:** [S36], [S01], [S55], [S31], [S83], [S57], [S15].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `HB-EXP-19` Host journal path confinement и run binding

- **Kind and disposition:** `HB-EXP`; `CROSSWALK_THROUGH_CANONICAL_IDS`. **Domain:** `storage_logging_observability`.
- **Canonical IDs:** `T-244`, `T-253`, `T-420`, `T-424`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-storage_logging_observability §5.11, principle.
- **Hypothesis:** D-storage_logging_observability §5.11, hypothesis для объекта заголовка.
- **Metric:** D-storage_logging_observability §5.11, metric set; card baseline в P-01.
- **Kill criterion:** D-storage_logging_observability §5.11, kill criterion.
- **Negative controls:** D-storage_logging_observability §5.11, negative controls + limitation classes карточки.
- **Rollback:** D-storage_logging_observability §5.11, rollback.
- **Sources:** [S75], [S74], [S64], [S45], [S05], [S18], [S22], [S44].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `HB-EXP-20` Host journal privacy, durability и observability

- **Kind and disposition:** `HB-EXP`; `CROSSWALK_THROUGH_CANONICAL_IDS`. **Domain:** `storage_logging_observability`.
- **Canonical IDs:** `T-244`, `T-248`, `T-407`, `T-409`, `T-424`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-storage_logging_observability §5.11, principle.
- **Hypothesis:** D-storage_logging_observability §5.11, hypothesis для объекта заголовка.
- **Metric:** D-storage_logging_observability §5.11, metric set; card baseline в P-01.
- **Kill criterion:** D-storage_logging_observability §5.11, kill criterion.
- **Negative controls:** D-storage_logging_observability §5.11, negative controls + limitation classes карточки.
- **Rollback:** D-storage_logging_observability §5.11, rollback.
- **Sources:** [S75], [S74], [S64], [S45], [S05], [S18], [S22], [S44].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `BC-1` Локальная хронология предрегистраций

- **Kind and disposition:** `BLOCKCHAIN`; `CROSSWALK`. **Domain:** `time_transparency_identity`.
- **Canonical IDs:** `T-402`, `T-424`, `T-425`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-time_transparency_identity §5.6, principle.
- **Hypothesis:** D-time_transparency_identity §5.6, hypothesis для объекта заголовка.
- **Metric:** D-time_transparency_identity §5.6, metric set; card baseline в P-01.
- **Kill criterion:** D-time_transparency_identity §5.6, kill criterion.
- **Negative controls:** D-time_transparency_identity §5.6, negative controls + limitation classes карточки.
- **Rollback:** D-time_transparency_identity §5.6, rollback.
- **Sources:** [S62], [S61], [S21], [S44], [S69], [S70], [S59].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `BC-2` Merkle checkpoint над evidence

- **Kind and disposition:** `BLOCKCHAIN`; `CROSSWALK`. **Domain:** `time_transparency_identity`.
- **Canonical IDs:** `T-402`, `T-424`, `N-002`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-time_transparency_identity §5.6, principle.
- **Hypothesis:** D-time_transparency_identity §5.6, hypothesis для объекта заголовка.
- **Metric:** D-time_transparency_identity §5.6, metric set; card baseline в P-01.
- **Kill criterion:** D-time_transparency_identity §5.6, kill criterion.
- **Negative controls:** D-time_transparency_identity §5.6, negative controls + limitation classes карточки.
- **Rollback:** D-time_transparency_identity §5.6, rollback.
- **Sources:** [S62], [S61], [S21], [S44], [S69], [S70], [S59].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `BC-3` Content-addressed evidence и receipts

- **Kind and disposition:** `BLOCKCHAIN`; `CROSSWALK`. **Domain:** `storage_logging_observability`.
- **Canonical IDs:** `T-409`, `T-424`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-storage_logging_observability §5.11, principle.
- **Hypothesis:** D-storage_logging_observability §5.11, hypothesis для объекта заголовка.
- **Metric:** D-storage_logging_observability §5.11, metric set; card baseline в P-01.
- **Kill criterion:** D-storage_logging_observability §5.11, kill criterion.
- **Negative controls:** D-storage_logging_observability §5.11, negative controls + limitation classes карточки.
- **Rollback:** D-storage_logging_observability §5.11, rollback.
- **Sources:** [S75], [S74], [S64], [S45], [S05], [S18], [S22], [S44].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `BC-4` Commitment карты целей

- **Kind and disposition:** `BLOCKCHAIN`; `DEFERRED_UNTIL_REAL_DECISIONS`. **Domain:** `time_transparency_identity`.
- **Canonical IDs:** `T-356`, `T-376`, `T-424`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-time_transparency_identity §5.6, principle.
- **Hypothesis:** D-time_transparency_identity §5.6, hypothesis для объекта заголовка.
- **Metric:** D-time_transparency_identity §5.6, metric set; card baseline в P-01.
- **Kill criterion:** D-time_transparency_identity §5.6, kill criterion.
- **Negative controls:** D-time_transparency_identity §5.6, negative controls + limitation classes карточки.
- **Rollback:** D-time_transparency_identity §5.6, rollback.
- **Sources:** [S62], [S61], [S21], [S44], [S69], [S70], [S59].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `BC-5` Attenuable capability/VC

- **Kind and disposition:** `BLOCKCHAIN`; `CROSSWALK`. **Domain:** `sandbox_security_identity`.
- **Canonical IDs:** `T-224`, `T-419`, `N-002`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-sandbox_security_identity §5.1, principle.
- **Hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `BC-6` Внешний timestamp

- **Kind and disposition:** `BLOCKCHAIN`; `DO_NOT_DISPATCH_NO_EXTERNAL_VERIFIER`. **Domain:** `time_transparency_identity`.
- **Canonical IDs:** `T-402`, `T-425`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-time_transparency_identity §5.6, principle.
- **Hypothesis:** D-time_transparency_identity §5.6, hypothesis для объекта заголовка.
- **Metric:** D-time_transparency_identity §5.6, metric set; card baseline в P-01.
- **Kill criterion:** D-time_transparency_identity §5.6, kill criterion.
- **Negative controls:** D-time_transparency_identity §5.6, negative controls + limitation classes карточки.
- **Rollback:** D-time_transparency_identity §5.6, rollback.
- **Sources:** [S62], [S61], [S21], [S44], [S69], [S70], [S59].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `BC-7` DID/VC identity для межорганизационного обмена

- **Kind and disposition:** `BLOCKCHAIN`; `DEFERRED_UNTIL_EXTERNAL_DOMAIN`. **Domain:** `p2p_interoperability`.
- **Canonical IDs:** `T-205`, `T-209`, `T-146`, `N-011`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-p2p_interoperability §5.10, principle.
- **Hypothesis:** D-p2p_interoperability §5.10, hypothesis для объекта заголовка.
- **Metric:** D-p2p_interoperability §5.10, metric set; card baseline в P-01.
- **Kill criterion:** D-p2p_interoperability §5.10, kill criterion.
- **Negative controls:** D-p2p_interoperability §5.10, negative controls + limitation classes карточки.
- **Rollback:** D-p2p_interoperability §5.10, rollback.
- **Sources:** [S36], [S01], [S55], [S31], [S83], [S57], [S15].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `H-BC-01` Experiment хронологии предрегистраций

- **Kind and disposition:** `BLOCKCHAIN`; `CROSSWALK`. **Domain:** `time_transparency_identity`.
- **Canonical IDs:** `T-402`, `T-424`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-time_transparency_identity §5.6, principle.
- **Hypothesis:** D-time_transparency_identity §5.6, hypothesis для объекта заголовка.
- **Metric:** D-time_transparency_identity §5.6, metric set; card baseline в P-01.
- **Kill criterion:** D-time_transparency_identity §5.6, kill criterion.
- **Negative controls:** D-time_transparency_identity §5.6, negative controls + limitation classes карточки.
- **Rollback:** D-time_transparency_identity §5.6, rollback.
- **Sources:** [S62], [S61], [S21], [S44], [S69], [S70], [S59].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `H-BC-02` Experiment единого Merkle checkpoint

- **Kind and disposition:** `BLOCKCHAIN`; `CROSSWALK`. **Domain:** `time_transparency_identity`.
- **Canonical IDs:** `T-402`, `T-424`, `N-002`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-time_transparency_identity §5.6, principle.
- **Hypothesis:** D-time_transparency_identity §5.6, hypothesis для объекта заголовка.
- **Metric:** D-time_transparency_identity §5.6, metric set; card baseline в P-01.
- **Kill criterion:** D-time_transparency_identity §5.6, kill criterion.
- **Negative controls:** D-time_transparency_identity §5.6, negative controls + limitation classes карточки.
- **Rollback:** D-time_transparency_identity §5.6, rollback.
- **Sources:** [S62], [S61], [S21], [S44], [S69], [S70], [S59].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `H-BC-03` Experiment content-addressed manifest

- **Kind and disposition:** `BLOCKCHAIN`; `CROSSWALK`. **Domain:** `storage_logging_observability`.
- **Canonical IDs:** `T-409`, `T-424`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-storage_logging_observability §5.11, principle.
- **Hypothesis:** D-storage_logging_observability §5.11, hypothesis для объекта заголовка.
- **Metric:** D-storage_logging_observability §5.11, metric set; card baseline в P-01.
- **Kill criterion:** D-storage_logging_observability §5.11, kill criterion.
- **Negative controls:** D-storage_logging_observability §5.11, negative controls + limitation classes карточки.
- **Rollback:** D-storage_logging_observability §5.11, rollback.
- **Sources:** [S75], [S74], [S64], [S45], [S05], [S18], [S22], [S44].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `H-BC-04` Experiment внешнего shadow anchor

- **Kind and disposition:** `BLOCKCHAIN`; `DO_NOT_DISPATCH_NO_EXTERNAL_VERIFIER`. **Domain:** `time_transparency_identity`.
- **Canonical IDs:** `T-402`, `T-425`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-time_transparency_identity §5.6, principle.
- **Hypothesis:** D-time_transparency_identity §5.6, hypothesis для объекта заголовка.
- **Metric:** D-time_transparency_identity §5.6, metric set; card baseline в P-01.
- **Kill criterion:** D-time_transparency_identity §5.6, kill criterion.
- **Negative controls:** D-time_transparency_identity §5.6, negative controls + limitation classes карточки.
- **Rollback:** D-time_transparency_identity §5.6, rollback.
- **Sources:** [S62], [S61], [S21], [S44], [S69], [S70], [S59].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `H-BC-05` Experiment goal-map/decision commitment

- **Kind and disposition:** `BLOCKCHAIN`; `DEFERRED_UNTIL_REAL_DECISIONS`. **Domain:** `time_transparency_identity`.
- **Canonical IDs:** `T-356`, `T-376`, `T-424`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-time_transparency_identity §5.6, principle.
- **Hypothesis:** D-time_transparency_identity §5.6, hypothesis для объекта заголовка.
- **Metric:** D-time_transparency_identity §5.6, metric set; card baseline в P-01.
- **Kill criterion:** D-time_transparency_identity §5.6, kill criterion.
- **Negative controls:** D-time_transparency_identity §5.6, negative controls + limitation classes карточки.
- **Rollback:** D-time_transparency_identity §5.6, rollback.
- **Sources:** [S62], [S61], [S21], [S44], [S69], [S70], [S59].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `Q1` Хранилище журнала и durability при обрыве

- **Kind and disposition:** `RESEARCH_Q`; `CROSSWALK_THROUGH_CANONICAL_IDS`. **Domain:** `storage_logging_observability`.
- **Canonical IDs:** `T-244`, `T-407`, `N-001`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-storage_logging_observability §5.11, principle.
- **Hypothesis:** D-storage_logging_observability §5.11, hypothesis для объекта заголовка.
- **Metric:** D-storage_logging_observability §5.11, metric set; card baseline в P-01.
- **Kill criterion:** D-storage_logging_observability §5.11, kill criterion.
- **Negative controls:** D-storage_logging_observability §5.11, negative controls + limitation classes карточки.
- **Rollback:** D-storage_logging_observability §5.11, rollback.
- **Sources:** [S75], [S74], [S64], [S45], [S05], [S18], [S22], [S44].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `Q2` JSONL против бинарных frames

- **Kind and disposition:** `RESEARCH_Q`; `CROSSWALK_THROUGH_CANONICAL_IDS`. **Domain:** `storage_logging_observability`.
- **Canonical IDs:** `T-244`, `T-406`, `T-424`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-storage_logging_observability §5.11, principle.
- **Hypothesis:** D-storage_logging_observability §5.11, hypothesis для объекта заголовка.
- **Metric:** D-storage_logging_observability §5.11, metric set; card baseline в P-01.
- **Kill criterion:** D-storage_logging_observability §5.11, kill criterion.
- **Negative controls:** D-storage_logging_observability §5.11, negative controls + limitation classes карточки.
- **Rollback:** D-storage_logging_observability §5.11, rollback.
- **Sources:** [S75], [S74], [S64], [S45], [S05], [S18], [S22], [S44].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `Q3` Fsync на событие или пакетами

- **Kind and disposition:** `RESEARCH_Q`; `CROSSWALK_THROUGH_CANONICAL_IDS`. **Domain:** `durable_state_recovery`.
- **Canonical IDs:** `T-244`, `T-407`, `N-001`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-durable_state_recovery §5.8, principle.
- **Hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `Q4` Обрыв, цепочка и torn tail

- **Kind and disposition:** `RESEARCH_Q`; `CROSSWALK_THROUGH_CANONICAL_IDS`. **Domain:** `durable_state_recovery`.
- **Canonical IDs:** `T-407`, `T-424`, `N-001`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-durable_state_recovery §5.8, principle.
- **Hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `Q5` Landlock, namespaces и seccomp coverage

- **Kind and disposition:** `RESEARCH_Q`; `CROSSWALK_THROUGH_CANONICAL_IDS`. **Domain:** `sandbox_security_identity`.
- **Canonical IDs:** `T-242`, `T-252`, `T-401`, `N-005`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-sandbox_security_identity §5.1, principle.
- **Hypothesis:** D-sandbox_security_identity §5.1, hypothesis для объекта заголовка.
- **Metric:** D-sandbox_security_identity §5.1, metric set; card baseline в P-01.
- **Kill criterion:** D-sandbox_security_identity §5.1, kill criterion.
- **Negative controls:** D-sandbox_security_identity §5.1, negative controls + limitation classes карточки.
- **Rollback:** D-sandbox_security_identity §5.1, rollback.
- **Sources:** [S33], [S43], [S80], [S32], [S25], [S12], [S10], [S24], [S58], [S16].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `Q6` Стоимость проверки и startup после обрыва

- **Kind and disposition:** `RESEARCH_Q`; `CROSSWALK_THROUGH_CANONICAL_IDS`. **Domain:** `durable_state_recovery`.
- **Canonical IDs:** `T-407`, `T-409`, `N-001`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-durable_state_recovery §5.8, principle.
- **Hypothesis:** D-durable_state_recovery §5.8, hypothesis для объекта заголовка.
- **Metric:** D-durable_state_recovery §5.8, metric set; card baseline в P-01.
- **Kill criterion:** D-durable_state_recovery §5.8, kill criterion.
- **Negative controls:** D-durable_state_recovery §5.8, negative controls + limitation classes карточки.
- **Rollback:** D-durable_state_recovery §5.8, rollback.
- **Sources:** [S22], [S18], [S20], [S19], [S75], [S74], [S07], [S33].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `PLAN-72` RESOURCE-GUARD и deferred lanes

- **Kind and disposition:** `HISTORICAL_PLAN`; `HISTORICAL_RECONCILE`. **Domain:** `governance_planning`.
- **Canonical IDs:** `T-408`, `T-421`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-governance_planning §5.16, principle.
- **Hypothesis:** D-governance_planning §5.16, hypothesis для объекта заголовка.
- **Metric:** D-governance_planning §5.16, metric set; card baseline в P-01.
- **Kill criterion:** D-governance_planning §5.16, kill criterion.
- **Negative controls:** D-governance_planning §5.16, negative controls + limitation classes карточки.
- **Rollback:** D-governance_planning §5.16, rollback.
- **Sources:** [S15], [S22], [S86], [S63], [S23], [S14], [S56].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `PLAN-73` NORM-PRIORITY

- **Kind and disposition:** `HISTORICAL_PLAN`; `HISTORICAL_RECONCILE`. **Domain:** `formal_verification_policy`.
- **Canonical IDs:** `T-242`, `T-249`, `T-405`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-formal_verification_policy §5.7, principle.
- **Hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `PLAN-74` INTERCHANGE

- **Kind and disposition:** `HISTORICAL_PLAN`; `HISTORICAL_RECONCILE`. **Domain:** `formal_verification_policy`.
- **Canonical IDs:** `T-242`, `T-405`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-formal_verification_policy §5.7, principle.
- **Hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `PLAN-75` ENFORCEABILITY

- **Kind and disposition:** `HISTORICAL_PLAN`; `HISTORICAL_RECONCILE`. **Domain:** `formal_verification_policy`.
- **Canonical IDs:** `T-242`, `T-405`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-formal_verification_policy §5.7, principle.
- **Hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `PLAN-76` NORMS-PIPELINE

- **Kind and disposition:** `HISTORICAL_PLAN`; `HISTORICAL_RECONCILE`. **Domain:** `formal_verification_policy`.
- **Canonical IDs:** `T-142`, `T-242`, `T-249`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-formal_verification_policy §5.7, principle.
- **Hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `PLAN-77` INTERFACE-SEMANTICS

- **Kind and disposition:** `HISTORICAL_PLAN`; `HISTORICAL_RECONCILE`. **Domain:** `formal_verification_policy`.
- **Canonical IDs:** `T-242`, `T-249`, `T-405`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-formal_verification_policy §5.7, principle.
- **Hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `PLAN-78` ASSUMPTIONS-REGISTRY

- **Kind and disposition:** `HISTORICAL_PLAN`; `HISTORICAL_RECONCILE`. **Domain:** `truth_evidence`.
- **Canonical IDs:** `T-410`, `T-424`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-truth_evidence §5.15, principle.
- **Hypothesis:** D-truth_evidence §5.15, hypothesis для объекта заголовка.
- **Metric:** D-truth_evidence §5.15, metric set; card baseline в P-01.
- **Kill criterion:** D-truth_evidence §5.15, kill criterion.
- **Negative controls:** D-truth_evidence §5.15, negative controls + limitation classes карточки.
- **Rollback:** D-truth_evidence §5.15, rollback.
- **Sources:** [S38], [S44], [S72], [S05], [S06], [S02], [S66].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `PLAN-79` ADEQUACY

- **Kind and disposition:** `HISTORICAL_PLAN`; `HISTORICAL_RECONCILE`. **Domain:** `formal_verification_policy`.
- **Canonical IDs:** `T-242`, `T-405`, `T-410`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-formal_verification_policy §5.7, principle.
- **Hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `Q0` Истина, безопасность и владельческие решения

- **Kind and disposition:** `OPTIMAL_LANE`; `CURRENT_BUT_RECONCILE_WITH_LATER_OWNER_DIRECTION`. **Domain:** `governance_planning`.
- **Canonical IDs:** `T-396`, `T-400`, `T-419`, `T-424`, `N-010`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-governance_planning §5.16, principle.
- **Hypothesis:** D-governance_planning §5.16, hypothesis для объекта заголовка.
- **Metric:** D-governance_planning §5.16, metric set; card baseline в P-01.
- **Kill criterion:** D-governance_planning §5.16, kill criterion.
- **Negative controls:** D-governance_planning §5.16, negative controls + limitation classes карточки.
- **Rollback:** D-governance_planning §5.16, rollback.
- **Sources:** [S15], [S22], [S86], [S63], [S23], [S14], [S56].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `Q1` Кодинг без сети и shell

- **Kind and disposition:** `OPTIMAL_LANE`; `OWNER_CONFLICT_REQUIRES_EXPLICIT_DECISION`. **Domain:** `coding_workbench`.
- **Canonical IDs:** `T-316`, `T-427`, `T-428`, `N-005`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-coding_workbench §5.2, principle.
- **Hypothesis:** D-coding_workbench §5.2, hypothesis для объекта заголовка.
- **Metric:** D-coding_workbench §5.2, metric set; card baseline в P-01.
- **Kill criterion:** D-coding_workbench §5.2, kill criterion.
- **Negative controls:** D-coding_workbench §5.2, negative controls + limitation classes карточки.
- **Rollback:** D-coding_workbench §5.2, rollback.
- **Sources:** [S27], [S28], [S40], [S33], [S43], [S51], [S52], [S37].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `Q2` Сеть после deterministic corpus

- **Kind and disposition:** `OPTIMAL_LANE`; `OWNER_CONFLICT_REQUIRES_EXPLICIT_DECISION`. **Domain:** `web_browser_network`.
- **Canonical IDs:** `T-395`, `T-429`, `N-008`, `N-012`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-web_browser_network §5.3, principle.
- **Hypothesis:** D-web_browser_network §5.3, hypothesis для объекта заголовка.
- **Metric:** D-web_browser_network §5.3, metric set; card baseline в P-01.
- **Kill criterion:** D-web_browser_network §5.3, kill criterion.
- **Negative controls:** D-web_browser_network §5.3, negative controls + limitation classes карточки.
- **Rollback:** D-web_browser_network §5.3, rollback.
- **Sources:** [S29], [S41], [S53], [S32], [S24], [S49], [S82].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `Q3` Архитектура и самоподдержание

- **Kind and disposition:** `OPTIMAL_LANE`; `HOLD_QF_NO_GO`. **Domain:** `coordination_organization`.
- **Canonical IDs:** `T-318`, `T-351`, `T-431`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-coordination_organization §5.13, principle.
- **Hypothesis:** D-coordination_organization §5.13, hypothesis для объекта заголовка.
- **Metric:** D-coordination_organization §5.13, metric set; card baseline в P-01.
- **Kill criterion:** D-coordination_organization §5.13, kill criterion.
- **Negative controls:** D-coordination_organization §5.13, negative controls + limitation classes карточки.
- **Rollback:** D-coordination_organization §5.13, rollback.
- **Sources:** [S54], [S17], [S01], [S55], [S27], [S48], [S57], [S15], [S63].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `Q4` Исследовательский фронт без runtime powers

- **Kind and disposition:** `OPTIMAL_LANE`; `RESEARCH_ONLY`. **Domain:** `research_evaluation`.
- **Canonical IDs:** `T-400`, `T-430`, `N-007`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-research_evaluation §5.14, principle.
- **Hypothesis:** D-research_evaluation §5.14, hypothesis для объекта заголовка.
- **Metric:** D-research_evaluation §5.14, metric set; card baseline в P-01.
- **Kill criterion:** D-research_evaluation §5.14, kill criterion.
- **Negative controls:** D-research_evaluation §5.14, negative controls + limitation classes карточки.
- **Rollback:** D-research_evaluation §5.14, rollback.
- **Sources:** [S38], [S29], [S41], [S50], [S57], [S06], [S02], [S51], [S23], [S48].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `EXT-001` Logs

- **Kind and disposition:** `EXTERNAL_PLAN`; `ACTIVE_CROSSWALK`. **Domain:** `storage_logging_observability`.
- **Canonical IDs:** `T-244`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-storage_logging_observability §5.11, principle.
- **Hypothesis:** D-storage_logging_observability §5.11, hypothesis для объекта заголовка.
- **Metric:** D-storage_logging_observability §5.11, metric set; card baseline в P-01.
- **Kill criterion:** D-storage_logging_observability §5.11, kill criterion.
- **Negative controls:** D-storage_logging_observability §5.11, negative controls + limitation classes карточки.
- **Rollback:** D-storage_logging_observability §5.11, rollback.
- **Sources:** [S75], [S74], [S64], [S45], [S05], [S18], [S22], [S44].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `EXT-002` Latency

- **Kind and disposition:** `EXTERNAL_PLAN`; `ACTIVE_CROSSWALK`. **Domain:** `inference_performance_small_models`.
- **Canonical IDs:** `T-243`, `T-233`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-inference_performance_small_models §5.12, principle.
- **Hypothesis:** D-inference_performance_small_models §5.12, hypothesis для объекта заголовка.
- **Metric:** D-inference_performance_small_models §5.12, metric set; card baseline в P-01.
- **Kill criterion:** D-inference_performance_small_models §5.12, kill criterion.
- **Negative controls:** D-inference_performance_small_models §5.12, negative controls + limitation classes карточки.
- **Rollback:** D-inference_performance_small_models §5.12, rollback.
- **Sources:** [S79], [S47], [S34], [S77], [S30], [S65], [S85], [S03].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `EXT-003` Verified kernel

- **Kind and disposition:** `EXTERNAL_PLAN`; `ACTIVE_CROSSWALK`. **Domain:** `formal_verification_policy`.
- **Canonical IDs:** `T-245`, `T-250`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-formal_verification_policy §5.7, principle.
- **Hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `EXT-004` Typography

- **Kind and disposition:** `EXTERNAL_PLAN`; `PARTLY_SUPERSEDED_RECONCILE`. **Domain:** `ui_hci_accessibility`.
- **Canonical IDs:** `T-246`, `T-378`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-ui_hci_accessibility §5.4, principle.
- **Hypothesis:** D-ui_hci_accessibility §5.4, hypothesis для объекта заголовка.
- **Metric:** D-ui_hci_accessibility §5.4, metric set; card baseline в P-01.
- **Kill criterion:** D-ui_hci_accessibility §5.4, kill criterion.
- **Negative controls:** D-ui_hci_accessibility §5.4, negative controls + limitation classes карточки.
- **Rollback:** D-ui_hci_accessibility §5.4, rollback.
- **Sources:** [S81], [S87], [S86], [S42], [S76], [S23].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `EXT-005` Parts contracts

- **Kind and disposition:** `EXTERNAL_PLAN`; `ACTIVE_CROSSWALK`. **Domain:** `p2p_interoperability`.
- **Canonical IDs:** `T-249`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-p2p_interoperability §5.10, principle.
- **Hypothesis:** D-p2p_interoperability §5.10, hypothesis для объекта заголовка.
- **Metric:** D-p2p_interoperability §5.10, metric set; card baseline в P-01.
- **Kill criterion:** D-p2p_interoperability §5.10, kill criterion.
- **Negative controls:** D-p2p_interoperability §5.10, negative controls + limitation classes карточки.
- **Rollback:** D-p2p_interoperability §5.10, rollback.
- **Sources:** [S36], [S01], [S55], [S31], [S83], [S57], [S15].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `EXT-006` Walls и bridges verification

- **Kind and disposition:** `EXTERNAL_PLAN`; `ACTIVE_CROSSWALK`. **Domain:** `formal_verification_policy`.
- **Canonical IDs:** `T-242`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-formal_verification_policy §5.7, principle.
- **Hypothesis:** D-formal_verification_policy §5.7, hypothesis для объекта заголовка.
- **Metric:** D-formal_verification_policy §5.7, metric set; card baseline в P-01.
- **Kill criterion:** D-formal_verification_policy §5.7, kill criterion.
- **Negative controls:** D-formal_verification_policy §5.7, negative controls + limitation classes карточки.
- **Rollback:** D-formal_verification_policy §5.7, rollback.
- **Sources:** [S11], [S09], [S39], [S04], [S46], [S13], [S71], [S26], [S78], [S07].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `EXT-007` Automatic AGENT-GUIDE

- **Kind and disposition:** `EXTERNAL_PLAN`; `ACTIVE_CROSSWALK`. **Domain:** `governance_planning`.
- **Canonical IDs:** `T-237`, `T-398`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-governance_planning §5.16, principle.
- **Hypothesis:** D-governance_planning §5.16, hypothesis для объекта заголовка.
- **Metric:** D-governance_planning §5.16, metric set; card baseline в P-01.
- **Kill criterion:** D-governance_planning §5.16, kill criterion.
- **Negative controls:** D-governance_planning §5.16, negative controls + limitation classes карточки.
- **Rollback:** D-governance_planning §5.16, rollback.
- **Sources:** [S15], [S22], [S86], [S63], [S23], [S14], [S56].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `WAVE2-M1` Parts and contracts, крупный внешний пакет

- **Kind and disposition:** `EXTERNAL_PLAN`; `DEFERRED_COORDINATION_OVERHEAD_AUDIT`. **Domain:** `coordination_organization`.
- **Canonical IDs:** `T-249`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-coordination_organization §5.13, principle.
- **Hypothesis:** D-coordination_organization §5.13, hypothesis для объекта заголовка.
- **Metric:** D-coordination_organization §5.13, metric set; card baseline в P-01.
- **Kill criterion:** D-coordination_organization §5.13, kill criterion.
- **Negative controls:** D-coordination_organization §5.13, negative controls + limitation classes карточки.
- **Rollback:** D-coordination_organization §5.13, rollback.
- **Sources:** [S54], [S17], [S01], [S55], [S27], [S48], [S57], [S15], [S63].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `WAVE2-M2` Observability и logs, крупный внешний пакет

- **Kind and disposition:** `EXTERNAL_PLAN`; `DEFERRED_COORDINATION_OVERHEAD_AUDIT`. **Domain:** `coordination_organization`.
- **Canonical IDs:** `T-244`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-coordination_organization §5.13, principle.
- **Hypothesis:** D-coordination_organization §5.13, hypothesis для объекта заголовка.
- **Metric:** D-coordination_organization §5.13, metric set; card baseline в P-01.
- **Kill criterion:** D-coordination_organization §5.13, kill criterion.
- **Negative controls:** D-coordination_organization §5.13, negative controls + limitation classes карточки.
- **Rollback:** D-coordination_organization §5.13, rollback.
- **Sources:** [S54], [S17], [S01], [S55], [S27], [S48], [S57], [S15], [S63].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `WAVE2-M3` Latency, streaming и cache, крупный внешний пакет

- **Kind and disposition:** `EXTERNAL_PLAN`; `DEFERRED_COORDINATION_OVERHEAD_AUDIT`. **Domain:** `coordination_organization`.
- **Canonical IDs:** `T-223`, `T-234`, `T-243`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-coordination_organization §5.13, principle.
- **Hypothesis:** D-coordination_organization §5.13, hypothesis для объекта заголовка.
- **Metric:** D-coordination_organization §5.13, metric set; card baseline в P-01.
- **Kill criterion:** D-coordination_organization §5.13, kill criterion.
- **Negative controls:** D-coordination_organization §5.13, negative controls + limitation classes карточки.
- **Rollback:** D-coordination_organization §5.13, rollback.
- **Sources:** [S54], [S17], [S01], [S55], [S27], [S48], [S57], [S15], [S63].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `WAVE2-M4` UI system, крупный внешний пакет

- **Kind and disposition:** `EXTERNAL_PLAN`; `DEFERRED_COORDINATION_OVERHEAD_AUDIT`. **Domain:** `coordination_organization`.
- **Canonical IDs:** `T-374`, `T-377`, `T-378`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-coordination_organization §5.13, principle.
- **Hypothesis:** D-coordination_organization §5.13, hypothesis для объекта заголовка.
- **Metric:** D-coordination_organization §5.13, metric set; card baseline в P-01.
- **Kill criterion:** D-coordination_organization §5.13, kill criterion.
- **Negative controls:** D-coordination_organization §5.13, negative controls + limitation classes карточки.
- **Rollback:** D-coordination_organization §5.13, rollback.
- **Sources:** [S54], [S17], [S01], [S55], [S27], [S48], [S57], [S15], [S63].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `WAVE2-M5` Kernel и TCB, крупный внешний пакет

- **Kind and disposition:** `EXTERNAL_PLAN`; `DEFERRED_COORDINATION_OVERHEAD_AUDIT`. **Domain:** `coordination_organization`.
- **Canonical IDs:** `T-245`, `T-250`, `T-242`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-coordination_organization §5.13, principle.
- **Hypothesis:** D-coordination_organization §5.13, hypothesis для объекта заголовка.
- **Metric:** D-coordination_organization §5.13, metric set; card baseline в P-01.
- **Kill criterion:** D-coordination_organization §5.13, kill criterion.
- **Negative controls:** D-coordination_organization §5.13, negative controls + limitation classes карточки.
- **Rollback:** D-coordination_organization §5.13, rollback.
- **Sources:** [S54], [S17], [S01], [S55], [S27], [S48], [S57], [S15], [S63].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `WAVE2-M6` Agent Runtime, крупный внешний пакет

- **Kind and disposition:** `EXTERNAL_PLAN`; `DEFERRED_COORDINATION_OVERHEAD_AUDIT`. **Domain:** `coordination_organization`.
- **Canonical IDs:** `T-201`, `T-222`, `T-224`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-coordination_organization §5.13, principle.
- **Hypothesis:** D-coordination_organization §5.13, hypothesis для объекта заголовка.
- **Metric:** D-coordination_organization §5.13, metric set; card baseline в P-01.
- **Kill criterion:** D-coordination_organization §5.13, kill criterion.
- **Negative controls:** D-coordination_organization §5.13, negative controls + limitation classes карточки.
- **Rollback:** D-coordination_organization §5.13, rollback.
- **Sources:** [S54], [S17], [S01], [S55], [S27], [S48], [S57], [S15], [S63].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `WAVE2-M7` Security и Recovery, крупный внешний пакет

- **Kind and disposition:** `EXTERNAL_PLAN`; `DEFERRED_COORDINATION_OVERHEAD_AUDIT`. **Domain:** `coordination_organization`.
- **Canonical IDs:** `T-395`, `T-419`, `N-001`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-coordination_organization §5.13, principle.
- **Hypothesis:** D-coordination_organization §5.13, hypothesis для объекта заголовка.
- **Metric:** D-coordination_organization §5.13, metric set; card baseline в P-01.
- **Kill criterion:** D-coordination_organization §5.13, kill criterion.
- **Negative controls:** D-coordination_organization §5.13, negative controls + limitation classes карточки.
- **Rollback:** D-coordination_organization §5.13, rollback.
- **Sources:** [S54], [S17], [S01], [S55], [S27], [S48], [S57], [S15], [S63].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `WAVE2-M8` Release, CI и Installer, крупный внешний пакет

- **Kind and disposition:** `EXTERNAL_PLAN`; `DEFERRED_COORDINATION_OVERHEAD_AUDIT`. **Domain:** `coordination_organization`.
- **Canonical IDs:** `T-236`, `T-425`, `N-009`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-coordination_organization §5.13, principle.
- **Hypothesis:** D-coordination_organization §5.13, hypothesis для объекта заголовка.
- **Metric:** D-coordination_organization §5.13, metric set; card baseline в P-01.
- **Kill criterion:** D-coordination_organization §5.13, kill criterion.
- **Negative controls:** D-coordination_organization §5.13, negative controls + limitation classes карточки.
- **Rollback:** D-coordination_organization §5.13, rollback.
- **Sources:** [S54], [S17], [S01], [S55], [S27], [S48], [S57], [S15], [S63].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `WAVE2-M9` Memory, Evidence и interoperability, крупный внешний пакет

- **Kind and disposition:** `EXTERNAL_PLAN`; `DEFERRED_COORDINATION_OVERHEAD_AUDIT`. **Domain:** `coordination_organization`.
- **Canonical IDs:** `T-219`, `T-356`, `T-424`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-coordination_organization §5.13, principle.
- **Hypothesis:** D-coordination_organization §5.13, hypothesis для объекта заголовка.
- **Metric:** D-coordination_organization §5.13, metric set; card baseline в P-01.
- **Kill criterion:** D-coordination_organization §5.13, kill criterion.
- **Negative controls:** D-coordination_organization §5.13, negative controls + limitation classes карточки.
- **Rollback:** D-coordination_organization §5.13, rollback.
- **Sources:** [S54], [S17], [S01], [S55], [S27], [S48], [S57], [S15], [S63].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

##### `F-01/M10` Residual small specialized models, distant research

- **Kind and disposition:** `EXTERNAL_PLAN`; `FUTURE_RESEARCH_NOT_CURRENT_WAVE2`. **Domain:** `inference_performance_small_models`.
- **Canonical IDs:** `T-430`, `T-243`. **Duplicate crosswalk:** DP-01.
- **Assignment:** DP-02. **Owner gate:** DP-03.
- **Principle:** D-inference_performance_small_models §5.12, principle.
- **Hypothesis:** D-inference_performance_small_models §5.12, hypothesis для объекта заголовка.
- **Metric:** D-inference_performance_small_models §5.12, metric set; card baseline в P-01.
- **Kill criterion:** D-inference_performance_small_models §5.12, kill criterion.
- **Negative controls:** D-inference_performance_small_models §5.12, negative controls + limitation classes карточки.
- **Rollback:** D-inference_performance_small_models §5.12, rollback.
- **Sources:** [S79], [S47], [S34], [S77], [S30], [S65], [S85], [S03].
- **Prereg:** P-01 через canonical cards. **Evidence required:** E-01 + canonical raw evidence и N-010 receipt. **Dispatchable now:** `false`.

### 10.2. Все 494 document instances на research pin

Future markers и identifiers показаны только как metadata. Raw marker contents и document bodies не воспроизводятся. Эти counts не выдаются за current HEAD; post-pin delta находится в разделе 3.

| Repo-relative path | Domain | Markers | Identifiers | Disposition | Duplicate group | Digests match | Action refs |
|---|---|---|---|---|---|---|---|
| `coordination/README.md` | p2p_interoperability | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `coordination/TEMPLATE.md` | p2p_interoperability | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/ADR-0002-evidence-plane.md` | truth_evidence | 0 | 1 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/ADR-0003-own-harness.md` | coding_workbench | 2 | 1 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0004-server-host.md` | web_browser_network | 0 | 1 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/ADR-0005-core-and-shells.md` | ui_hci_accessibility | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/ADR-0006-self-modifying-layer.md` | coding_workbench | 1 | 8 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0007-egress-gateway.md` | web_browser_network | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0008-transport-and-rendezvous.md` | web_browser_network | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0009-harness-as-system.md` | web_browser_network | 1 | 1 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0010-one-image-four-forms.md` | governance_planning | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/ADR-0011-kernel-and-userspace.md` | formal_verification_policy | 2 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0012-language-per-layer.md` | coding_workbench | 0 | 1 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/ADR-0013-reserve-networks.md` | web_browser_network | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/ADR-0014-subsystems.md` | formal_verification_policy | 0 | 1 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/ADR-0015-recursive-improvement.md` | formal_verification_policy | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0016-own-language.md` | coding_workbench | 2 | 1 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0017-audit-and-council.md` | memory_knowledge_context | 2 | 1 | HISTORICAL_AUDIT_INPUT | 1 | True | нет |
| `docs/ADR-0018-knowledge-transfer.md` | memory_knowledge_context | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0019-network-is-external.md` | web_browser_network | 1 | 1 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0020-task-profiles.md` | formal_verification_policy | 1 | 1 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0021-classifier.md` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/ADR-0022-routing-rules-first.md` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/ADR-0023-repetition-to-code.md` | coding_workbench | 2 | 1 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0024-hohfeld-boundaries.md` | formal_verification_policy | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0025-tool-propagation.md` | storage_logging_observability | 1 | 1 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0026-semantic-routing.md` | storage_logging_observability | 0 | 3 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/ADR-0027-response-types.md` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/ADR-0028-command-carrier.md` | p2p_interoperability | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/ADR-0029-core-assumption.md` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/ADR-0030-wsl-os.md` | coding_workbench | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0031-os-choice.md` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/ADR-0032-web-access.md` | web_browser_network | 2 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0033-kernel-choice.md` | formal_verification_policy | 0 | 2 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/ADR-0034-request-field.md` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/ADR-0035-rust-core.md` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/ADR-0036-kernel-6.18.md` | formal_verification_policy | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0037-own-kernel-build.md` | release_supply_chain_provenance | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/ADR-0038-kernel-config.md` | formal_verification_policy | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0039-entropy.md` | sandbox_security_identity | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/ADR-0040-loop-in-kernel.md` | formal_verification_policy | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0041-loop-placement.md` | sandbox_security_identity | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0042-rust-loop-protocol.md` | coding_workbench | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0043-tools-first-principles.md` | web_browser_network | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0044-udp-rule.md` | sandbox_security_identity | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0045-crypto-choice.md` | sandbox_security_identity | 2 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0046-bridge.md` | web_browser_network | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/ADR-0047-provider-contract.md` | inference_performance_small_models | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0048-claim-anchor.md` | time_transparency_identity | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0049-acceptance-outside-room.md` | truth_evidence | 4 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0050-loop-prompt-history.md` | governance_planning | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0051-resume-after-crash.md` | durable_state_recovery | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/ADR-0052-flail-is-diagnostic.md` | truth_evidence | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/ADR-0053-harness-admin.md` | memory_knowledge_context | 4 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0054-net-for-agents.md` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/ADR-0055-fast-gate-no-live.md` | release_supply_chain_provenance | 3 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0056-hsj2-kind-in-crc.md` | coding_workbench | 2 | 1 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0057-audit-probe-coverage.md` | research_evaluation | 1 | 0 | HISTORICAL_AUDIT_INPUT | 1 | True | нет |
| `docs/ADR-0058-coverage-strict-verdict.md` | truth_evidence | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0059-continuity-test.md` | formal_verification_policy | 14 | 6 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0060-continuity-r2.md` | truth_evidence | 14 | 6 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0061-lean-namespace.md` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/ADR-0062-verify-repo.md` | formal_verification_policy | 4 | 1 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0063-instrument-domain-declaration.md` | coding_workbench | 3 | 1 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0067-callgraph-host-dep.md` | formal_verification_policy | 2 | 2 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ADR-0068-crypto-hierarchy.md` | sandbox_security_identity | 5 | 9 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-137`, `T-138`, `T-139`, `T-140`, `T-141`, `T-142`, `T-143`, `T-235`, `T-240` |
| `docs/AGENT-ENV-FULL-AUDIT-TRIAGE-20261219.md` | formal_verification_policy | 12 | 56 | HISTORICAL_AUDIT_INPUT | 2 | True | `T-306`, `T-309`, `T-311`, `T-314`, `T-317`, `T-318`, `T-359`, `T-360`, `T-361`, `T-362`, `T-366`, `T-374`, `T-376`, `T-379`, `T-384`, `T-385`, `T-390`, `T-395`, `T-396`, `T-397`, `T-398`, `T-400`, `T-401`, `T-402`, `T-403`, `T-405`, `T-406`, `T-407`, `T-408`, `T-409`, `T-410` |
| `docs/AGENT-ENV-INBOX-AUDIT-TRIAGE-20261219.md` | memory_knowledge_context | 5 | 17 | HISTORICAL_AUDIT_INPUT | 2 | True | `T-352`, `T-353`, `T-356`, `T-357`, `T-359`, `T-360`, `T-361`, `T-362`, `T-363`, `T-364`, `T-365`, `T-366`, `T-368` |
| `docs/AGENT-ENV-INBOX-R2-AUDIT-TRIAGE-20261219.md` | memory_knowledge_context | 8 | 23 | HISTORICAL_AUDIT_INPUT | 2 | True | `T-353`, `T-355`, `T-356`, `T-357`, `T-359`, `T-360`, `T-361`, `T-362`, `T-363`, `T-365`, `T-366`, `T-368`, `T-370`, `T-371`, `T-372` |
| `docs/AGENT-ENV-SYSTEM-AUDIT-TRIAGE-20261219.md` | research_evaluation | 10 | 39 | HISTORICAL_AUDIT_INPUT | 2 | True | `T-121`, `T-309`, `T-317`, `T-318`, `T-345`, `T-347`, `T-355`, `T-359`, `T-361`, `T-362`, `T-363`, `T-364`, `T-365`, `T-366`, `T-370`, `T-371`, `T-374`, `T-376`, `T-379`, `T-385`, `T-387`, `T-390`, `T-391`, `T-392`, `T-393`, `T-394`, `T-395`, `T-396`, `T-397`, `T-398`, `T-399`, `T-400` |
| `docs/AGENT-ENV-UI-AUDIT-TRIAGE-20261219.md` | ui_hci_accessibility | 5 | 21 | HISTORICAL_AUDIT_INPUT | 1 | True | `T-344`, `T-345`, `T-354`, `T-355`, `T-356`, `T-357`, `T-359`, `T-360`, `T-361`, `T-362`, `T-366`, `T-368`, `T-374`, `T-376`, `T-377`, `T-378` |
| `docs/AGENT-ENV-UI-CODE-AUDIT-TRIAGE-20261219.md` | ui_hci_accessibility | 5 | 16 | HISTORICAL_AUDIT_INPUT | 2 | True | `T-360`, `T-361`, `T-362`, `T-374`, `T-378`, `T-379`, `T-380`, `T-381`, `T-382`, `T-383`, `T-384` |
| `docs/AGENT-ENV-UI-REVIEW-ARTIFACT-TRIAGE-20261219.md` | ui_hci_accessibility | 2 | 14 | HISTORICAL_AUDIT_INPUT | 2 | True | `T-360`, `T-361`, `T-362`, `T-374`, `T-378`, `T-379`, `T-380`, `T-381`, `T-382`, `T-383`, `T-384`, `T-385` |
| `docs/AGENT-ENV-UI-STATIC-AUDIT-TRIAGE-20261219.md` | ui_hci_accessibility | 9 | 14 | HISTORICAL_AUDIT_INPUT | 2 | True | `T-347`, `T-362`, `T-374`, `T-378`, `T-379`, `T-381`, `T-382`, `T-383`, `T-384`, `T-385`, `T-386`, `T-387` |
| `docs/AGENT-ENV-WIDE-AUDIT-TRIAGE-20261219.md` | durable_state_recovery | 9 | 125 | HISTORICAL_AUDIT_INPUT | 2 | True | `T-195`, `T-196`, `T-338`, `T-347`, `T-356`, `T-360`, `T-361`, `T-364`, `T-365`, `T-366`, `T-368`, `T-371`, `T-376`, `T-379`, `T-380`, `T-385`, `T-386`, `T-390`, `T-391`, `T-392`, `T-393`, `T-394`, `T-395`, `T-397`, `T-398`, `T-399`, `T-400`, `T-401`, `T-402`, `T-403`, `T-407`, `T-408`, `T-411`, `T-412`, `T-413`, `T-414`, `T-415`, `T-416`, `T-417`, `T-418`, `T-419`, `T-420`, `T-421`, `T-422`, `T-423`, `T-424`, `T-425`, `T-426` |
| `docs/AGENT-ENVIRONMENT-AUDIT-TRIAGE-20261219.md` | coding_workbench | 13 | 34 | HISTORICAL_AUDIT_INPUT | 1 | True | `T-317`, `T-318`, `T-346`, `T-347`, `T-350`, `T-351`, `T-352`, `T-353`, `T-354`, `T-355`, `T-356`, `T-357`, `T-359`, `T-360`, `T-361`, `T-362`, `T-363`, `T-364`, `T-365`, `T-366`, `T-367` |
| `docs/AGENT-GUIDE.md` | coding_workbench | 8 | 3 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ANSWER-SHEET.md` | governance_planning | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/API-PROVIDER-LAW.md` | formal_verification_policy | 10 | 8 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-137`, `T-138`, `T-140`, `T-141`, `T-142`, `T-143`, `T-144`, `T-146` |
| `docs/ARCHITECTURE.md` | time_transparency_identity | 4 | 8 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-302`, `T-312`, `T-317`, `T-318`, `T-402`, `T-403` |
| `docs/ASK-USER-T160.md` | ui_hci_accessibility | 5 | 5 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-152`, `T-157` |
| `docs/ASSESSMENT.md` | formal_verification_policy | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ASSUMPTIONS.md` | formal_verification_policy | 9 | 1 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ASSURANCE-GRAPH.md` | coding_workbench | 2 | 1 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/AUDIT-2-P0-NOTES.md` | sandbox_security_identity | 5 | 5 | HISTORICAL_AUDIT_INPUT | 1 | True | `T-302`, `T-305`, `T-306` |
| `docs/AUDIT-2026-10-29.md` | governance_planning | 1 | 1 | HISTORICAL_AUDIT_INPUT | 1 | True | нет |
| `docs/AUDIT-PLAN.md` | truth_evidence | 20 | 7 | HISTORICAL_AUDIT_INPUT | 1 | True | нет |
| `docs/AUDIT-STATE.md` | truth_evidence | 0 | 0 | HISTORICAL_AUDIT_INPUT | 1 | True | нет |
| `docs/AUDIT-TRIAGE-20261218.md` | sandbox_security_identity | 10 | 11 | HISTORICAL_AUDIT_INPUT | 1 | True | `T-344`, `T-345`, `T-346`, `T-347`, `T-348`, `T-349`, `T-400`, `T-401`, `T-402` |
| `docs/AUTO-POOL-R1.md` | coordination_organization | 15 | 10 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-317`, `T-318`, `T-345`, `T-346`, `T-347`, `T-350`, `T-351`, `T-352` |
| `docs/AUTONOMY-AUDIT-R0.md` | formal_verification_policy | 3 | 7 | HISTORICAL_AUDIT_INPUT | 1 | True | `T-302`, `T-343`, `T-344`, `T-345`, `T-346` |
| `docs/BARE-MODE.md` | governance_planning | 0 | 1 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/BIG-TASKS-T157.md` | coding_workbench | 18 | 23 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-139`, `T-140`, `T-144`, `T-146`, `T-152`, `T-155`, `T-157`, `T-257`, `T-261`, `T-262`, `T-264` |
| `docs/BLOCKCHAIN-HERNESS-R0.md` | time_transparency_identity | 13 | 20 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-317`, `T-318`, `T-338` |
| `docs/BOARD-ARCHIVE.md` | truth_evidence | 5 | 18 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-137`, `T-138`, `T-140`, `T-141`, `T-142`, `T-143`, `T-144`, `T-152`, `T-235`, `T-240`, `T-263`, `T-317`, `T-346`, `T-352`, `T-353`, `T-360`, `T-379`, `T-380` |
| `docs/BRIEF.md` | governance_planning | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/CATALOG.md` | truth_evidence | 2 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/CELL-FORGE.md` | coordination_organization | 2 | 2 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-126` |
| `docs/CHAT-INGRESS-R1.md` | storage_logging_observability | 2 | 5 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-340`, `T-357`, `T-363`, `T-364` |
| `docs/CODE-WORKBENCH-R0.md` | coding_workbench | 1 | 2 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-427`, `T-429` |
| `docs/COMPATIBILITY-GAS.md` | p2p_interoperability | 11 | 8 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-138`, `T-140`, `T-141`, `T-142`, `T-143`, `T-144`, `T-146` |
| `docs/CONSTITUTION-v0-2026-11-16.md` | formal_verification_policy | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/CONTEXT-API-R0.md` | memory_knowledge_context | 1 | 7 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-350`, `T-355`, `T-360`, `T-366`, `T-371` |
| `docs/CONTINUE.md` | ui_hci_accessibility | 2 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/COORDINATION-FAILCLOSED-R1.md` | durable_state_recovery | 2 | 4 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-415` |
| `docs/CRITERIA.md` | formal_verification_policy | 10 | 13 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/CRYPTO-DESIGN.md` | sandbox_security_identity | 6 | 8 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-137`, `T-138`, `T-139`, `T-140`, `T-141`, `T-143`, `T-235`, `T-240` |
| `docs/CYCLE.md` | research_evaluation | 9 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/D-130-OWNER-A-PILOT.md` | ui_hci_accessibility | 7 | 12 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-317`, `T-318`, `T-324`, `T-326`, `T-328`, `T-329` |
| `docs/DECISION-0001-base-os-language.md` | sandbox_security_identity | 0 | 1 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/DECISION-OS.md` | formal_verification_policy | 0 | 1 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/DECISIONS-R5-2026-11-16.md` | sandbox_security_identity | 3 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/DECISIONS-R8-2026-11-17.md` | coding_workbench | 1 | 2 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/DEPTH.md` | formal_verification_policy | 3 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/DESIGN-0002-tool-generation.md` | formal_verification_policy | 6 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/DEV-MODE-R0.md` | sandbox_security_identity | 1 | 4 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-252`, `T-427`, `T-428`, `T-429` |
| `docs/DEVELOPMENT.md` | coding_workbench | 1 | 1 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `docs/DYNAMIC-RECOVERY-R0.md` | durable_state_recovery | 4 | 2 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-407` |
| `docs/EGRESS-ENFORCEMENT-R1.md` | web_browser_network | 5 | 3 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-312`, `T-403` |
| `docs/ELIMINATION-CYCLE.md` | truth_evidence | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/EVIDENCE.md` | truth_evidence | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/EXTERNAL-QUESTIONS-2026-11-16.md` | formal_verification_policy | 2 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/EXTERNAL-QUESTIONS-R2.md` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/EXTERNAL-QUESTIONS-R3.md` | sandbox_security_identity | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/EXTERNAL-QUESTIONS-R4.md` | formal_verification_policy | 16 | 6 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/EXTERNAL-QUESTIONS-R5.md` | formal_verification_policy | 21 | 1 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/EXTERNAL-QUESTIONS-R6.md` | coding_workbench | 4 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/EXTERNAL-QUESTIONS-R7.md` | coding_workbench | 5 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/EXTERNAL-QUESTIONS-R8.md` | sandbox_security_identity | 6 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/EXTERNAL-QUESTIONS-R9-ADDENDUM.md` | coding_workbench | 3 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/EXTERNAL-QUESTIONS-R9-BRIDGES.md` | sandbox_security_identity | 5 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/EXTERNAL-QUESTIONS-R9.2.md` | formal_verification_policy | 6 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/FIT-CHECK.md` | sandbox_security_identity | 0 | 2 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/GAS-BRIDGE-P1.md` | p2p_interoperability | 3 | 6 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-138`, `T-140`, `T-141`, `T-142`, `T-143`, `T-144` |
| `docs/GOAL-MAP-R0.md` | memory_knowledge_context | 7 | 2 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-318` |
| `docs/GOAL-MAP-R2-VISUAL-R0.md` | ui_hci_accessibility | 5 | 2 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-339`, `T-342` |
| `docs/GOAL.md` | governance_planning | 4 | 7 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-317`, `T-318` |
| `docs/GTD-HERNESS-R0.md` | memory_knowledge_context | 13 | 4 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-317`, `T-318`, `T-339` |
| `docs/HARNESSES.md` | durable_state_recovery | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/HERNESS-OPTIMAL-PLAN-2026-12-18.md` | governance_planning | 111 | 103 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-286`, `T-288`, `T-290`, `T-292`, `T-295`, `T-298`, `T-301`, `T-302`, `T-303`, `T-304`, `T-305`, `T-306`, `T-307`, `T-308`, `T-309`, `T-310`, `T-311`, `T-312`, `T-313`, `T-314`, `T-315`, `T-316`, `T-317`, `T-318`, `T-319`, `T-320`, `T-321`, `T-322`, `T-323`, `T-324`, `T-326`, `T-327`, `T-328`, `T-329`, `T-330`, `T-331`, `T-332`, `T-334`, `T-335`, `T-336`, `T-337`, `T-339`, `T-340`, `T-342`, `T-343`, `T-344`, `T-345` |
| `docs/HOST-ANCHOR-R1.md` | time_transparency_identity | 7 | 3 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-309`, `T-314`, `T-402` |
| `docs/IMPLEMENTATION-STATUS.md` | coding_workbench | 2 | 2 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/INBOX-R1.md` | memory_knowledge_context | 2 | 6 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-340`, `T-356`, `T-357` |
| `docs/INDEPENDENT-ACCEPTANCE-R1.md` | truth_evidence | 6 | 4 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-346`, `T-347`, `T-348` |
| `docs/INTERACTIVE-SCHEDULER-R0.md` | coordination_organization | 1 | 4 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-365` |
| `docs/KERNEL-CANDIDATES-R2.md` | formal_verification_policy | 10 | 3 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/KERNEL-FIRST-PRINCIPLES.md` | formal_verification_policy | 0 | 1 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/KERNEL-SWAP.md` | formal_verification_policy | 2 | 1 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/KNOWLEDGE-HISTORY-R0.md` | memory_knowledge_context | 6 | 12 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-350`, `T-354`, `T-355`, `T-356`, `T-357`, `T-359`, `T-360` |
| `docs/KNOWLEDGE-REFS-R1.md` | memory_knowledge_context | 1 | 5 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-350`, `T-355`, `T-356`, `T-360` |
| `docs/LANDSCAPE.md` | truth_evidence | 2 | 1 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/LAW-AND-CELLS.md` | formal_verification_policy | 11 | 13 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-137`, `T-138`, `T-139`, `T-140`, `T-141`, `T-142`, `T-143`, `T-144`, `T-146`, `T-235`, `T-240` |
| `docs/M1-LATENCY-T175.md` | inference_performance_small_models | 3 | 7 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-175` |
| `docs/MIGRATION-PLAN.md` | formal_verification_policy | 2 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/MODE-SPEC.md` | governance_planning | 13 | 2 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/MODELS.md` | governance_planning | 0 | 7 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/MONOREPO-UI.md` | ui_hci_accessibility | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/NET-PREACTIVATION-T395.md` | web_browser_network | 1 | 3 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-395` |
| `docs/NEXT-AGENT-HANDOFF-2026-11-26.md` | coding_workbench | 18 | 4 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/NEXT-AGENT-HANDOFF-2026-12-05.md` | governance_planning | 6 | 10 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/NEXT-PLAN.md` | coding_workbench | 3 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/NORMS-PIPELINE.md` | formal_verification_policy | 3 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/NORMS.md` | formal_verification_policy | 3 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/OPT-021-ARCH-DECISION.md` | coding_workbench | 11 | 7 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-157`, `T-162`, `T-164`, `T-167`, `T-171` |
| `docs/OPT-021-DECOMPOSITION-PHASE0.md` | formal_verification_policy | 3 | 5 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-162`, `T-164`, `T-167`, `T-172` |
| `docs/ORACLE-RESULT.md` | truth_evidence | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ORG-KERNEL-R0-CONTRACT.md` | formal_verification_policy | 61 | 22 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-286`, `T-302`, `T-305`, `T-306`, `T-307`, `T-308`, `T-309`, `T-310` |
| `docs/ORG-KERNEL-R0-SCHEMAS.json` | formal_verification_policy | 1 | 2 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-302`, `T-310` |
| `docs/OS-CORE-DECISION.md` | sandbox_security_identity | 3 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/OWNER-QUESTIONS-2026-11-16.md` | formal_verification_policy | 3 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/OWNER-RUNBOOK-2026-11-17.md` | time_transparency_identity | 2 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/P2P-SEARCH-MODULE.md` | p2p_interoperability | 2 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/PARTS-VECDHT-R3-R4.md` | p2p_interoperability | 10 | 16 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-138`, `T-140`, `T-141`, `T-142`, `T-143`, `T-144` |
| `docs/PILOT-SCORECARD-2026-11-16.md` | sandbox_security_identity | 2 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/PLAN-ADEQUACY-REFINEMENT-LOWMEM-2026-12-08.md` | formal_verification_policy | 6 | 1 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/PLAN-AND-PREREGS-2026-11-11.md` | research_evaluation | 31 | 9 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/PLAN-AND-PREREGS-2026-12-04.md` | research_evaluation | 16 | 9 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/PLAN-AUTONOMY.md` | governance_planning | 12 | 13 | ARCHIVED_PLAN_DO_NOT_REVIVE | 1 | True | `T-305` |
| `docs/PLAN-COMPOSITION-LOWMEM-2026-12-08.md` | formal_verification_policy | 23 | 4 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/PLAN-KERNEL-PROFILE-2026-12-08.md` | formal_verification_policy | 6 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/PLAN-TODO-UX-IMPL.md` | truth_evidence | 54 | 4 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-152`, `T-157` |
| `docs/PRINCIPLES.md` | formal_verification_policy | 2 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/PRIORITY-long-horizon.md` | truth_evidence | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/PROBLEMS.md` | sandbox_security_identity | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/PRODUCT.md` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/PROFILES.md` | coding_workbench | 1 | 8 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/PROPOSAL-0001-task-written-bridges.md` | formal_verification_policy | 3 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/PROPOSAL-0002-net-pid-namespace.md` | sandbox_security_identity | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/PROVISIONAL.md` | formal_verification_policy | 3 | 4 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/PUBLICATION-POLICY.md` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/PYTHON-TOOL-TRUST-R1.md` | coding_workbench | 1 | 3 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-413` |
| `docs/QUESTIONS.md` | coding_workbench | 8 | 1 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/R5-SYNTHESIS.md` | formal_verification_policy | 7 | 1 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/R6-SYNTHESIS.md` | coding_workbench | 9 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/R7-SYNTHESIS.md` | sandbox_security_identity | 9 | 4 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/R8-SYNTHESIS.md` | coding_workbench | 8 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/R9-SYNTHESIS.md` | coding_workbench | 4 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/README-FORMAT.md` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/README-POLICY.md` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/README-ROLLOUT.md` | release_supply_chain_provenance | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/RECOVERY.md` | durable_state_recovery | 13 | 10 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-117`, `T-235`, `T-240`, `T-241`, `T-242`, `T-286` |
| `docs/REFINEMENT.md` | formal_verification_policy | 8 | 3 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/RELEASE-FORMAT.md` | release_supply_chain_provenance | 2 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/REPO-ANALYSIS-2026-11-09.md` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/REPO-REVIEW-2026-11-11.md` | coding_workbench | 17 | 7 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/REQUEST-PROTOCOL.md` | research_evaluation | 2 | 2 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/RESCUE.md` | durable_state_recovery | 4 | 3 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-235`, `T-240` |
| `docs/RESEARCH-PLAN-NEXT.md` | research_evaluation | 9 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/RESEARCH-UNIVERSAL-ORGANIZATION.md` | research_evaluation | 10 | 6 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/ROADMAP.md` | governance_planning | 2 | 17 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-252`, `T-427`, `T-428`, `T-429` |
| `docs/RUST-VERIFICATION-RESULT.md` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/SELF-2026-10-29.md` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/SELF-EXTENSION-MVP.md` | sandbox_security_identity | 42 | 26 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-105`, `T-109`, `T-110`, `T-111`, `T-115`, `T-116`, `T-124`, `T-126`, `T-128`, `T-130`, `T-133`, `T-134`, `T-135`, `T-137`, `T-138`, `T-139`, `T-140`, `T-226`, `T-227`, `T-235`, `T-240`, `T-241`, `T-242` |
| `docs/SELF-SPAWN.md` | ui_hci_accessibility | 2 | 4 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-130`, `T-133` |
| `docs/SELF-TOOLING-2026-11-16.md` | sandbox_security_identity | 24 | 5 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/STATUS.md` | governance_planning | 3 | 5 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-305` |
| `docs/SUBAGENT-EXECUTORS.md` | coordination_organization | 13 | 3 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-361`, `T-424`, `T-431` |
| `docs/SUBTREE-ASSIGNMENT-R0.md` | coordination_organization | 3 | 13 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-317`, `T-318`, `T-347`, `T-351`, `T-352`, `T-353`, `T-361` |
| `docs/SUBTREE-ASSIGNMENT-S1.md` | coordination_organization | 4 | 12 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-317`, `T-318`, `T-347`, `T-351`, `T-352`, `T-353`, `T-361` |
| `docs/TASK-COMMENTS-AUTOPOOL-R0.md` | ui_hci_accessibility | 0 | 8 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | `T-317`, `T-318`, `T-350`, `T-351` |
| `docs/TASK-COMMENTS-R1.md` | truth_evidence | 1 | 7 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-263`, `T-317`, `T-318`, `T-345`, `T-350`, `T-354` |
| `docs/TASK-HISTORY-R1.md` | memory_knowledge_context | 1 | 11 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-346`, `T-347`, `T-350`, `T-352`, `T-353`, `T-354`, `T-355`, `T-360`, `T-371` |
| `docs/TASK-LIFECYCLE-RELIABILITY.md` | durable_state_recovery | 2 | 8 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-125`, `T-263`, `T-346`, `T-347`, `T-350`, `T-352`, `T-353` |
| `docs/TASK-PLAN-R2-20261219.md` | ui_hci_accessibility | 14 | 61 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-201`, `T-309`, `T-311`, `T-344`, `T-346`, `T-356`, `T-359`, `T-361`, `T-362`, `T-363`, `T-364`, `T-365`, `T-366`, `T-367`, `T-368`, `T-370`, `T-371`, `T-372`, `T-374`, `T-376`, `T-377`, `T-378`, `T-379`, `T-380`, `T-381`, `T-382`, `T-383`, `T-384`, `T-385`, `T-386`, `T-387`, `T-390`, `T-391`, `T-392`, `T-393`, `T-394`, `T-395`, `T-396`, `T-397`, `T-398`, `T-399`, `T-400`, `T-401`, `T-402`, `T-403`, `T-405`, `T-406`, `T-407`, `T-408`, `T-409`, `T-410` |
| `docs/TASK-PROTOCOL-INTEGRITY-R1.md` | truth_evidence | 5 | 16 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-125`, `T-157`, `T-290`, `T-347`, `T-417`, `T-421`, `T-424` |
| `docs/TASK-PROTOCOL.md` | truth_evidence | 24 | 7 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-103`, `T-104`, `T-201` |
| `docs/TASK-QUEUE-R0.md` | governance_planning | 9 | 11 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-317`, `T-318`, `T-337`, `T-339`, `T-340`, `T-342`, `T-344`, `T-345` |
| `docs/TECH-SELECTION.md` | coding_workbench | 12 | 2 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-137` |
| `docs/TOOL-CARD-FIT-2026-11-16.md` | formal_verification_policy | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/TOOL-QUESTIONS.md` | web_browser_network | 2 | 1 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/TOP-REVIEW.md` | governance_planning | 8 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/TRANSFER-FROM-CICADA.md` | governance_planning | 9 | 5 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-302`, `T-314`, `T-317`, `T-318` |
| `docs/TRANSITION-0001-policy-mediator-closure.md` | formal_verification_policy | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/TRIPLE-CONTOUR.md` | research_evaluation | 10 | 3 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-428`, `T-429`, `T-430` |
| `docs/UI-IMPACT-POLICY.md` | ui_hci_accessibility | 5 | 4 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-340` |
| `docs/UI-LAYOUT-GUARD-R1.md` | ui_hci_accessibility | 1 | 4 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-363`, `T-381` |
| `docs/UI-T168-A11Y.md` | ui_hci_accessibility | 0 | 6 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | `T-152`, `T-168` |
| `docs/UI-T170-A11Y-AUDIT.md` | ui_hci_accessibility | 2 | 4 | HISTORICAL_AUDIT_INPUT | 1 | True | `T-168`, `T-170` |
| `docs/UI-T176-MODAL-FOCUS.md` | ui_hci_accessibility | 0 | 6 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | `T-152`, `T-168`, `T-170`, `T-176` |
| `docs/UI-T179-POST-DEPLOY-SMOKE.md` | ui_hci_accessibility | 1 | 5 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-170`, `T-176` |
| `docs/UI-T181-VISUAL-SMOKE.md` | ui_hci_accessibility | 5 | 5 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-170`, `T-176`, `T-181` |
| `docs/UI-T184-ACTIVE-VISUAL.md` | ui_hci_accessibility | 3 | 5 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-170`, `T-176`, `T-183` |
| `docs/UNION-LAYER.md` | coordination_organization | 5 | 6 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-141`, `T-142`, `T-146`, `T-235` |
| `docs/USAGE.md` | truth_evidence | 1 | 1 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/VERIFIABILITY.md` | truth_evidence | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/VERIFICATION-METHODS.md` | formal_verification_policy | 3 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/VERIFICATION-SPEC.md` | formal_verification_policy | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/VISION-0001-harness-as-cell.md` | coordination_organization | 10 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/VISION.md` | governance_planning | 3 | 4 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/WHERE-I-STOPPED.md` | sandbox_security_identity | 118 | 97 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-305` |
| `docs/WHERE-WE-ARE.md` | sandbox_security_identity | 4 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/WORKFLOW.md` | truth_evidence | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/WORKLOAD.md` | coding_workbench | 1 | 7 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/WSL-SIM-2026-11-16.md` | sandbox_security_identity | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/answer-sheet.html` | ui_hci_accessibility | 0 | 1 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `docs/decision-log.md` | storage_logging_observability | 13 | 1 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `docs/eliminations.md` | formal_verification_policy | 7 | 6 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `intake/history.jsonl` | storage_logging_observability | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `lab/README.md` | research_evaluation | 4 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `lab/assumptions.jsonl` | storage_logging_observability | 5 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `lab/observations-local.md` | coding_workbench | 0 | 7 | REFERENCE_ONLY_NO_DISPATCH | 2 | True | нет |
| `lab/prereg-coverage.json` | research_evaluation | 13 | 13 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `lab/queue.json` | governance_planning | 3 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `lab/registry.json` | truth_evidence | 369 | 265 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | `T-157`, `T-171`, `T-172`, `T-175`, `T-195`, `T-256`, `T-257`, `T-261`, `T-262`, `T-264`, `T-265`, `T-266`, `T-267`, `T-268`, `T-269`, `T-271`, `T-275`, `T-278`, `T-279`, `T-285` |
| `lab/room.json` | release_supply_chain_provenance | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `lab/rule-genesis.jsonl` | storage_logging_observability | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 2 | True | нет |
| `lab/write-closure.jsonl` | storage_logging_observability | 0 | 1 | REFERENCE_ONLY_NO_DISPATCH | 2 | True | нет |
| `research/ADOPTION-agent-compose.md` | research_evaluation | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/ADOPTION-dsh-superagent.md` | research_evaluation | 2 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/ADOPTION-monkeycode.md` | research_evaluation | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 2 | True | нет |
| `research/ADOPTION-unharnessed.md` | research_evaluation | 2 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/ARCHITECTURE-BRIEF-v0.4.md` | research_evaluation | 104 | 22 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/DATA-LINKS.md` | research_evaluation | 2 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/DATASETS.md` | research_evaluation | 3 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/DIGEST-B19-2026-12-08.md` | research_evaluation | 2 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/DIGEST-control-slice.md` | research_evaluation | 0 | 1 | REFERENCE_ONLY_NO_DISPATCH | 2 | True | нет |
| `research/DIGEST-production.md` | research_evaluation | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 2 | True | нет |
| `research/DIGEST-routing.md` | research_evaluation | 1 | 1 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/EXTERNAL-AUDIT-NOTES.md` | research_evaluation | 167 | 26 | HISTORICAL_AUDIT_INPUT | 2 | True | нет |
| `research/HARNESS-CENSUS-2026-10-29.md` | research_evaluation | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/HARNESSES-INDEX.md` | research_evaluation | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/INSIGHTS.md` | research_evaluation | 4 | 15 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/LONGTAILS-2026-10-30.md` | research_evaluation | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 2 | True | нет |
| `research/NEXT-STEP-2026-10-31.md` | research_evaluation | 3 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/P33-PLAN.md` | research_evaluation | 4 | 2 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/PORTFOLIO-marfagenez.md` | research_evaluation | 2 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/PORTFOLIO.md` | research_evaluation | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 2 | True | нет |
| `research/PRIOR-ART-PRODUCTION.md` | research_evaluation | 0 | 2 | REFERENCE_ONLY_NO_DISPATCH | 2 | True | нет |
| `research/PRIOR-ART-ROUTING.md` | research_evaluation | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 2 | True | нет |
| `research/READING-DIAGNOSIS.md` | research_evaluation | 6 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/REFS-INDEX.md` | research_evaluation | 8 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/REFS-WATCH-2026-10-30.md` | research_evaluation | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 2 | True | нет |
| `research/REPORT.md` | research_evaluation | 0 | 7 | REFERENCE_ONLY_NO_DISPATCH | 2 | True | нет |
| `research/RESEARCH-BRIEF-2026-11-11.md` | research_evaluation | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/RESEARCH-NOTE.md` | research_evaluation | 4 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/WATCH-AND-DECOMPOSE-2026-10-30.md` | research_evaluation | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/review-debt.json` | research_evaluation | 0 | 1 | REFERENCE_ONLY_NO_DISPATCH | 2 | True | нет |
| `work/_n10_head.json` | governance_planning | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/accepted.txt` | sandbox_security_identity | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/apt-install.txt` | governance_planning | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/apt-update.txt` | durable_state_recovery | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/apt2.txt` | sandbox_security_identity | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/apt3.txt` | governance_planning | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/build.txt` | release_supply_chain_provenance | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/build2.txt` | governance_planning | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/build_new_tasks.py` | release_supply_chain_provenance | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `work/check2.txt` | sandbox_security_identity | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/check4.txt` | sandbox_security_identity | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/check_opts.sh` | sandbox_security_identity | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/claims-check.txt` | governance_planning | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/close_walls.sh` | sandbox_security_identity | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/copy.txt` | governance_planning | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/cpu-flags.txt` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/cpu_flags.sh` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/dl.txt` | governance_planning | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/dl2.txt` | governance_planning | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/kani-install.txt` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/kani-one.txt` | formal_verification_policy | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `work/kani-run.txt` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/kani-run2.txt` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/kani-tree.txt` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/kani2.sh` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/kani2.txt` | web_browser_network | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/kani3.sh` | sandbox_security_identity | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/kani3.txt` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/kani4.sh` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/kani4.txt` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/kani_final.sh` | formal_verification_policy | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `work/kani_install.sh` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/kani_one.sh` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/kani_run.sh` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/kani_run2.sh` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/kani_unwind.sh` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/kconfig.txt` | governance_planning | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/kconfig2.txt` | sandbox_security_identity | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/kconfig_probe.sh` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/lean.txt` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/lockdown.sh` | sandbox_security_identity | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/lockdown.txt` | sandbox_security_identity | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/nightly.sh` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/nightly.txt` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/olddef.txt` | governance_planning | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/probe_alternatives.py` | coding_workbench | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `work/probe_ddg_rate.py` | web_browser_network | 6 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `work/probe_ddg_retry.py` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/probe_search_tool.py` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/room-list.txt` | governance_planning | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/search_full_output.py` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/smep.txt` | governance_planning | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/smep2.txt` | governance_planning | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/src.txt` | governance_planning | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/stress_bridge.py` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/tc.txt` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/test_search_direct.py` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/tools.txt` | governance_planning | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/tools2.txt` | governance_planning | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/untar.txt` | governance_planning | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/verus-calls.txt` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/verus-file.txt` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/verus-nw.txt` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/verus-nw2.txt` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/verus-rm.txt` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/verus-rm2.txt` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/verus-run.txt` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/verus-strings.txt` | formal_verification_policy | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `work/verus.txt` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/verus10.sh` | sandbox_security_identity | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/verus10.txt` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/verus2.sh` | sandbox_security_identity | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/verus2.txt` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/verus3.sh` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/verus3.txt` | formal_verification_policy | 0 | 1 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/verus4.sh` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/verus4.txt` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/verus5.sh` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/verus5.txt` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/verus6.sh` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/verus6.txt` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/verus7.sh` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/verus7.txt` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/verus8.sh` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/verus8.txt` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/verus9.sh` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/verus9.txt` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/verus_install.sh` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/verus_nw.sh` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/verus_nw2.sh` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/verus_rm.sh` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/verus_rm2.sh` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/verus_run.sh` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/walls-close.txt` | sandbox_security_identity | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/walls-final.txt` | governance_planning | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/walls.sh` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/walls5.sh` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/walls5.txt` | sandbox_security_identity | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/why.sh` | governance_planning | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/why.txt` | release_supply_chain_provenance | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/why2.sh` | governance_planning | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/why2.txt` | sandbox_security_identity | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/why3.sh` | governance_planning | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/why3.txt` | memory_knowledge_context | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/why_search_misses.py` | coding_workbench | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 1 | True | нет |
| `work/wsl-check.txt` | governance_planning | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/wsl-find.txt` | governance_planning | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/wsl-kernel.txt` | formal_verification_policy | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/wsl-root.txt` | governance_planning | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/wsl-root2.txt` | inference_performance_small_models | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/wsl-rust.txt` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/wsl-rust2.txt` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/wsl-rust3.txt` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/wsl-rust4.txt` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/wsl-rust5.txt` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/wsl_rust.sh` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/wsl_rust3.sh` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/wsl_rust4.sh` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `work/wsl_rust5.sh` | coding_workbench | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 1 | True | нет |
| `research/products/STATUS.md` | research_evaluation | 0 | 1 | REFERENCE_ONLY_NO_DISPATCH | 2 | True | нет |
| `docs/AGENT-ENV-FULL-AUDIT-TRIAGE-20261219.md` | formal_verification_policy | 12 | 56 | HISTORICAL_AUDIT_INPUT | 2 | True | `T-306`, `T-309`, `T-311`, `T-314`, `T-317`, `T-318`, `T-359`, `T-360`, `T-361`, `T-362`, `T-366`, `T-374`, `T-376`, `T-379`, `T-384`, `T-385`, `T-390`, `T-395`, `T-396`, `T-397`, `T-398`, `T-400`, `T-401`, `T-402`, `T-403`, `T-405`, `T-406`, `T-407`, `T-408`, `T-409`, `T-410` |
| `docs/AGENT-ENV-INBOX-AUDIT-TRIAGE-20261219.md` | memory_knowledge_context | 5 | 17 | HISTORICAL_AUDIT_INPUT | 2 | True | `T-352`, `T-353`, `T-356`, `T-357`, `T-359`, `T-360`, `T-361`, `T-362`, `T-363`, `T-364`, `T-365`, `T-366`, `T-368` |
| `docs/AGENT-ENV-INBOX-R2-AUDIT-TRIAGE-20261219.md` | memory_knowledge_context | 8 | 23 | HISTORICAL_AUDIT_INPUT | 2 | True | `T-353`, `T-355`, `T-356`, `T-357`, `T-359`, `T-360`, `T-361`, `T-362`, `T-363`, `T-365`, `T-366`, `T-368`, `T-370`, `T-371`, `T-372` |
| `docs/AGENT-ENV-SYSTEM-AUDIT-TRIAGE-20261219.md` | research_evaluation | 10 | 39 | HISTORICAL_AUDIT_INPUT | 2 | True | `T-121`, `T-309`, `T-317`, `T-318`, `T-345`, `T-347`, `T-355`, `T-359`, `T-361`, `T-362`, `T-363`, `T-364`, `T-365`, `T-366`, `T-370`, `T-371`, `T-374`, `T-376`, `T-379`, `T-385`, `T-387`, `T-390`, `T-391`, `T-392`, `T-393`, `T-394`, `T-395`, `T-396`, `T-397`, `T-398`, `T-399`, `T-400` |
| `docs/AGENT-ENV-UI-CODE-AUDIT-TRIAGE-20261219.md` | ui_hci_accessibility | 5 | 16 | HISTORICAL_AUDIT_INPUT | 2 | True | `T-360`, `T-361`, `T-362`, `T-374`, `T-378`, `T-379`, `T-380`, `T-381`, `T-382`, `T-383`, `T-384` |
| `docs/AGENT-ENV-UI-REVIEW-ARTIFACT-TRIAGE-20261219.md` | ui_hci_accessibility | 2 | 14 | HISTORICAL_AUDIT_INPUT | 2 | True | `T-360`, `T-361`, `T-362`, `T-374`, `T-378`, `T-379`, `T-380`, `T-381`, `T-382`, `T-383`, `T-384`, `T-385` |
| `docs/AGENT-ENV-UI-STATIC-AUDIT-TRIAGE-20261219.md` | ui_hci_accessibility | 9 | 14 | HISTORICAL_AUDIT_INPUT | 2 | True | `T-347`, `T-362`, `T-374`, `T-378`, `T-379`, `T-381`, `T-382`, `T-383`, `T-384`, `T-385`, `T-386`, `T-387` |
| `docs/AGENT-ENV-WIDE-AUDIT-TRIAGE-20261219.md` | durable_state_recovery | 9 | 125 | HISTORICAL_AUDIT_INPUT | 2 | True | `T-195`, `T-196`, `T-338`, `T-347`, `T-356`, `T-360`, `T-361`, `T-364`, `T-365`, `T-366`, `T-368`, `T-371`, `T-376`, `T-379`, `T-380`, `T-385`, `T-386`, `T-390`, `T-391`, `T-392`, `T-393`, `T-394`, `T-395`, `T-397`, `T-398`, `T-399`, `T-400`, `T-401`, `T-402`, `T-403`, `T-407`, `T-408`, `T-411`, `T-412`, `T-413`, `T-414`, `T-415`, `T-416`, `T-417`, `T-418`, `T-419`, `T-420`, `T-421`, `T-422`, `T-423`, `T-424`, `T-425`, `T-426` |
| `docs/ARCHITECTURE.md` | time_transparency_identity | 4 | 8 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-302`, `T-312`, `T-317`, `T-318`, `T-402`, `T-403` |
| `docs/CHAT-INGRESS-R1.md` | storage_logging_observability | 2 | 5 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-340`, `T-357`, `T-363`, `T-364` |
| `docs/CODE-WORKBENCH-R0.md` | coding_workbench | 1 | 2 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-427`, `T-429` |
| `docs/CONTEXT-API-R0.md` | memory_knowledge_context | 1 | 7 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-350`, `T-355`, `T-360`, `T-366`, `T-371` |
| `docs/COORDINATION-FAILCLOSED-R1.md` | durable_state_recovery | 2 | 4 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-415` |
| `docs/DEV-MODE-R0.md` | sandbox_security_identity | 1 | 4 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-252`, `T-427`, `T-428`, `T-429` |
| `docs/DEVELOPMENT.md` | coding_workbench | 1 | 1 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `docs/DYNAMIC-RECOVERY-R0.md` | durable_state_recovery | 4 | 2 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-407` |
| `docs/EGRESS-ENFORCEMENT-R1.md` | web_browser_network | 5 | 3 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-312`, `T-403` |
| `docs/HOST-ANCHOR-R1.md` | time_transparency_identity | 7 | 3 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-309`, `T-314`, `T-402` |
| `docs/INTERACTIVE-SCHEDULER-R0.md` | coordination_organization | 1 | 4 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-365` |
| `docs/KNOWLEDGE-HISTORY-R0.md` | memory_knowledge_context | 6 | 12 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-350`, `T-354`, `T-355`, `T-356`, `T-357`, `T-359`, `T-360` |
| `docs/KNOWLEDGE-REFS-R1.md` | memory_knowledge_context | 1 | 5 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-350`, `T-355`, `T-356`, `T-360` |
| `docs/NET-PREACTIVATION-T395.md` | web_browser_network | 1 | 3 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-395` |
| `docs/PYTHON-TOOL-TRUST-R1.md` | coding_workbench | 1 | 3 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-413` |
| `docs/ROADMAP.md` | governance_planning | 2 | 17 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-252`, `T-427`, `T-428`, `T-429` |
| `docs/SUBAGENT-EXECUTORS.md` | coordination_organization | 13 | 3 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-361`, `T-424`, `T-431` |
| `docs/TRIPLE-CONTOUR.md` | research_evaluation | 10 | 3 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-428`, `T-429`, `T-430` |
| `docs/UI-LAYOUT-GUARD-R1.md` | ui_hci_accessibility | 1 | 4 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | `T-363`, `T-381` |
| `lab/README.md` | research_evaluation | 4 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `lab/assumptions.jsonl` | storage_logging_observability | 5 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `lab/observations-local.md` | coding_workbench | 0 | 7 | REFERENCE_ONLY_NO_DISPATCH | 2 | True | нет |
| `lab/prereg-coverage.json` | research_evaluation | 13 | 13 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `lab/rule-genesis.jsonl` | storage_logging_observability | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 2 | True | нет |
| `lab/write-closure.jsonl` | storage_logging_observability | 0 | 1 | REFERENCE_ONLY_NO_DISPATCH | 2 | True | нет |
| `research/ADOPTION-agent-compose.md` | research_evaluation | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/ADOPTION-dsh-superagent.md` | research_evaluation | 2 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/ADOPTION-monkeycode.md` | research_evaluation | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 2 | True | нет |
| `research/ADOPTION-unharnessed.md` | research_evaluation | 2 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/ARCHITECTURE-BRIEF-v0.4.md` | research_evaluation | 104 | 22 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/DATA-LINKS.md` | research_evaluation | 2 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/DATASETS.md` | research_evaluation | 3 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/DIGEST-B19-2026-12-08.md` | research_evaluation | 2 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/DIGEST-control-slice.md` | research_evaluation | 0 | 1 | REFERENCE_ONLY_NO_DISPATCH | 2 | True | нет |
| `research/DIGEST-production.md` | research_evaluation | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 2 | True | нет |
| `research/DIGEST-routing.md` | research_evaluation | 1 | 1 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/EXTERNAL-AUDIT-NOTES.md` | research_evaluation | 167 | 26 | HISTORICAL_AUDIT_INPUT | 2 | True | нет |
| `research/HARNESS-CENSUS-2026-10-29.md` | research_evaluation | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/HARNESSES-INDEX.md` | research_evaluation | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/INSIGHTS.md` | research_evaluation | 4 | 15 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/LONGTAILS-2026-10-30.md` | research_evaluation | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 2 | True | нет |
| `research/NEXT-STEP-2026-10-31.md` | research_evaluation | 3 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/P33-PLAN.md` | research_evaluation | 4 | 2 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/PORTFOLIO-marfagenez.md` | research_evaluation | 2 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/PORTFOLIO.md` | research_evaluation | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 2 | True | нет |
| `research/PRIOR-ART-PRODUCTION.md` | research_evaluation | 0 | 2 | REFERENCE_ONLY_NO_DISPATCH | 2 | True | нет |
| `research/PRIOR-ART-ROUTING.md` | research_evaluation | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 2 | True | нет |
| `research/READING-DIAGNOSIS.md` | research_evaluation | 6 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/REFS-INDEX.md` | research_evaluation | 8 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/REFS-WATCH-2026-10-30.md` | research_evaluation | 0 | 0 | REFERENCE_ONLY_NO_DISPATCH | 2 | True | нет |
| `research/REPORT.md` | research_evaluation | 0 | 7 | REFERENCE_ONLY_NO_DISPATCH | 2 | True | нет |
| `research/RESEARCH-BRIEF-2026-11-11.md` | research_evaluation | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/RESEARCH-NOTE.md` | research_evaluation | 4 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/WATCH-AND-DECOMPOSE-2026-10-30.md` | research_evaluation | 1 | 0 | DOCUMENT_MARKERS_DEDUP_REQUIRED | 2 | True | нет |
| `research/review-debt.json` | research_evaluation | 0 | 1 | REFERENCE_ONLY_NO_DISPATCH | 2 | True | нет |
| `coordination/external/README.md` | research_evaluation | 24 | 13 | EXTERNAL_PLAN_CROSSWALK | 1 | True | `T-139`, `T-140`, `T-146`, `T-149`, `T-152`, `T-157` |
| `coordination/external/TASKS-FUTURE.md` | sandbox_security_identity | 6 | 2 | EXTERNAL_PLAN_CROSSWALK | 1 | True | нет |
| `coordination/external/TASKS-WAVE-2.md` | coordination_organization | 19 | 16 | EXTERNAL_PLAN_CROSSWALK | 1 | True | `T-162`, `T-241` |
| `coordination/external/TASKS.md` | inference_performance_small_models | 19 | 28 | EXTERNAL_PLAN_CROSSWALK | 1 | True | `T-140`, `T-152`, `T-237`, `T-241`, `T-242`, `T-243`, `T-244`, `T-245`, `T-246`, `T-249`, `T-250` |
| `docs/audits/HERNESS-AGENT-CONTOUR-INBOX-R1-20261219.md` | memory_knowledge_context | 11 | 9 | HISTORICAL_AUDIT_INPUT | 1 | True | `T-352`, `T-353`, `T-356`, `T-357`, `T-359`, `T-390` |
| `docs/audits/HERNESS-AGENT-ENVIRONMENT-R0-20261219.md` | memory_knowledge_context | 20 | 20 | HISTORICAL_AUDIT_INPUT | 1 | True | `T-123`, `T-340`, `T-346`, `T-347`, `T-351`, `T-352`, `T-353`, `T-355`, `T-356`, `T-357`, `T-359`, `T-360`, `T-361` |
| `docs/audits/HERNESS-FULL-AUDIT-20261219.md` | storage_logging_observability | 24 | 41 | HISTORICAL_AUDIT_INPUT | 1 | True | `T-286`, `T-302`, `T-305`, `T-306`, `T-309`, `T-311`, `T-312`, `T-314`, `T-320`, `T-345`, `T-360` |
| `docs/audits/HERNESS-INBOX-R2-20261219.md` | memory_knowledge_context | 9 | 14 | HISTORICAL_AUDIT_INPUT | 1 | True | `T-353`, `T-355`, `T-356`, `T-357`, `T-359`, `T-360` |
| `docs/audits/HERNESS-SYSTEM-AUDIT-2026-12-19.md` | memory_knowledge_context | 43 | 35 | HISTORICAL_AUDIT_INPUT | 1 | True | `T-121`, `T-309`, `T-317`, `T-318`, `T-340`, `T-345`, `T-346`, `T-350`, `T-353`, `T-355`, `T-356`, `T-357`, `T-359`, `T-360`, `T-361`, `T-362`, `T-363`, `T-364`, `T-365`, `T-366`, `T-367`, `T-370`, `T-371`, `T-374`, `T-376`, `T-378`, `T-390` |
| `docs/audits/HERNESS-UI-CODE-REVIEW-20261219.md` | ui_hci_accessibility | 1 | 3 | HISTORICAL_AUDIT_INPUT | 1 | True | нет |
| `docs/audits/HERNESS-UI-STATIC-REVIEW-AND-TEST-PLAN-20261219.md` | ui_hci_accessibility | 11 | 2 | HISTORICAL_AUDIT_INPUT | 1 | True | нет |
| `docs/audits/HERNESS-WIDE-AUDIT-20261219-v2.md` | truth_evidence | 38 | 104 | HISTORICAL_AUDIT_INPUT | 1 | True | `T-195`, `T-196`, `T-235`, `T-240`, `T-317`, `T-338`, `T-339`, `T-340`, `T-347`, `T-354`, `T-356`, `T-360`, `T-361`, `T-362`, `T-365`, `T-368`, `T-378` |
| `docs/audits/HERNESS-WIDE-AUDIT-20261219.md` | truth_evidence | 29 | 104 | HISTORICAL_AUDIT_INPUT | 1 | True | `T-195`, `T-196`, `T-235`, `T-240`, `T-317`, `T-338`, `T-339`, `T-340`, `T-347`, `T-354`, `T-356`, `T-360`, `T-361`, `T-362`, `T-365`, `T-368`, `T-378` |
| `research/products/STATUS.md` | research_evaluation | 0 | 1 | REFERENCE_ONLY_NO_DISPATCH | 2 | True | нет |

## 11. Acceptance oracle, intake и result evidence на research pin

Acceptance fixture inventory содержит 138 записей: {'LISTED_NOT_FETCHED': 124, 'INSPECTED': 11, 'FETCH_ERROR': 3}. Только inspected fixture texts использованы для content observations; listed-not-fetched и fetch errors не закрываются молча.

| Fixture | Наблюдение | Disposition |
|---|---|---|
| `accept/new-tasks/M05-count-docs.json` | comment expectation=111; anchor count=110; content SHA-256=`16eb24b1120204f9494ffa84cc3069ff99696d660549540bc7df858de9c5c299` | N-013: независимо вычислить expectation, добавить trivial agents и versioned migration. |

Fetched intake/done records: 16; verdicts={'UNKNOWN': 6, 'PASS': 7, 'FAIL': 3}; empty-answer verdicts={'UNKNOWN': 2, 'PASS': 2}. History summary: {'rows': 13, 'verdict_counts': {'PASS': 6, 'FAIL': 3, 'UNKNOWN': 4}, 'empty_answer_counts': {'PASS': 1}, 'reported_mismatch_count': 0, 'raw_task_or_answer_reproduced': False}. Это historical records, не independent rerun и не основание молча менять verdicts.

### 11.1. Result batches

| Batch | Items | Successful fetches | Errors | Rate-limit | Other | Parsed records | Verdicts | Evidence use |
|---|---|---|---|---|---|---|---|---|
| results-batch-0-40 | 40 | 40 | 0 | 0 | 0 | 40 | {'PASS': 37, 'PARTIAL': 3} | Fetched records only, not an independent rerun |
| results-batch-120-160 | 40 | 0 | 40 | 40 | 0 | 0 | {} | NO EVIDENCE: fetch errors only |
| results-batch-160-200 | 40 | 0 | 40 | 40 | 0 | 0 | {} | NO EVIDENCE: fetch errors only |
| results-batch-200-220 | 20 | 0 | 20 | 20 | 0 | 0 | {} | NO EVIDENCE: fetch errors only |
| results-batch-40-80 | 40 | 0 | 40 | 39 | 1 | 0 | {} | NO EVIDENCE: fetch errors only |
| results-batch-80-120 | 40 | 0 | 40 | 40 | 0 | 0 | {} | NO EVIDENCE: fetch errors only |

Только batch 0-40 содержит fetched records: 40 records, 37 PASS и 3 PARTIAL. Он не является independent rerun. Batches 40-220 не содержат usable result evidence; rate-limit и другие fetch errors нельзя считать PASS, FAIL или репликацией.

## 12. Отстранённый review и publication gate

**Reviewer receipt:** `future-audit-two-pin-9279bfc59b8f`. **Draft SHA-256:** `9279bfc59b8fb7901083f1ef0e9627e91ed70b1265b4bc60d88e53d4265e48c5`. **Result:** `PASS`.

Отстранённый reviewer PASS: 181 проверок, 344 IDs, 295 action cards, 16 доменов и 87 источников. Два pin, post-pin delta и dependency graph проверены; Editorial readback проверен. Это script и редакторская проверка, не внешняя независимая экспертиза; NOT_RUN границы сохранены.

Перед publication необходимо заново проверить `main`, publication policies, branches, PRs и templates. При новом HEAD нельзя выдавать старый pin за актуальный: нужно обновить diff, evidence, report и triage. Публикация разрешена только через sanitized branch и draft PR, без direct push в `main` и без merge.

**Merge gate:** do not merge until full gates and required CI are green on clean repository. Локальный selective snapshot, docs-only commit или отсутствие полученного CI result не являются success.

## 13. Source notes

Оценка достоверности означает первичность и прямость источника для данного аудита, а не гарантию истинности всей публикации. Дата взята из receipt и может описывать страницу или fetch metadata. Если receipt дату не содержит, оставлено `-`. Короткие ссылки [S01]..[S87] разрешаются в reference definitions в конце файла.

| Источник | Достоверность | Последнее обновление (из receipt) | Инспекция | Домены |
|---|---|---|---|---|
| [S01] Overview - A2A Protocol | 3/5 | 2026-12-15T13:28:43 | raw extract; truncated | `coordination_organization`, `p2p_interoperability` |
| [S02] AI Agents That Matter | 4/5 | 2024-07-02T02:00:50 | raw extract; not marked truncated | `research_evaluation`, `truth_evidence` |
| [S03] Toolformer: Language Models Can Teach Themselves to Use Tools \| Research - AI at Meta | 4/5 | - | raw extract; not marked truncated | `inference_performance_small_models` |
| [S04] GitHub - AlloyTools/org.alloytools.alloy: Alloy is a language for describing structures and a tool for exploring them. It has been used in a wide range of applications from finding holes in security mechanisms to designing telephone switching networks. This repository contains the code for the tool. | 4/5 | - | raw extract; not marked truncated | `formal_verification_policy` |
| [S05] What is Arize Phoenix? - Phoenix | 3/5 | 2026-12-19T03:08:59 | raw extract; not marked truncated | `storage_logging_observability`, `truth_evidence` |
| [S06] Establishing Best Practices for Building Rigorous Agentic Benchmarks | 5/5 | - | curated receipt, raw text не retained; truncated | `research_evaluation`, `truth_evidence` |
| [S07] assume-guarantee-nasa | 5/5 | 2003-11-06T09:04:40-05:00 | raw extract; truncated | `durable_state_recovery`, `formal_verification_policy` |
| [S08] Content Credentials : C2PA Technical Specification :: C2PA Specifications | 4/5 | 2026-11-09T14:56:13 | raw extract; truncated | `release_supply_chain_provenance` |
| [S09] Catala - Law to Code | 3/5 | 2026-09-21T09:17:41 | raw extract; not marked truncated | `formal_verification_policy` |
| [S10] cedar-amazon-pdf | 4/5 | 2024-03-26T20:23:23Z | raw extract; truncated | `sandbox_security_identity` |
| [S11] What is Cedar? | 4/5 | 2026-12-17T18:27:51 | raw extract; not marked truncated | `formal_verification_policy` |
| [S12] Key Management - OWASP Cheat Sheet Series | 3/5 | 2026-12-19T07:25:43 | raw extract; not marked truncated | `sandbox_security_identity` |
| [S13] CompCert - Main page | 4/5 | 2026-08-30T08:57:34 | raw extract; not marked truncated | `formal_verification_policy` |
| [S14] Microsoft Word - Conant and Ashby _1970_.doc | 4/5 | 2004-12-12T23:54:47Z | raw extract; not marked truncated | `governance_planning` |
| [S15] The interdisciplinary study of coordination | 4/5 | 2002-01-07T14:09:21-05:00 | raw extract; truncated | `coordination_organization`, `governance_planning`, `p2p_interoperability` |
| [S16] SP 800-57 Part 1 Rev. 5, Recommendation for Key Management: Part 1 - General \| CSRC | 5/5 | - | raw extract; not marked truncated | `sandbox_security_identity` |
| [S17] CrewAI Documentation - CrewAI | 4/5 | 2026-12-19T01:15:42 | raw extract; not marked truncated | `coordination_organization` |
| [S18] Workflows \| DBOS Docs | 4/5 | 2026-12-18T23:00:21 | raw extract; not marked truncated | `durable_state_recovery`, `storage_logging_observability` |
| [S19] docs-langchain-com-oss-python-langgraph-durable-execution | 4/5 | - | raw extract; truncated | `durable_state_recovery` |
| [S20] Workflows - Restate | 4/5 | 2026-12-19T09:21:20 | raw extract; truncated | `durable_state_recovery` |
| [S21] Sigstore Bundle Format | 4/5 | - | raw extract; not marked truncated | `release_supply_chain_provenance`, `time_transparency_identity` |
| [S22] What is Durable Execution? \| Temporal Documentation | 4/5 | 2026-12-19T04:07:21 | raw extract; not marked truncated | `durable_state_recovery`, `governance_planning`, `storage_logging_observability` |
| [S23] Expected value of sample information calculations in medical decision modeling - PubMed | 5/5 | - | raw extract; not marked truncated | `governance_planning`, `research_evaluation`, `ui_hci_accessibility` |
| [S24] Top 10 For Agentic Applications 2026 | 4/5 | 2026-12-19T09:16:27 | raw extract; not marked truncated | `sandbox_security_identity`, `web_browser_network` |
| [S25] Security hardening your deployments - GitHub Docs | 4/5 | - | raw extract; not marked truncated | `release_supply_chain_provenance`, `sandbox_security_identity` |
| [S26] GitHub - AeneasVerif/aeneas: A verification toolchain for Rust programs | 4/5 | - | raw extract; not marked truncated | `formal_verification_policy` |
| [S27] GitHub - OpenHands/OpenHands: 🙌 OpenHands: AI-Driven Development | 4/5 | - | raw extract; not marked truncated | `coding_workbench`, `coordination_organization` |
| [S28] GitHub - SWE-agent/SWE-agent: SWE-agent takes a GitHub issue and tries to automatically fix it, using your LM of choice. It can also be employed for offensive cybersecurity or competitive coding challenges. [NeurIPS 2024] | 4/5 | - | raw extract; not marked truncated | `coding_workbench` |
| [S29] GitHub - ServiceNow/BrowserGym: BrowserGym, a Gym environment for web task automation | 4/5 | - | raw extract; not marked truncated | `research_evaluation`, `web_browser_network` |
| [S30] GitHub - artidoro/qlora: QLoRA: Efficient Finetuning of Quantized LLMs | 4/5 | - | raw extract; not marked truncated | `inference_performance_small_models` |
| [S31] GitHub - automerge/automerge: A JSON-like data structure (a CRDT) that can be modified concurrently by different users, and merged again automatically. | 4/5 | - | raw extract; not marked truncated | `memory_knowledge_context`, `p2p_interoperability` |
| [S32] GitHub - ethz-spylab/agentdojo: A Dynamic Environment to Evaluate Attacks and Defenses for LLM Agents. | 4/5 | - | raw extract; not marked truncated | `sandbox_security_identity`, `web_browser_network` |
| [S33] GitHub - firecracker-microvm/firecracker: Secure and fast microVMs for serverless computing. | 4/5 | - | raw extract; not marked truncated | `coding_workbench`, `durable_state_recovery`, `sandbox_security_identity` |
| [S34] GitHub - huggingface/peft: 🤗 PEFT: State-of-the-art Parameter-Efficient Fine-Tuning. | 4/5 | - | raw extract; not marked truncated | `inference_performance_small_models` |
| [S35] GitHub - joonspk-research/generative_agents: Generative Agents: Interactive Simulacra of Human Behavior | 4/5 | - | raw extract; not marked truncated | `memory_knowledge_context` |
| [S36] specs/kad-dht/README.md at master · libp2p/specs | 4/5 | - | raw extract; not marked truncated | `p2p_interoperability` |
| [S37] GitHub - model-checking/kani: A model checker for Rust programs. | 4/5 | - | raw extract; not marked truncated | `coding_workbench` |
| [S38] GitHub - sierra-research/tau-bench: Code and Data for Tau-Bench | 4/5 | - | raw extract; not marked truncated | `research_evaluation`, `truth_evidence` |
| [S39] GitHub - tlaplus/tlaplus: TLC is a model checker for specifications written in TLA+. The TLA+Toolbox is an IDE for TLA+. | 4/5 | - | raw extract; not marked truncated | `formal_verification_policy` |
| [S40] GitHub - xingyaoww/code-act: Official Repo for ICML 2024 paper "Executable Code Actions Elicit Better LLM Agents" by Xingyao Wang, Yangyi Chen, Lifan Yuan, Yizhe Zhang, Yunzhu Li, Hao Peng, Heng Ji. | 4/5 | - | raw extract; not marked truncated | `coding_workbench` |
| [S41] GitHub - xlang-ai/OSWorld: [NeurIPS 2024] OSWorld: Benchmarking Multimodal Agents for Open-Ended Tasks in Real Computer Environments | 4/5 | - | raw extract; not marked truncated | `research_evaluation`, `web_browser_network` |
| [S42] GitHub - yjs/yjs: Shared data types for building collaborative software | 4/5 | - | raw extract; truncated | `ui_hci_accessibility` |
| [S43] What is gVisor? - gVisor | 3/5 | 2026-12-19T03:10:53 | raw extract; not marked truncated | `coding_workbench`, `sandbox_security_identity` |
| [S44] attestation/spec/v1/statement.md at main · in-toto/attestation | 4/5 | - | raw extract; not marked truncated | `release_supply_chain_provenance`, `storage_logging_observability`, `time_transparency_identity`, `truth_evidence` |
| [S45] OpenTelemetry (OTEL) for LLM Observability - Langfuse | 3/5 | - | raw extract; truncated | `storage_logging_observability` |
| [S46] LegalRuleML Core Specification Version 1.0 | 4/5 | 2026-04-05T13:44:43 | raw extract; truncated | `formal_verification_policy` |
| [S47] GitHub - BerriAI/litellm: The fastest, litest AI Gateway. Rust core with Python SDK. Call 100+ LLM APIs in OpenAI (or native) format with cost tracking, guardrails, load balancing, and logging [Bedrock, Azure, OpenAI, Anthropic, OpenAI, VertexAI, vLLM, Nvidia NIM] | 4/5 | - | raw extract; truncated | `inference_performance_small_models` |
| [S48] LLM-Coordination: Evaluating and Analyzing Multi-agent Coordination Abilities in Large Language Models | 5/5 | 2026-12-18T03:51:13 | raw extract; not marked truncated | `coordination_organization`, `research_evaluation` |
| [S49] llm-coordination-acl-pdf | 5/5 | 2025-04-21T09:53:40-04:00 | raw extract; truncated | `web_browser_network` |
| [S50] GitHub - xiaowu0162/LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory (ICLR 2025) | 4/5 | - | raw extract; not marked truncated | `memory_knowledge_context`, `research_evaluation` |
| [S51] Measuring AI Ability to Complete Long Software Tasks | 4/5 | - | raw extract; not marked truncated | `coding_workbench`, `research_evaluation` |
| [S52] Evaluating frontier AI R&D capabilities of language model agents against human experts | 4/5 | - | raw extract; truncated | `coding_workbench` |
| [S53] Windows Agent Arena: Evaluating Multi-modal OS Agents at Scale | 3/5 | 2025-03-11T18:27:05 | raw extract; not marked truncated | `web_browser_network` |
| [S54] AgentChat - AutoGen | 3/5 | 2026-11-12T10:24:33 | raw extract; not marked truncated | `coordination_organization` |
| [S55] modelcontextprotocol-io | 3/5 | - | raw extract; truncated | `coordination_organization`, `p2p_interoperability` |
| [S56] Biological organisation as closure of constraints | 4/5 | - | raw extract; truncated | `governance_planning` |
| [S57] multiagentbench-acl-pdf | 5/5 | 2025-07-10T13:10:24Z | raw extract; truncated | `coordination_organization`, `p2p_interoperability`, `research_evaluation` |
| [S58] SP 800-218, Secure Software Development Framework (SSDF) Version 1.1: Recommendations for Mitigating the Risk of Software Vulnerabilities \| CSRC | 5/5 | - | raw extract; not marked truncated | `release_supply_chain_provenance`, `sandbox_security_identity` |
| [S59] IR 8202, Blockchain Technology Overview \| CSRC | 5/5 | - | raw extract; not marked truncated | `time_transparency_identity` |
| [S60] GitHub - ossf/scorecard: OpenSSF Scorecard - Security health metrics for Open Source | 4/5 | - | raw extract; truncated | `release_supply_chain_provenance` |
| [S61] GitHub - opentimestamps/opentimestamps-client: OpenTimestamps client | 4/5 | - | raw extract; not marked truncated | `time_transparency_identity` |
| [S62] OpenTimestamps: a timestamping proof standard | 3/5 | 2026-12-14T08:38:44 | raw extract; not marked truncated | `time_transparency_identity` |
| [S63] Principle 7 Promote polycentric governance systems | 4/5 | - | raw extract; not marked truncated | `coordination_organization`, `governance_planning` |
| [S64] GitHub - open-telemetry/semantic-conventions-genai | 4/5 | - | raw extract; not marked truncated | `storage_logging_observability` |
| [S65] Efficient Memory Management for Large Language Model Serving with PagedAttention | 5/5 | 2026-08-24T20:13:28 | raw extract; not marked truncated | `inference_performance_small_models` |
| [S66] Selective Classification for Deep Neural Networks | 4/5 | 2018-02-12T22:11:06-08:00 | raw extract; not marked truncated | `truth_evidence` |
| [S67] NeurIPS Poster Reflexion: language agents with verbal reinforcement learning | 4/5 | - | raw extract; not marked truncated | `memory_knowledge_context` |
| [S68] MemGPT | 3/5 | 2024-03-31T05:58:54 | raw extract; not marked truncated | `memory_knowledge_context` |
| [S69] RFC 9162: Certificate Transparency Version 2.0 | 5/5 | - | raw extract; truncated | `time_transparency_identity` |
| [S70] RFC 9943: An Architecture for Trustworthy and Transparent Digital Supply Chains \| RFC Editor | 5/5 | 2026-12-19T09:30:16 | raw extract; truncated | `release_supply_chain_provenance`, `time_transparency_identity` |
| [S71] seL4 Proofs \| seL4 | 4/5 | 2026-12-18T19:37:35 | raw extract; not marked truncated | `formal_verification_policy` |
| [S72] Provenance | 5/5 | - | raw extract; not marked truncated | `release_supply_chain_provenance`, `truth_evidence` |
| [S73] Evaluating Very Long-Term Conversational Memory of LLM Agents | 4/5 | 2024-08-13T03:22:22 | raw extract; not marked truncated | `memory_knowledge_context` |
| [S74] Pragma statements supported by SQLite | 4/5 | 2026-12-14T18:32:40 | raw extract; truncated | `durable_state_recovery`, `storage_logging_observability` |
| [S75] Write-Ahead Logging | 3/5 | 2026-12-14T18:32:40 | raw extract; not marked truncated | `durable_state_recovery`, `storage_logging_observability` |
| [S76] Make It Big! The Effect of Font Size and Line Spacing on Online Readability | 4/5 | 2016-03-31T10:27:59-04:00 | raw extract; truncated | `ui_hci_accessibility` |
| [S77] Fine-tuning LLMs Guide \| Unsloth Documentation | 3/5 | - | raw extract; not marked truncated | `inference_performance_small_models` |
| [S78] Verus overview - Verus Tutorial and Reference | 4/5 | 2026-12-18T21:37:00 | raw extract; not marked truncated | `formal_verification_policy` |
| [S79] Automatic Prefix Caching - vLLM | 4/5 | 2026-12-08T01:02:02 | raw extract; not marked truncated | `inference_performance_small_models` |
| [S80] Introduction · WASI.dev | 3/5 | 2026-08-26T18:19:47 | raw extract; not marked truncated | `sandbox_security_identity` |
| [S81] How to Meet WCAG (Quickref Reference) | 5/5 | 2025-09-22T16:48:47 | raw extract; truncated | `ui_hci_accessibility` |
| [S82] HTML Standard | 4/5 | 2026-12-18T15:47:15 | raw extract; not marked truncated | `web_browser_network` |
| [S83] Local-first software: You own your data, in spite of the cloud | 3/5 | 2019-04-01T00:00:00 | raw extract; truncated | `memory_knowledge_context`, `p2p_interoperability` |
| [S84] Benchmarking AI Agent Memory: Is a Filesystem All You Need? | 4/5 | 2025-08-12T00:00:00 | raw extract; not marked truncated | `memory_knowledge_context` |
| [S85] LoRA: Low-Rank Adaptation of Large Language Models - Microsoft Research | 4/5 | - | raw extract; not marked truncated | `inference_performance_small_models` |
| [S86] Principles of Mixed-Initiative User Interfaces - Microsoft Research | 4/5 | - | raw extract; not marked truncated | `governance_planning`, `ui_hci_accessibility` |
| [S87] What’s New in WCAG 2.2 | 5/5 | 2026-12-18T14:56:36 | raw extract; not marked truncated | `ui_hci_accessibility` |

Количество источников с truncated extract: 24. Один источник Agentic Benchmark Checklist представлен curated extract receipt с content_length и supported_claims, но без retained raw content. Такие источники используются только в указанных границах и не доказывают результаты Herness.

## 14. Правила использования агентом и открытые owner decisions

1. Выбрать canonical ID, а не документный marker или alias. Прочитать action card и все dependencies.
2. Повторить duplicate crosswalk на свежем HEAD. Если появился более новый canonical record, остановиться и обновить audit pin.
3. До первого прогона применить P-01 и зафиксировать card-specific baseline, arms, sample, caps, metric, stop/kill и evidence digests.
4. Получить применимые owner/lead gates. `dispatchable_now=false` нельзя интерпретировать как скрытое разрешение.
5. Сохранить E-01 evidence. Self-judging не считается независимым ACCEPT.
6. При kill criterion остановить arm, сохранить failed receipt и выполнить rollback. Не подбирать post-hoc порог для желаемого результата.

| Owner decision | Почему нельзя решить молча |
|---|---|
| T-432 identifier collision | Board intake и document autodispatch имеют разный scope под одним ID; N-010 должен создать canonical crosswalk или новый ID. |
| T-433/T-434/T-436 done/PASS против residual clauses | N-014 требует clause-level review; исторический verdict не переписывается без owner-approved append-only migration. |
| T-419 known RED и T-424 v2 regression | Нельзя считать fail-closed RED или disclosed compatibility regression accepted capability. |
| Stale dispatch при board open=0 | N-010 должен пересобрать projection от stamped source revision до нового dispatch. |
| ROADMAP против старого QF-hold для coding/file-write | N-005 и T-427/T-428 требуют явного текущего policy decision до integration или host effects. |
| T-317 PASS против фактического QF NO-GO/BLOCKED 0/4 | PASS относится к prereg/gates, не к QF capability; T-318 остаётся blocked. |
| Canonical UI remote и deploy custody | N-009 требует выбор remote, права публикации и source-to-binary evidence. |
| Production recovery и key custody | N-001/N-002 затрагивают active root, restore, watchdog и protected storage. |
| Live network, external accounts и terms | N-008/N-011 не дают разрешения на network, registration, credentials или external transmission. |
| Mass re-adjudication исторических verdicts | N-013/N-014 требуют review и versioned migration; raw history не переписывается. |
| Публичный timestamp или transparency anchor | Нужен названный внешний верификатор и minimum disclosure; локальной подписи недостаточно. |

**Итог:** сначала остановить known RED/regression и закрыть truth gaps: clause ledger, canonical identity, independent oracle и fresh dispatch projection. Только затем сравнивать first-principles варианты по accepted outcomes, стоимости, вниманию владельца и вреду, а не по убедительности описания.

## 15. Zone A sanitation statement

Этот отчёт ограничен public-safe Zone A. Сохранены IDs, sanitized titles, statuses, repo-relative metadata, public bibliography и SHA-256. Raw goals, prompts, provider/quota details, schedules, owner-policy text, marker contents, absolute paths, IP, node names и credential-file paths не воспроизводятся. Секреты не читались, compromise не заявляется.

Нейтральная редакционная нормализация удалила служебные термины из publishable body без изменения acceptance boundary: human-mediated shell testing, inference units/s, protocol weight и style-variable tests. Публичные source URLs сохранены без изменений.

| Проверка | Результат и объяснение |
|---|---|
| Absolute Unix/Windows paths, IP, node names | В publishable body и reference definitions не допускаются. |
| Em dash и en dash | Не допускаются. |
| `bootstrap` и `onion` | Publishable body: 0; каждый термин встречается один раз только в этой объясняющей строке. |
| `proxy` | Publishable body: 0; термин встречается один раз только в этой строке. Historical title нормализован как human-mediated, операционный route не раскрывается. |
| `token` | Publishable body: 0; термин встречается один раз только в этой строке. Generic performance и UI metadata нормализованы, credential values не раскрываются. |
| Standalone `ключ` | Publishable body: 0; отдельное слово встречается один раз только в этой строке. Raw substring внутри других словоформ анализируется отдельно и не считается standalone occurrence. |
| Raw source substrings | 6202 кандидата проверены автоматически; совпадений с publishable text нет. Receipt не воспроизводит raw values. |

## Reference definitions

[S01]: https://a2a-protocol.org/latest/specification/
[S02]: https://agents.cs.princeton.edu/
[S03]: https://ai.meta.com/research/publications/toolformer-language-models-can-teach-themselves-to-use-tools/
[S04]: https://github.com/AlloyTools/org.alloytools.alloy
[S05]: https://arize.com/docs/phoenix
[S06]: https://arxiv.org/html/2507.02825v1
[S07]: https://ntrs.nasa.gov/api/citations/20030107507/downloads/20030107507.pdf
[S08]: https://spec.c2pa.org/specifications/specifications/2.2/specs/C2PA_Specification
[S09]: https://catala-lang.org/
[S10]: https://cdn.amazon.science/96/a8/1b427993481cbdf0ef2c8ca6db85/cedar-a-new-language-for-expressive-fast-safe-and-analyzable-authorization.pdf
[S11]: https://docs.cedarpolicy.com/
[S12]: https://cheatsheetseries.owasp.org/cheatsheets/Key_Management_Cheat_Sheet.html
[S13]: https://compcert.org/
[S14]: https://pespmc1.vub.ac.be/books/Conant_Ashby.pdf
[S15]: https://crowston.syr.edu/sites/default/files/acmcs94.pdf
[S16]: https://csrc.nist.gov/pubs/sp/800/57/pt1/r5/final
[S17]: https://docs.crewai.com/
[S18]: https://docs.dbos.dev/python/tutorials/workflow-tutorial
[S19]: https://docs.langchain.com/oss/python/langgraph/durable-execution
[S20]: https://docs.restate.dev/tour/workflows
[S21]: https://docs.sigstore.dev/about/bundle/
[S22]: https://docs.temporal.io/durable-execution
[S23]: https://pubmed.ncbi.nlm.nih.gov/15090106
[S24]: https://genai.owasp.org/top-10-for-agentic-applications-2026/
[S25]: https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments
[S26]: https://github.com/AeneasVerif/aeneas
[S27]: https://github.com/OpenHands/OpenHands
[S28]: https://github.com/SWE-agent/SWE-agent
[S29]: https://github.com/ServiceNow/BrowserGym
[S30]: https://github.com/artidoro/qlora
[S31]: https://github.com/automerge/automerge
[S32]: https://github.com/ethz-spylab/agentdojo
[S33]: https://github.com/firecracker-microvm/firecracker
[S34]: https://github.com/huggingface/peft
[S35]: https://github.com/joonspk-research/generative_agents
[S36]: https://github.com/libp2p/specs/blob/master/kad-dht/README.md
[S37]: https://github.com/model-checking/kani
[S38]: https://github.com/sierra-research/tau-bench
[S39]: https://github.com/tlaplus/tlaplus
[S40]: https://github.com/xingyaoww/code-act
[S41]: https://github.com/xlang-ai/osworld
[S42]: https://github.com/yjs/yjs
[S43]: https://gvisor.dev/docs/
[S44]: https://github.com/in-toto/attestation/blob/main/spec/v1/statement.md
[S45]: https://langfuse.com/integrations/native/opentelemetry
[S46]: https://docs.oasis-open.org/legalruleml/legalruleml-core-spec/v1.0/legalruleml-core-spec-v1.0.html
[S47]: https://github.com/BerriAI/litellm
[S48]: https://aclanthology.org/2025.findings-naacl.448/
[S49]: https://aclanthology.org/2025.findings-naacl.448.pdf
[S50]: https://github.com/xiaowu0162/longmemeval
[S51]: https://metr.org/blog/2025-03-19-measuring-ai-ability-to-complete-long-tasks/
[S52]: https://metr.org/blog/2024-11-22-evaluating-r-d-capabilities-of-llms/
[S53]: https://microsoft.github.io/WindowsAgentArena/
[S54]: https://microsoft.github.io/autogen/stable/user-guide/agentchat-user-guide/index.html
[S55]: https://modelcontextprotocol.io/
[S56]: https://montevil.org/publications/articles/2015-mm-organisation-closure-constraints/
[S57]: https://aclanthology.org/2025.acl-long.421.pdf
[S58]: https://csrc.nist.gov/pubs/sp/800/218/final
[S59]: https://csrc.nist.gov/pubs/ir/8202/final
[S60]: https://github.com/ossf/scorecard
[S61]: https://github.com/opentimestamps/opentimestamps-client
[S62]: https://opentimestamps.org/
[S63]: https://www.stockholmresilience.org/publications/publications/2016-02-12-principle-7-promote-polycentric-governance-systems.html
[S64]: https://github.com/open-telemetry/semantic-conventions-genai
[S65]: https://arxiv.org/abs/2309.06180
[S66]: https://proceedings.neurips.cc/paper_files/paper/2017/file/4a8423d5e91fda00bb7e46540e2b0cf1-Paper.pdf
[S67]: https://neurips.cc/virtual/2023/poster/70114
[S68]: https://research.memgpt.ai/
[S69]: https://datatracker.ietf.org/doc/rfc9162/
[S70]: https://www.rfc-editor.org/info/rfc9943/
[S71]: https://sel4.systems/Verification/proofs.html
[S72]: https://slsa.dev/spec/v1.0/provenance
[S73]: https://snap-research.github.io/locomo/
[S74]: https://sqlite.org/pragma.html#pragma_synchronous
[S75]: https://sqlite.org/wal.html
[S76]: https://www.changedyslexia.org/publications/pdfs/2016-CHI-Make%20It%20Big%20The%20Effect%20of%20Font%20Size.pdf?v1.5.15=
[S77]: https://unsloth.ai/docs/get-started/fine-tuning-llms-guide
[S78]: https://verus-lang.github.io/verus/guide/
[S79]: https://docs.vllm.ai/en/stable/features/automatic_prefix_caching/
[S80]: https://wasi.dev/
[S81]: https://www.w3.org/WAI/WCAG22/quickref/
[S82]: https://html.spec.whatwg.org/multipage/server-sent-events.html
[S83]: https://www.inkandswitch.com/essay/local-first/
[S84]: https://www.letta.com/blog/benchmarking-ai-agent-memory/
[S85]: https://www.microsoft.com/en-us/research/publication/lora-low-rank-adaptation-of-large-language-models/
[S86]: https://www.microsoft.com/en-us/research/publication/principles-mixed-initiative-user-interfaces/
[S87]: https://www.w3.org/WAI/standards-guidelines/wcag/new-in-22/

