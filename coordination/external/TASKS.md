# Внешние задачи (первая волна, research-only)

> **Вторая волна — крупные пакеты «мясо первым»: [TASKS-WAVE-2.md](TASKS-WAVE-2.md).** Там 50 слотов: партия A (M1 Parts 20, M2 Logs 10, M3 Latency/Streaming 10, M4 UI 10), после её проверки — следующий список, партия B (M5–M9). Для Wave-2 пакет может включать research **и готовый код** в одном draft PR; код не мержится до ACCEPT. Первая волна ниже остаётся research-only по старым правилам.

> **Дальний горизонт:** [TASKS-FUTURE.md](TASKS-FUTURE.md) — будущие research-задачи (F-01: замена крупных кусков кода маленькими моделями; Soup как ориентир). Не входит в текущие партии и не открыто сейчас.

**Правила:** см. [README.md](README.md). Это **не** разблокировка внутренних задач и не разрешение на реализацию. Сейчас открыт только этап исследования: открытый рынок → исследования и тесты → кандидат из первых принципов → кандидаты → prereg → тест. После принятого research/теста lead herness отдельно решает, открывать ли реализацию. Внутренние T-статусы не менять.

**Как брать:** главный внешний агент (main-агент) пишет claim в GitHub-issue/PR; одна задача — одна ветка/один PR; не больше 5 PR одновременно на первую волну. Стартовая рекомендация: `EXT-001`, `EXT-002`, `EXT-003`, `EXT-004`.

**Для каждой задачи обязательно:** пакет включает **свой/гибридный кандидат из первых принципов** (`03-first-principles.md`), и он тестируется объективно вместе с рыночными и научными кандидатами по одним критериям. Нельзя выбрать готовое решение только потому, что оно популярно, или отбросить свой кандидат без теста. См. README §3C–3F.

| ID | Внутр. T-ID | Тема | Приоритет | Что берём сейчас |
|---|---|---|---|---|
| EXT-001 | T-244 | Научный выбор логов харнесса: event log/trace, JSONL+zstd, SQLite FTS5/Parquet/DuckDB/Tantivy, схема herness.event.v1, benchmark и первая вертикаль | Высокий | Research + prereg теста; реализация — после ACCEPT |
| EXT-002 | T-243 | Скорость/P0: «привет» 3 tok/s, бесконечное ожидание, end-to-end latency breakdown, reasoning/провайдер/мост | Высокий | Research + воспроизводимый план замера; без active GUI/root |
| EXT-003 | T-245, T-250 | Верифицированное ядро: K0-таблица, критерии, сравнение A (hypervisor+Linux guest) / B (native seL4/LionsOS), что реально доказано | Высокий | Research/критерии; PoC и ресурсы — отдельно, только после решения |
| EXT-004 | T-246 | Типографика/читаемость: роль-токены 16/14/13, масштаб 100–150%, A/B 1280/1536/960, длинный текст | Средний | Research + дизайн A/B-плана; UI-код не трогать без согласования room-ui |
| EXT-005 | T-249 | Контракты частей R3 (входы/выходы/границы/доказательства) и R4-мост; R2 для flowguard/VecDHT | Высокий | Research/контракт-предложение; реализация — после ACCEPT |
| EXT-006 | T-242 | Верификация стен/мостов V2: flowguard/lexspec/nomos, TCB-леджер, single-control-point/noninterference/composition, Lean/Kani/Verus | Высокий | Research/проект свойств; доказательства только после ревью |
| EXT-007 | T-237 | Авто-обновление AGENT-GUIDE: триггеры, проверка фактов/ссылок, owner-gated, откат | Средний | Research; зависит от self-extension/agent-guide |

## EXT-001 — логи харнесса

- **Задача:** выбрать научно обоснованный и протестированный подход к логам/трассам; затем (после ACCEPT) — схема `herness.event.v1`, первая вертикаль и агентские tools `logs.tail/search/stats/why_slow`.
- **Контекст:** три плоскости — audit HSJ, telemetry latency/tokens/errors, debug short retention; кандидаты JSONL+zstd segments, SQLite hot index/FTS5, DuckDB/Parquet aggregates, Tantivy/ClickHouse позже; без CoT/ключей/тел ответов; лимиты/redaction.
- **Research output:** landscape (форматы/хранилища/инструменты), science (бенчмарки/компромиссы/научные работы), candidates, prereg benchmark (p50/p95, сжатие, запись, цена на реальных/фиктивных логах), тест.
- **Нельзя:** active root/GUI/история/ключи; менять HSJ-схему без ревью; реализовывать до принятия.

## EXT-002 — скорость/P0

