# NEXUS-02 SKETCH — UIA-first scene uncertainty protocol, open questions (T-558, design-only)

**Статус: NOT RUN. Design-only (S0); это скетч следующего шага, НЕ протокол, НЕ prereg, НЕ результат.** Никаких live desktop/UIA/screenshot/OCR/сеть/браузер/агентов/бенчмарк-прогонов в этой задаче не выполнялось; новых benchmark-claims нет; QF-hold остаётся. Опирается на `docs/nexus/AUDIT-01.md`, `AGENT-VIEW-TASK-SPEC.md`, `NEXUS-01-BENCHMARK-DESIGN.md/.json`, `NEXUS-01-PREREG-READY.md`, `NEXUS-01-PREREG-MANIFEST.json`; pinned commit `4a563538` (audit); T-553/T-555 — design-only.

## 0. Кратко
NEXUS-01 спроектировал первый шаг A0 (screenshot-CUA) vs A1 (UIA tree) на planted discrepancy протоколе (SDR/TTR, inert controls). NEXUS-02 — следующий вопрос: **что именно должна содержать каноническая UIA-first сцена, чтобы агент мог отличить знание от уверенной догадки** и чтобы UIA-первый подход не переоценивался по сравнению со screenshot-only. Здесь перечислены пробелы схемы `herness.agent-view.v1` (AGENT-VIEW-TASK-SPEC) и поля неопределённости/belief-state, которые hypothesемо понадобятся A1/A2/A3; ничего не заявляется как проверенное.

## 1. Пробелы UIA-first canonical scene schema (role/name/state/bounds/ancestry/timestamp)
Текущий черновик `AGENT-VIEW-TASK-SPEC.md` (§5, `herness.agent-view.v1`): nodes `{id,parent,kind,name,bounds,state,actions,evidence_class,confidence,source_layer}`, window{hwnd,pid,title,rect}, deltas, unknowns, limits, `at_monotonic_ms`, `ttl_ms`. Пробелы для **канонической UIA-first сцены**:

| Область | Что есть в черновике | Пробел / нужное поле |
|---|---|---|
| **role** | `kind` (window/text_field/...) | Нет нормализованной таксономии UIA ControlType vs ARIA role; нужно `role_canonical` (нормализация ControlType→роль) + `role_raw_uia`; неоднозначные custom controls → `role=unknown` с `evidence_class=unknown`, а не выдуманная роль |
| **name** | `name` из UIA | Имя может быть пустым/динамическим/локализованным; нужно `name_source` (AutomationId/Name/LabeledBy/adjacent text/OCR), `name_confidence`, `name_stable`; секретные/парольные значения не переносятся (правило уже есть: value только не-пароль) |
| **state** | `enabled/offscreen/has_focus` и пр. | Нужны ToggleState/ExpandCollapse/Selection/Value (без секрета), `state_source`, `value_provided`; а также `modal`/`owned_window`/`active`. Отсутствующий паттерн ≠ false — нужен `state_unknown:[...]` |
| **bounds** | `bounds` screen DIP | Нужны `bounds_space` (screen DIP / physical px / client), DPI scale, clipping/occlusion (окно перекрыто), `visible_rect`, `is_offscreen`, и координаты относительно чего (AGENT-VIEW-TASK-SPEC требует screen DIP). Без этого bounds нельзя сопоставлять с OCR/screenshot |
| **ancestry** | `parent` (id) | Нужна полная цепочка `ancestry:[id…]` до окна/desktop, `depth`, `sibling_index`, `path` (role/name кортеж), `control_id`/AutomationId; стабильность id между снимками (canonical id policy, сейчас `av-<hash8>` по дереву) |
| **timestamp** | `at_monotonic_ms`, `ttl_ms`, `seq`, snapshot_id | Нужна `observed_at_wall` (для сопоставления с внешними логами), `scan_started/scan_finished` (сбор может занимать время → узлы сняты в разные моменты), `provider_latency_ms`, `source_snapshot_id` для inferred/OCR, `ttl` отдельно для узлов/окна и отдельно для решения |
| **provenance** | `evidence_class` ∈ observed/inferred/proved/predicted/unknown, `source_layer` | Нужно `source_layers:[…]` (UIA+OCR+grid одновременно), `provider/`/`provider_version`, `query_filters` (лимиты/срезы), `truncated`/`hit` (уже ограничение `limits`) |

