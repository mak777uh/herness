# Внешние задачи — волна 2: крупные пакеты («мясо первым»)

**Статус:** external-ready-wave2. Продолжение [TASKS.md](TASKS.md); первая волна `EXT-001…EXT-007` остаётся в силе.  
**Кому:** внешнему main-агенту и его пулу до 50 субагентов в собственном harness.  
**Правила:** [README.md](README.md) действуют, кроме явного маршрута Wave-2 ниже. Решение по каждому пакету — за lead herness.

**Перед claim обязательно прочитайте раздел «Контекст и научный контур» в конце этого файла** (он относится ко всем M1–M9). Задание без этого контекста не берите: внешний агент не имеет доступа к нашей истории переписки.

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

---

## Контекст и научный контур (обязательно для всех M1–M9)

### Что такое herness и зачем это

**herness** — персональный agent harness: рабочий агент в изолированной Linux-комнате, Windows-клиент/UI и набор проверяемых границ. Цель — рабочий режим, самодификация интерфейса/харнесса и нормальное выполнение длинных задач; пять равнозначных столпов — **безопасность, правдивость, скорость, качество работы, экономия**. herness — не демо и не «обещание»: всё, что заявляется работающим, должно иметь измерение/тест/evidence; owner-gated решения принимает только владелец.

Вы работаете во **внешнем контуре** (свой harness, свой fork). Вы не имеете доступа к нашему активному root, GUI, истории, ключам, intake и owner-решениям. Ваш PR — предложение; решение о merge/accept — за lead herness.

### Что прочитать до старта (обязательный минимум)

- [AGENTS.md](../../AGENTS.md) — правила репозитория, запреты, стиль доказательств.
- [coordination/external/README.md](README.md) — как брать задачи, claim, формат пакета, границы, DCO/лицензии.
- [TASKS.md](TASKS.md) — первая волна; [TASKS-WAVE-2.md](TASKS-WAVE-2.md) — этот список.
- [docs/WORKFLOW.md](../../docs/WORKFLOW.md), [docs/VERIFICATION-METHODS.md](../../docs/VERIFICATION-METHODS.md), [docs/VERIFICATION-SPEC.md](../../docs/VERIFICATION-SPEC.md) — что считается доказательством, измерением и пределом.
- [CLAIMS.md](../../CLAIMS.md), [NOT-CLAIMED.md](../../NOT-CLAIMED.md), [docs/ROADMAP.md](../../docs/ROADMAP.md) — принятые claims, что не заявлено, приоритеты.
- Для частей и verified-ядра: [docs/PLAN-AUTONOMY.md](../../docs/PLAN-AUTONOMY.md), [docs/PARTS-VECDHT-R3-R4.md](../../docs/PARTS-VECDHT-R3-R4.md), [docs/KERNEL-CANDIDATES-R2.md](../../docs/KERNEL-CANDIDATES-R2.md), [docs/KERNEL-SWAP.md](../../docs/KERNEL-SWAP.md), [parts/README.md](../../parts/README.md), [parts/MANIFEST.json](../../parts/MANIFEST.json).

Если в вашем пакете нужен код конкретного модуля — сначала прочитайте его README/тесты и `python bin/hs.py refs search "<ваша боль>"`; пустой результат поиска тоже записывается в пакет. Не начинайте с новой библиотеки, не проверив существующее в репозитории.

### Научный контур — жёсткий порядок (обязателен для каждого пакета)

1. **01-market-open-source.md** — сначала открытый рынок: GitHub/GitLab/реестры/доки; ссылка+дата, лицензия, активность, что реально умеет, ограничения/цена. Не считать звёзды мерой качества; фиксировать пустые поисковые запросы.
2. **02-science-established.md** — научные и проверяемые свидетельства: статьи/стандарты/RFC/независимые бенчмарки; для каждого утверждения — **DOI/URL + год**, тип доказательства, сила: установлено / спорно / неизвестно. Выдуманные ссылки и числа запрещены; README вендора — факт о реализации, а не доказательство превосходства.
3. **03-first-principles.md** — **обязательный собственный/гибридный кандидат**, выведенный из требований herness (owner, offline/WSL/QEMU, read-only, обратность, цена, безопасность). Он может не существовать на рынке; он должен быть специфицируемым и тестируемым. Не выбирать «популярное» вместо него.
4. **04-candidates.md** — 3–6 кандидатов: минимум один рыночный, один научный и обязательно первый-принципный; сравнение по критериям, предсказание PASS/FAIL до теста, отброшенные — с причиной.
5. **05-prereg.json** — порог и метрика **до** теста: вопрос, гипотеза, arms, primary metric, unit, test, stopping rule, kill criteria, negative control, environment, limits. Порог после результата не менять; новый порог = новая гипотеза. Зафиксировать commit/ссылку до прогона.
6. **06-test-report.md** + `raw/` — только после prereg; тестировать **всех** кандидатов, включая первый-принципный, на одних данных/метриках/контролях; команды, окружение, raw JSON/логи, повторы/разброс, минимум один negative control; вердикт PASS / FAIL / INCONCLUSIVE / VOID по заранее объявленному критерию; «что это не доказывает». UNTESTED не считать PASS.
7. **07-implementation.md** + PR — после ACCEPT research/теста; минимальный код + тесты/negative controls + документация/числа; ссылки на prereg/отчёт; без посторонних файлов и massive reformat. Для Wave-2 разрешён **один draft PR с research + implementation**; merge только после нашего ACCEPT.

**Запрещено:** выдуманные ссылки/цифры; «наука говорит» без источника; консенсус пяти агентов вместо доказательства; выдача README/спецификации за доказательство; объявлять первый-принципный кандидат лучшим без теста; писать код до PASS (кроме draft PR, который не мержится).