- **Задача:** разложить end-to-end latency на этапы (UI send/worker, warm idle/ensure_daemon, bridge non-streaming, reasoning tokens, provider latency, stale pending), проверить гипотезы и предложить измеримое исправление.
- **Research output:** landscape (как измеряют latency в агентских харнессах/LLM-сервисах), science (что известно о TTFT/очередях/бюджетах reasoning), candidates, prereg на temp-замерах; **ваши замеры — только в вашем fork/temp; активный 8791/история не трогаются**.
- **Нельзя:** писать в active GUI/root, менять модель/провайдера, массовые «привет», трогать pending intake/BUG-014.
- **Реализация:** после ACCEPT и отдельного решения lead; без заявления «исправлено» без замера.

## EXT-003 — верифицированное ядро

- **Вопрос:** какие verified-ядра/подходы документированы (seL4, Muen, CertiKOS/mCertiKOS, Hyperkernel, Verve, Pip-MPU, коммерческие; Linux-ABI verified?), какие свойства доказаны, на какой платформе, с каким TCB; что применимо к x86/Windows-хосту/QEMU.
- **Кандидаты:** A — seL4/Muen hypervisor + Linux guest; B — native seL4/LionsOS; C — baseline Linux; D — native + Linux tool-appliance. Нужны критерии/таблица 29 стен/15 механизмов (см. `docs/KERNEL-CANDIDATES-R2.md`, `docs/KERNEL-SWAP.md`).
- **Research output:** landscape/science/candidates/prereg плана PoC; **не заявлять «Linux заменён»**; K1 PoC и загрузки — только после owner-решения о ресурсах/таргете.
- **Нельзя:** менять active root/GUI/историю/ключи/S13/intake; качать >5 ГБ; трогать старые части/бэкапы.

## EXT-004 — типографика/читаемость

- **Задача:** научно обосновать размеры/контраст/иерархию для чата, меню, заголовков, настроек; контекст — спецификация UI-TYPOGRAPHY-R1 в UI-репозитории (если доступна), D-98: title 20, section 16–17, body/chat 16, nav/button 14–15, meta 13, primary ≥14; line-height ~1.5; hit ≥36; масштаб 100/115/130/150%.
- **Research output:** HCI/типографика/доступность с источниками; candidates; A/B-план 1280/1536/960, long text, 200% resize; тест/скриншоты в temp-home — только после согласования с room-ui.
- **Нельзя:** активный GUI/root; менять UI-код параллельно T-140/T-152/T-160; заявлять «стало лучше» без A/B/скриншотов.

## EXT-005 — контракты частей

- **Задача:** R3-контракт для частей (входы/выходы/границы/доказательства/негативные контроли) и R4-мост; контекст — `docs/PLAN-AUTONOMY.md`, `docs/PARTS-VECDHT-R3-R4.md`, `parts/`, `docs/ROADMAP.md`, D-104.
- **Research output:** landscape (contract/refinement/assume-guarantee), science, candidates, prereg проверки контракта; проверить, что реально есть в parts (VecDHT; flowguard/lexspec/nomos могут отсутствовать в checkout).
- **Нельзя:** «восстановить» старые части без решения T-241; менять active root; выдавать за доказательство спецификацию/README.

## EXT-006 — верификация стен/мостов V2

- **Задача:** research-проект для V2: law/closure schema из flowguard+lexspec+nomos, TCB-леджер, single-control-point/noninterference/composition, policy_diff (3), Lean/Kani/Verus PoC, план L4/walls seL4.
- **Research output:** landscape/что доказано и где TCB, science/методы, candidates, prereg; не «100% без оговорок»; только условные теоремы и ограничения.
- **Нельзя:** менять sealed loopmod/accept, ослаблять гейты, трогать owner-гейты; PoC — после ревью.

## EXT-007 — авто-обновление AGENT-GUIDE

- **Задача:** спроектировать, как harness/agent обновляет инструкцию при изменениях (структура/ячейки/права/UI/код/релизы): триггеры, проверка фактов/ссылок, owner-gated утверждения, откат, защита от регрессий; после T-68/self-extension.
- **Research output:** landscape (docs-as-code, generated docs, drift detection), science, candidates, prereg для теста дрейфа; без реализации до решения.
- **Нельзя:** автоматически принимать owner-решения; менять AGENT-GUIDE без проверки; активные root/историю/ключи.

## Какой PR/issue прислать

1. **Research PR/issue** `[EXT-001][research]` — `00-task.md`, `01-market-open-source.md`, `02-science-established.md`, `03-first-principles.md`, `04-candidates.md`, `05-prereg.json` (план) в `research/external/<EXT-ID>/`.
2. После `ACCEPT` lead herness: тест **всех кандидатов, включая первый-принципный**; `06-test-report.md` + сырые артефакты; `05-prereg.json` зафиксирован **до** прогона.
3. Только после `PASS`: PR `[EXT-001][implementation]` — минимальный код + тесты + ссылки на свидетельства; DCO; лицензия; без запрещённых путей; `07-implementation.md`.

**Не присылайте:** код без research pack; PR без тестов; большие архивы; секреты; текст «доверьтесь»; ссылки на старые релизы как доказательство.

---

*Первая волна — research-only. Расширение списка и разрешение на реализацию — решение lead herness после проверки первых результатов.*
