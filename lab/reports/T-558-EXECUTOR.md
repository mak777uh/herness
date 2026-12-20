# T-558 — NEXUS-02 design-only sketch (executor-research)

Дата: 2026-12-20. Verdict: **PASS** (docs/research; design-only, NOT RUN). Создан `docs/nexus/NEXUS-02-SKETCH.md`; live desktop/UIA/screenshot/OCR/сеть/браузер не запускались; новых benchmark claims нет.

## Содержание скетча
- **Пробелы UIA-first canonical scene schema** (таблица по role/name/state/bounds/ancestry/timestamp/provenance): роль нормализация ControlType vs ARIA + role_raw + unknown; name_source/confidence/stability; state_unknown/модальность; bounds_space/DPI/occlusion/visible_rect; ancestry/depth/control_id/стабильность id; observed_at_wall/scan_started-finished/provider_latency_ms/source_snapshot_id; source_layers/provider_version/truncated.
- **Поля неопределённости/belief-state**: BeliefState для узла (proposition, belief, evidence_class observed/inferred/proved/predicted/unknown, supports, last_verified_at, ttl, stale), разделение exist_confidence vs propositional_confidence, stale/unknown при падении UIA или TTL, conflict UIA vs OCR/screenshot, tier/fresh-witness для irreversible commit (ссылка на synthetic_control_decision из NEXUS-01 фикстур).
- **Что нельзя заявлять без live-прогона**: H1 (UIA-first снижает SDR/TTR ≥2×), точность/быстрота/стоимость UIA vs screenshot, калибровка confidence, эффект A2/A3, перенос за пределы Windows, любые population-оценки; NEXUS-01 `live_execution_authorized=false`; owner gates обязательны.
- **Риск сверхобобщения screenshot-only vs UIA-first**: UIA неполная/устаревшая/лживая по accessibility; canvas/Electron; нельзя считать UIA «канонической правдой»; равный info budget/harness arms (запрет hidden channel advantage из NEXUS-01); синтетика не переносится на реальность; риск спрятать преимущество в новых метаданных.
- **Связи**: AUDIT-01 (Q3 проекция агента, H1), AGENT-VIEW-TASK-SPEC (herness.agent-view.v1, API, §10 open questions), NEXUS-01-BENCHMARK-DESIGN.md/.json, NEXUS-01-PREREG-READY.md, NEXUS-01-PREREG-MANIFEST.json; кандидаты шагов: agent-view.v2 schema mock-first, NEXUS-02 prereg после owner gate, negative controls, calibration.
- Явно NOT RUN; T-553 8 offline fixture-методов и T-555 6 manifest-тестов — только протокольная математика/консистентность, не результаты.

## Evidence
`docs/nexus/NEXUS-02-SKETCH.md` (sha256 в `lab/tasks/T-558-evidence/summary.json`); ссылки на существующие docs. Тестов в этой задаче нет (docs-only). Сеть/секреты/desktop не использовались.

## Границы
Design-only S0; рекомендации — гипотезы для ревью; UIA-риски (canvas/Electron/stale) — известные по документации, не измерены; реальных OSWorld/UIA данных нет; код не менялся.