### Границы и правила работы

- Свой fork/ветка; PR в публичный `mak777uh/herness` (UI — `herness-ui`); **один пакет/подкоманда = один PR**, DCO; не 50 PR.
- Не трогать `main` напрямую, stable-теги/релизы, `intake/`, `ops/`, `history/`, ключи, активный root/GUI/8791; не запускать незнакомый код на активном хосте; тесты — изолированно/temp.
- Не менять `core-rs/src/loopmod.rs`, `bin/accept.py`, `bin/hs.py`, sealed W03/W18 и gate-пороги без отдельного lead/owner-решения; sealed-изменения — только через штатный successor.
- Не выполнять owner-gated (стены/consent/лицензия/ресурсы/политика/секреты/финансы); без секретов/ключей/личных данных в PR/issue/логах/скриншотах; не создавать новых постоянных агентов/ячеек herness.
- Нет доступа к стенду/ресурсу — так и написать `blocked/UNTESTED`; не подгонять результаты. Один follow-up максимум; затем reject.
- В PR: `[Mx] ...`, baseline commit (актуальный public main), changed paths, команды/rc/raw, hash/ссылки, ограничения, DCO. Результат без артефакта/теста не принимается.

### Что уже известно по вашим пакетам (не считать непроверенное — доказанным)

- **M1 Parts & Contracts.** В репозитории реально есть `parts/VecDHT`, `parts/flowguard-spec`, `parts/lexspec`, `parts/nomos`; читать `parts/MANIFEST.json`, `parts/README.md`, `docs/PARTS-VECDHT-R3-R4.md`, `docs/PLAN-AUTONOMY.md`. Части R3/R4 — предложения/контракты, не доказательства; старые части не «восстанавливать» без решения T-241. HCR/Contract Capsule — кандидат из research-волны, а не принятая истина. Для VecDHT учитывайте оговорку R2/flaky relay; проверяйте фактический код и тесты, а не README.
- **M2 Observability & Logs.** В репозитории уже есть `bin/herness_logs.py`, `core/journal.py`, `tests/herness_logs_cases.py`, docs/HSJ; внешний EXT-001 дал research-прототип и бенчмарк, но production-вертикаль не принята и large-режим независимо не перепроверен. Новые файлы — `core/observability*`/`bin/log*`; не ломать существующий журнал; не хранить CoT/ключи/тела ответов. Проверять на санитизированных логах/temp.
- **M3 Latency, Streaming & Cache.** Смотреть `core/live.py`, `bin/stream_base.py`, `provider/`, `bin/room_ui.py`, `tests/`; активные 8791/8790/GUI не трогать. Live-прогоны только temp + lead/lock; уже известны остановки anti-stagnation и `truncated` (OPT-021) — не выдавать их за успешную работу с длинными задачами. Сериализация/события/бюджеты — с тестами и raw.
- **M4 UI System.** Отдельный репозиторий `herness-ui-rs`/`herness-ui`; смотреть исходники UI (app/ask_user/stream), UI-тесты, docs/ASK-USER-T160.md. Уже есть ask-user форма и live-refresh; ручные CUA-клики не выполнялись (APP_APPROVAL_UNAVAILABLE), это ограничение не обходить. Типографика/доступность/адаптивность — по specs; никакого active GUI/deploy.
- **M5 Kernel/TCB.** `docs/KERNEL-CANDIDATES-R2.md`, `docs/KERNEL-SWAP.md`; не заявлять «Linux заменён»; ресурсы/QEMU/PoC только в разрешённых пределах (без >5GB скачиваний без owner); claims→evidence→TCB и ограничения обязательны.
- **M6 Agent Runtime.** `core/task_dispatch.py`, `core/task_protocol.py`, `core/task_loop.py`, `bin/task_*`; уже был баг round-robin (T-161/T-162 перепутаны ролями) — проверять ownership/fairness; sealed loopmod/accept не менять без R17; бюджеты/anti-stagnation — только с negative controls.
- **M7 Security & Recovery.** Owner-gating/S13, `BUG-014` orphan intake/pending (`intake/` не удалять!), secrets/redaction, prompt injection, recovery/rollback. Не смягчать гейты; тесты negative; owner-решения не принимать самим. Секреты — приватно, по правилам безопасности репозитория.
- **M8 Release/CI/Installer.** `release/`, `packaging/`, `.github/`, `docs/RELEASE-FORMAT.md`; текущие stable UI/herness не переписывать, ничего не публиковать; проверки — только temp/тестовый тег; `verify_release.ps1` после публикации — обязанность lead, не внешнего PR.
- **M9 Memory/Evidence/GAS interop.** SQLite WAL+FTS5 — производный индекс, HSJ/audit — источник; `gas_bridge/`, `compat/`, `tools/`, `docs/` — смотреть актуальные README; миграция/rollback/negative tests обязательны; никаких секретов/owner-gated.

**Коротко: вы не должны помнить нашу переписку. Всё, что нужно для исполнения, должно быть в этом файле, [README.md](README.md), linked docs и вашем PR-пакете. Если чего-то не хватает — спросите в issue, не угадывайте.**

## Дальний горизонт (не в текущих 50 слотах)

[TASKS-FUTURE.md](TASKS-FUTURE.md) — будущие research-задачи. Первая: **F-01 (M10) — можно ли заменить крупные куски кода/функционала herness маленькими моделями (fine-tuned / trained from scratch), и где это оптимально**. Ориентир — [MakazhanAlpamys/Soup](https://github.com/MakazhanAlpamys/Soup); это research-only идея для отдалённого будущего, не партия A/B и не сейчас.
