# TASK-PROTOCOL — задача, вердикт и свидетельство (D-101)

**Это контракт, который проверяет код.** Он не заменяет `CLAIMS.md`, `lab/registry.json`
и `accept`; он делает обязательным то, что раньше жило в договорённости и прозе:
**задача из общего списка закрывается только вердиктом с артефактом и границей.**

Заимствовано у Morphogenesis (`AGENTS.md`, `PROTOCOL.md`, `AUTONOMY.md`,
`WORK-LOOPS.md` (Morphogenesis)), но адаптировано к herness: здесь не только эксперименты,
поэтому вердикт описывает приёмку, а не только научную гипотезу. Код:
`core/task_protocol.py`; CLI: `bin/task_protocol.py`; доска: `lab/tasks/board.json`;
тесты: `tests/test_contracts.py`.

## 1. Задача

У каждой задачи в `lab/tasks/board.json` есть:

- `id` (`T-NNN`), `title`, `kind` (`research|experiment|build|fix|review|decision`);
- `goal` — на какой пункт GOAL/директивы/дороги она работает;
- `acceptance` — проверяемый критерий **до** работы, а не пересказ после;
- `impact` 1–5, `cost` S/M/L, `tie`; `status` (`open|claimed|running|review|done|blocked`);
- `owner`, `claimed_at`, `finished_at`, `prereg`, `controls`;
- `verdict`, `evidence[]`, `limitations`, `reason`, `question`, `blocked_by`.

Статусы: `open → claimed → running → review → done`; `blocked` — с вопросом;
заблокированная задача не закрывается. `next` выбирает **кодом** следующую
готовую задачу: impact ↓, стоимость S<M<L, tie ↓, id; `blocked_by` не выполнен —
задача не готова. Один владелец; `claim` из `open`; `finish` — только владельцем.

## 2. Закрытый словарь вердиктов (не два)

| вердикт | что значит | что обязательно |
|---|---|---|
| `PASS` | критерий приёмки выполнен | evidence, limitations; успешная команда/тест/CI с rc=0 или файл/отчёт с sha256 |
| `FAIL` | критерий проверен и не выполнен | evidence, limitations |
| `PARTIAL` | выполнена часть критерия | evidence, limitations, reason |
| `VOID` | измерение/инструмент недействительны: сломан контроль, плечи неразличимы, контроль не может упасть | evidence, limitations, reason |
| `N-A` | носителя вопроса нет: событие недостижимо, окно нестационарно, предикат константен | evidence, limitations, reason |
| `UNKNOWN` | не определено | **не закрывает задачу**; остаётся `open`/`blocked` с вопросом |

Соответствие Morphogenesis: `passed→PASS`, `failed→FAIL`,
`void` и `insensitive by construction→VOID` (различие — в `reason`),
`not applicable→N-A`. `PARTIAL` — приёмочное «сделано не всё»; `UNKNOWN` —
не результат, а незакрытый вопрос. **N/A ≠ PASS; VOID ≠ FAIL.**

## 3. Что запрещено кодом

- `done` без `verdict`, `evidence`, `limitations` — отказ.
- `PASS` без успешной команды/теста/CI (`rc=0`) или файла/отчёта с sha256 — отказ.
- `VOID`, `N-A`, `PARTIAL` без `reason` — отказ.
- `UNKNOWN` в `done` — отказ.
- `experiment` без `prereg` до работы и без `controls.fires/silent/specific` при закрытии — отказ.
- `command`/`test`/`ci` evidence без `rc` — отказ.
- `blocked` без `question` — отказ.
- дубль id, активная задача без владельца, чужой `finish` — отказ.

## 4. Принципы Morphogenesis, которые мы взяли

1. **«Это то, что проверяет машина»**: правило без проверки — не правило; правила выше
   реализованы в `core/task_protocol.py` и тестах.
2. **Вердикт из пяти исходов, не из двух**: проваленный контроль — `VOID`, а не `FAIL`;
   «нечего измерять» — `N-A`, а не `VOID`.