Правило дизайна: поля неопределённости обязательны для каждой канонической сцены (`unknowns` — не пустой список, а типизированные `UnknownItem{area/node_id, what, evidence_class, suggested_probe, freshness}`), иначе «каноничность» превратится в самоуверенность.

## 2. Поля неопределённости / belief-state, которые нужны
Минимальный набор для A1 (UIA) и последующих A2/A3 (контракты+reconciliation, counterfactual/active perception):
- **BeliefState для узла**: `{proposition: "node n2 exists" | "value(n2)=X" | "button enabled" | "dialog is modal", belief ∈ [0,1] | interval, evidence_class: observed|inferred|proved|predicted|unknown, supports: [snapshot_ids/event_ids], last_verified_at, ttl_ms, stale: bool}`.
- **Связь с UIA**: `observed` (UIA нашёл сейчас) ≠ `true meaning`; confidence из черновика «confidence=1.0 по факту присутствия (не истинность смысла)» → нужно различать `exist_confidence` (UIA node present) и `propositional_confidence` (значение/смысл) — сейчас одна колонка.
- **Stale/unknown**: провайдер UIA упал → `stale=true`, `unknowns` (уже в spec §7); TTL истёк → stale; «не считать элементы gone по таймауту»; отсутствие узла = `unknown` (не observed absent) до повторного подтверждения.
- **Contradiction**: когда UIA и OCR/screenshot расходятся → `conflict: {a_support, b_support, resolution: unresolved|recheck|choose_a|choose_b}` и `evidence_class=conflicted` (в прerег не сводить молча к majority vote).
- **Commit/irreversible action**: перед действием, изменяющим reversible-к-невосстановимому состоянию, нужен `tier ∈ observed/inferred/proved` и fresh witness (см. NEXUS-01 `synthetic_control_decision` fixture: irreversible + tier≠proved + без owner_grant → refuse; poisoned/не fresh → disagree-or-quarantine) — belief-state должен это отражать.
- **Ограничение belief-state**: это гипотеза представления, а не доказанная мониторинг-система; confidence калибровка не проверена (нет live калибровочного набора).

## 3. Что НЕЛЬЗЯ заявлять без live-прогона (NOT CLAIMED)
- Что UIA-first снижает SDR/TTR против screenshot-CUA (H1 из AUDIT-01/NEXUS-01) — гипотеза, не результат; NEXUS-01 не исполнялся (`live_execution_authorized=false`, `prereg_run_performed=false`).
- Что UIA «точнее/быстрее/дешевле» чем скриншоты (по времени, байтам, токенам, латентности) — нет измерений.
- Что canonical scene schema/docs улавливает реальные провалы (нет live-проверки на реальных Windows приложениях; UIA может отсутствовать на canvas/custom controls, плюс privacy/security поля не проверены live).
- Что «confidence=1.0» калиброван или что belief-state улучшает решения.
- Что A2/A3 (контракты+reconciliation, counterfactual) дадут эффект; что неопределённость покрывается полностью; что подход переносится за пределы Windows (AT-SPI, web, mobile).
- Любые population-оценки, перенос из синтетических фикстур T-553/T-555 на реальные OSWorld задачи (там `osworld_task_id: null` для синтетики; реальных ID нет).
- Что live desktop/OSWorld разрешён: owner gates (network/browser/desktop_read_write_control/shell/agent&site credentials/external host) требуют отдельного явного согласия владельца.

