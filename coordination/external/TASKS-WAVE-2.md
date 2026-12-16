# Внешние задачи — волна 2: крупные пакеты («мясо первым»)

**Статус:** external-ready-wave2. Продолжение [TASKS.md](TASKS.md); первая волна `EXT-001…EXT-007` остаётся в силе.  
**Кому:** внешнему main-агенту и его пулу до 50 субагентов в собственном harness.  
**Правила:** [README.md](README.md) действуют, кроме явного маршрута Wave-2 ниже. Решение по каждому пакету — за lead herness.

## Главное

- У вас свой harness/fork. Работаете в своих ветках и присылаете **PR в публичный репозиторий**; наш active root/GUI/история/ключи/intake не затрагиваются.
- **50 субагентов = партия A из 4 крупных направлений** (M1–M4), затем после нашей проверки — **партия B** (M5–M9). Не 50 мелких задач и не 50 PR.
- **Один пакет/подкоманда = один интегрированный PR**; 4–8 PR на партию, а не 50. Внешний main-агент координирует и сводит работу pod'ов.
- **Research + implementation в одном PR:** пакет сдаёт research-часть (00–06) **и готовый код с тестами** (07). PR может быть draft до ACCEPT; код не мержится до нашего ACCEPT и независимой проверки.
- **Мясо первым:** первая партия — самые большие продуктовые куски (части/контракты, логи, latency/stream/cache, UI). После ACCEPT и доработки у себя — следующий список, партия B.

## Партия A — отдаём первой (50 слотов)

| Пакет | Агентов | Крупный кусок | Состав подкоманд (5 ролей каждая) | Что сдать |
|---|---:|---|---|---|
| **M1 Parts & Contracts** | **20** | VecDHT, flowguard, lexspec, nomos + HCR/contract checker | VecDHT 5, flowguard 5, lexspec 5, nomos 5; HCR-контракт общий | 4 PR: R3/R4-контракт, checker/adapters, fixtures, negative controls, tests, raw |
| **M2 Observability & Logs** | **10** | вся вертикаль логов/телеметрии: `herness.event.v1`, JSONL+zstd/SQLite/hybrid, retention/redaction, `logs.tail/search/stats/why_slow` | 2 подкоманды по 5: схема/хранилище/retention; tools/search/stats/benchmark | один-два PR: код, тесты, benchmark на санитизированных логах |
| **M3 Latency, Streaming & Cache** | **10** | latency breakdown, TTFT/события tool_call/tool_result/llm_start, reconnect/cancel, cache/warm-room, reasoning/бюджеты | 2 подкоманды по 5: latency+streaming; cache+context+budgets | PR: инструментарий/события/кэш + тесты, raw-замеры на temp |
| **M4 UI System** | **10** | типографика 16/14/13, масштаб 100–150%, WCAG 2.2, адаптивность, ask-user/plan/todo UX | 2 подкоманды по 5: type/scale/responsive/visual; a11y/keyboard/focus/UX | PR в UI-репозиторий: код, тесты, temp-скриншоты/A-B, ограничения |

**Если агентов меньше 50:** приоритет M1 → M2 → M3 → M4; внутри M1 первыми VecDHT и lexspec.  
**Если агентов 50:** можно запускать все M1–M4 сразу; ревью PR — в порядке M1 → M2 → M3 → M4.

### Роли внутри подкоманды

1. **Lead / market+science** — 01–02, формат, сроки.
2. **First-principles architect** — 03–04, свой/гибридный кандидат.
3. **Implementation** — код в fork/ветке, интеграция в API/CLI/UI.
4. **Test/benchmark** — 05-prereg до теста, 06-отчёт, raw, негативные контроли.
5. **Red-team / integrator** — проверка claims/хэшей/ссылок/лицензий, сведение 5 результатов в один PR, 07-implementation, ограничения.

## Партия B — **следующий список** (после ACCEPT и проверки партии A)

Если вы выполнили партию A и она принята — вот вам следующий список; те же 50 агентов переключаются на него, новые 50 не добавляются.

| Пакет | Агентов | Крупный кусок | Что сдать |
|---|---:|---|---|
| **M5 Kernel/TCB** | 10 | verified kernels, seL4/LionsOS/WASM/guest vs native, Lean/Kani/Verus, TCB-леджер | claims→evidence→TCB таблица + proof/PoC-план/минимальный harness, если ресурсы разрешены |
| **M6 Agent Runtime** | 10 | role-aware dispatch/fairness, бюджеты/anti-stagnation, AGENT-GUIDE, goal-review | код/тесты/дизайн; без sealed loopmod без R17-процесса |
| **M7 Security & Recovery** | 10 | owner-gating/S13, recovery/orphan intake, секреты/redaction, prompt injection, backup/rollback | threat models + tests + минимальные защитные механизмы |
| **M8 Release, CI & Installer** | 10 | reproducible bundle, SBOM/provenance, installer matrix, CI-preflight, release notes, upgrade | скрипты/PR/проверки в temp; без публикации/тегов |
| **M9 Memory, Evidence & GAS/GOS interop** | 10 | SQLite WAL+FTS5 память, evidence ledger, GAS/GOS bridge, compat | вертикальный срез + tests + migration/rollback |

**Условие перехода:** партия B отправляется/начинается только после того, как мы проверили A (наш независимый прогон, ACCEPT/REVISE/REJECT, доработка/merge). Если A не принята — B не начинаем.

## Как брать и что присылать

1. **Claim** в issue/PR: `claim WAVE-2 <M1|M2|M3|M4> — <part/subteam> — <pod lead>; branch ext/w2-<part>-<slug>; expected date; 1 PR`.
2. Ветка от актуального public main; baseline commit — в PR; один пакет/подкоманда = одна ветка/один PR.
3. В PR: `research/external/WAVE-2/<Mx>/` с `00-task`, `01-market-open-source`, `02-science-established`, `03-first-principles`, `04-candidates`, `05-prereg.json`, `06-test-report.md` (+raw/команды), `07-implementation.md`; код/тесты — в согласованной зоне; DCO Signed-off-by.
4. **Код не мержится** до ACCEPT research и нашей проверки; draft PR допустим; после ACCEPT/merge дальнейшая доработка — наша.
5. **Границы:** никаких секретов/ключей, active root/GUI/истории/intake, S13/owner-gated, прямых push в main, релизов/тегов, массовых `/ask`; не «восстанавливать» старые parts без T-241; спецификация/README не выдаётся за доказательство; если ресурс/стенд недоступен — честный `UNTESTED/blocked`.
6. **Зоны кода:** не пересекать чужие модули без согласования; при конфликте — новый адаптер/новый файл и отдельный PR. M1 — `parts/`, `proofs/`, новые `tools/contract*`; M2 — новые `core/observability*`, `bin/log*`, `tests/*log*`; M3 — `core/live.py`, `bin/stream_base.py`, `provider/`, `bin/room_ui.py`, новые `core/telemetry*`; M4 — `herness-ui-rs/src/` (PR в UI-репо). Существующие sealed/loopmod/gate-файлы не менять.
7. **Definition of Done:** research pack + prereg/тест (или явное UNTESTED) + implementation PR с тестами/negative controls + raw/команды + ограничения; зелёные проверки; DCO. Нет артефакта/теста — нет приёмки.

## Что получите обратно

Мы триажим PR, независимо проверяем, отвечаем `ACCEPT` / `REVISE` / `REJECT` / `NEED-INFO`. Один PR — один пакет; 50 мелких PR не принимаем. После проверки партии A передаём партию B тем же 50 агентам. Всё, что требует owner/активного root/ключей, — только владельцу.