3. **Вердикт из артефакта; проза отдельно; при расхождении побеждает артефакт.**
4. **Прогон без записи не был прогоном**: evidence — команда/файл/CI/отчёт с rc/hash.
5. **Каждый отчёт содержит «что это не доказывает»**: `limitations` обязательны.
6. **Контроль, который не может провалиться, — лозунг**: `experiment` требует
   `fires` / `silent` / `specific`.
7. **Пре-регистрация до прогона**: порог/критерий нельзя придумать после.
8. **Вопросы копятся, а не теряются**: `blocked` требует самодостаточный `question`;
   очередь `questions.jsonl` хранит открытые и отвеченные вопросы, ответ меняет статус,
   но не удаляет запись (T-103).
9. **Не заполнять пробел правдоподобным числом**: `UNKNOWN` не закрывает задачу.
10. **Регулярная запись и коммит**: артефакт/коммит — часть результата; сообщение
    описывает изменение, а не «сделано».

## 5. Чего здесь пока нет (граница)

- **T-102: активная lab-очередь перенесена как blocked-триаж.** 53 активных legacy-пункта
  (`pending`, `in_progress`, `owner_gated`) получили `T-201+` и статус `blocked` с вопросом
  «подтвердить актуальность, владельца и критерий приёмки»; 44 completed не импортированы и
  не получили вердикт задним числом. Legacy `queue.json` не переписан; sha256 и маппинг —
  в `lab/tasks/legacy-map.json`. Это решение D-101/T-102: старые пункты не должны попадать в
  автономный выбор, пока владелец/агент не сформулирует критерий. Вопросы-очередь T-103.
- **Нет отдельного ревьюера/независимого подтверждения**: `finish` проверяет
  владельца, но не «вторые глаза»; owner-gated задачи всё равно требуют владельца.
- **Нет автоматического запуска команд**: evidence проверяется структурно; CLI
  не исполняет команды и не хеширует файлы. Это следующий срез.
- **T-104: раннер цикла есть, но исполнитель внешний и автономного демона нет.**
  `bin/task_loop.py` сам берёт `next`, делает `claim`, вызывает переданную команду,
  пишет `attempt`/`finish`/`block`, соблюдает бюджеты и stuck-guard, останавливается
  на вопросе и не отвечает за владельца. Встроенной LLM/агента и планировщика в нём
  нет; без `--executor` он не работает. Lock обязателен; активные задачи блокируют
  новый запуск. Это контроллер, а не «агент, который всё делает сам».
- **Stuck-guard** ловит только 3 последних одинаковых исхода с одинаковым `measure`;
  семантический застой, разные метрики и ошибки постановки он не видит. `WORKLIST.md`
  и `AGENT_STATE.md` — видимость, а не разрешение на действие.
- **T-103: вопросы не теряются, но ответы не проверяются на полноту**: `answer` пишет
  ответ и автора; `unblock` требует закрыть открытые вопросы, но не проверяет,
  достаточен ли ответ. Owner-gated вопросы всё равно требуют владельца.
- **Нет codegen-карты агента (D-100)** здесь; есть только генерация `WORKLIST.md` /
  `AGENT_STATE.md` из доски, вопросов, попыток и stuck-записей.
- **Не доказывает истину**: PASS может быть ошибочным при плохом `acceptance` или
  слабом evidence; контракт ловит отсутствие отчёта/вердикта, а не подмену мира.
  Независимая проверка, негативные контроли и claim-контракт (`core/contracts.py`)
  остаются обязательными.

## 6. Команды

```bash
python bin/task_protocol.py validate lab/tasks/board.json
python bin/task_protocol.py next lab/tasks/board.json
python bin/task_protocol.py claim lab/tasks/board.json T-102 --owner herness-dev
# result.json: {"verdict":"PASS","evidence":[{"kind":"command","ref":"python tests/test_contracts.py","rc":0}],
#               "limitations":"..."}
python bin/task_protocol.py finish lab/tasks/board.json T-102 --owner herness-dev --result result.json
```

