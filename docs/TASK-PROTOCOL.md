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
   отвеченный вопрос не удаляется (очередь вопросов — следующий срез, T-103).
9. **Не заполнять пробел правдоподобным числом**: `UNKNOWN` не закрывает задачу.
10. **Регулярная запись и коммит**: артефакт/коммит — часть результата; сообщение
    описывает изменение, а не «сделано».

## 5. Чего здесь пока нет (граница)

- **Активная 87-пунктовая lab-очередь не перенесена**; `lab/tasks/board.json` —
  отдельная доска для нового протокола. Перенос — задача T-102, только по решению
  владельца; старые completed-задачи не переписываются задним числом.
- **Нет отдельного ревьюера/независимого подтверждения**: `finish` проверяет
  владельца, но не «вторые глаза»; owner-gated задачи всё равно требуют владельца.
- **Нет автоматического запуска команд**: evidence проверяется структурно; CLI
  не исполняет команды и не хеширует файлы. Это следующий срез.
- **Нет автоматического stuck-guard**: три одинаковых провала — сигнал из
  `WORK-LOOPS.md` (Morphogenesis)/LESSONS; пока это дисциплина, а не код (T-103).
- **Нет codegen-карты/AGENT_STATE** здесь; это D-100/task-87 и следующий срез.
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