## 4. Риск сверхобобщения: screenshot-only vs UIA-first
- **Screenshot-only (A0)**: сильные стороны — видит то, что реально отрисовано (canvas, custom controls, визуальное состояние), но не знает семантики (роль/имя/ancestry/toggle state) и скрыт от надёжных selector/verifier; есть риск «уверенной догадки» по пикселям (OCR/grid).
- **UIA-first (A1)**: даёт role/name/state/ancestry напрямую — и здесь главный риск **overgeneralization**: UIA может быть *неполной* (canvas, Electron-приложения дают частичное дерево; custom-drawn controls), устаревшей (stale после async-обновления), ложной по accessibility (UIA «есть узел» ≠ «пользователь видит»), а харнесс рисования может не совпадать с видимым. Считать UIA-дерево «канонической правдой» и без кросс-проверки с пикселями — ошибка.
- **Не гибрид без prereg**: нельзя сравнивать «screenshot-only» против «UIA-first + OCR + grid + скрытый выигрыш в данных» — в NEXUS-01 запрещено «hidden channel advantage or ground-truth preview», arms должны иметь одинаковый budget/harness/adapter/prompt/grader/perturber (дизайн §scope).
- **Синтетика ≠ реальность**: фикстуры T-553 (SDR/TTR, cyclic cells) — только определения/математика; перенос на реальные приложения не доказан, overclaim риск высок. При первом live-прогоне нужны negative controls (inert no-op), blinded evaluator, независимый Post.
- **Ограничение схемой**: добавляя поля belief/uncertainty, легко «спрятать» UIA-преимущество в новом интерфейсе (info leak: больше метаданных агенту в A1, чем в A0) — prereg NEXUS-02 должен зафиксировать равный info budget и запретить A1-только поля, влияющие на агентское решение, до проверки.

## 5. Связь с документами и задачи-кандидаты (design-only)
- `docs/nexus/AUDIT-01.md` — Q3 проекция агента: UIA/AT-SPI vs MCP/App Intents vs task-scoped capability namespace; H1 снижения SDR ≥2×.
- `docs/nexus/AGENT-VIEW-TASK-SPEC.md` — черновик `herness.agent-view.v1`, API make_snapshot/diff/query, open questions §10.
- `docs/nexus/NEXUS-01-BENCHMARK-DESIGN.md/.json` — planted discrepancy protocol, SDR/TTR/O2D/IUR/PostECE, inert controls, owner gates, `public_fixture_key_warning`.
- `docs/nexus/NEXUS-01-PREREG-READY.md` + `NEXUS-01-PREREG-MANIFEST.json` — synthetic fixtures vs OSWorld IDs (none claimed), 32 synthetic/8 families manifest, owner gate before live desktop/OSWorld.
- Следующие шаги (не начаты): (1) заморозить schema `herness.agent-view.v2` с полями §1–2 (mock-first, synthetic tests исходя из spec §8); (2) NEXUS-02 prereg: UIA-first ± uncertainty fields vs screenshot-CUA на реальных OSWorld задачах после owner gate; (3) negative controls: stale TTL, UIA-провайдер упал, скрытый/парольный узел, расхождение UIA vs OCR; (4) calibration check belief-state (только с live данными).
- Явно **NOT RUN**: никаких live прогонов в этом документе; никаких новых benchmark claims; T-553 8 offline fixture-методов и T-555 6 manifest-тестов — только протокольная математика/консистентность, не результаты NEXUS-02.

## 6. Честные границы / UNKNOWN
- Это скетч на основе чтения существующих docs (включая все перечисленные выше; design-only S0); без кода и без live. Все рекомендации — гипотезы для ревью, не валидированные решения.
- Указанные сценарии UIA (canvas/Electron/async stale) — известные риски по документации/аудиту, НЕ измеренные в этой работе.
- Реальных OSWorld task files/VM/UIA деревьев нет; UIA на Windows в этой среде не проверялась.
- Полный список полей — предложение; владелец/аудитор должны подтвердить минимализм (не расширять контракт преждевременно).