`finish` — единственный способ перевести задачу в `done`; `validate` — гейт перед
коммитом/CI; `next` можно вызывать агенту в начале раунда.

## 7. Вопросы, попытки и видимость (T-102/T-103)

**Legacy.** `import-legacy` импортирует активные пункты старой очереди как `blocked`
(триаж); completed не импортируются и не получают вердикт задним числом. Legacy-файл
не меняется; `legacy-map.json` хранит sha256 и маппинг. Blocked-пункт не берётся
`next`, пока вопрос не закрыт и задача не возвращена в `open`.

**Вопросы.** `lab/tasks/questions.jsonl` — очередь вопросов; запись содержит `id`,
`task_id`, `question`, `owner`, `status`, `answer`, автора и время. `answer` меняет
`open → answered`, запись не удаляется. `questions --sync` добавляет вопросы для
blocked-задач, у которых их ещё нет в очереди. `unblock` возвращает задачу в `open`
только если открытых вопросов по ней нет.

**Попытки и stuck-guard.** `attempt` пишет `attempts.jsonl`: `task_id`, `owner`,
`outcome`, `measure`, `note`. Если три последних попытки имеют одинаковый исход
(`FAIL|UNKNOWN|ABORTED`) и одинаковое `measure` (включая отсутствие числа), задача
автоматически переводится в `blocked`, создаётся вопрос, в `stuck.jsonl` пишется
разбор, CLI возвращает **rc=3**. `next` такую задачу не берёт. Это сигнал остановки
цикла, а не доказательство причины.

**Видимость.** `worklist --write` детерминированно генерирует
`lab/tasks/WORKLIST.md` и `lab/tasks/AGENT_STATE.md` из доски, вопросов, попыток и
stuck-записей; `--check` — гейт против ручного дрейфа. Это витрина состояния, а не
автономный планировщик.

```bash
python bin/task_protocol.py questions lab/tasks/board.json --sync
python bin/task_protocol.py answer lab/tasks/board.json --question Q-0001 --owner owner --answer "..."
python bin/task_protocol.py attempt lab/tasks/board.json T-201 --owner lead --outcome FAIL --measure 0
python bin/task_protocol.py unblock lab/tasks/board.json T-201 --owner owner
python bin/task_protocol.py worklist lab/tasks/board.json --write
python bin/task_protocol.py worklist lab/tasks/board.json --check
```

## 8. Автономный цикл (T-104)

`bin/task_loop.py` — ограниченный контроллер: `next → claim → executor →
attempt/finish/block → видимость`. Он не содержит модели и не запускает работу сам:
исполнитель передаётся командой `--executor`. Команда получает задачу в
`HERNESS_TASK_JSON` / `HERNESS_TASK_ID` и пишет JSON в `HERNESS_RESULT_JSON` (или
stdout):

- `{"verdict":"PASS","evidence":[...],"limitations":"..."}` → `finish`;
- `{"action":"attempt","outcome":"FAIL","measure":"0","note":"..."}` → `attempt`;
- `{"action":"block","question":"..."}` → `block` и остановка.

`--max-tasks` (1..20) и `--max-attempts` (1..10) — явные бюджеты; `--lock` обязателен
(single-flight). При занятом lock, уже активной задаче, вопросе, исчерпанном бюджете
или stuck-сигнале цикл останавливается и возвращает причину. Вопросы не
автоотвечаются; `owner-gated`/правила не обходятся. Раннер обновляет `WORKLIST.md` и
`AGENT_STATE.md` после цикла. Это **не** демон и не новая модель: планировщик/агент
вызывается владельцем; без него «автономность» ограничена одним ограниченным
раундом.

```bash
python bin/task_loop.py lab/tasks/board.json --owner lead \
  --lock C:\111\herness-lab\ops\harness.lock --max-tasks 1 --max-attempts 3 \
  --executor python my_agent.py
```

