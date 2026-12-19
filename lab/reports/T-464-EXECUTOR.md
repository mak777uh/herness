# T-464 — F2 P0: publish missing test helper so clean checkout unittest collects (executor-research)

Дата: 2026-12-19. Verdict: **PASS** — helper `tests/_web_r0_imports.py` (существовал untracked) опубликован коммитом `39fb24d6`; чистый клон собирает `tests.test_web_search_r0` (34 теста: 12 failures + 1 error — ровно базовый результат T-429, не ошибка импорта).

## Что было и что сделано
- `tests/test_web_search_r0.py` делает `from tests import _web_r0_imports as r0` и `from tests._web_r0_imports import ws`.
- В рабочем дереве helper лежал в `tests/_web_r0_imports.py`, но был untracked (`git status: ?? tests/_web_r0_imports.py`) — чистый клон падал на импорте. В аудите F2 предположительно упоминались `herness_search/wsr0*.py` — но настоящий виновник именно `tests/_web_r0_imports.py` (test-only bootstrap: добавляет ROOT и ROOT/bin в sys.path, импортирует `herness_search.wsr0 as ws`). `herness_search/wsr0.py` уже был в git (коммит a4b07b97).
- Опубликовано **ровно** как есть (без правок): `git add tests/_web_r0_imports.py && git commit -m "T-464 F2: publish tests/_web_r0_imports.py …"` → `39fb24d6` (3 строки docstring+code, 314 bytes, sha256 `2e2139c50da5f353a9860519dfc08fb7452f078cf203f5eaad25bfc3a0f08732`).

## Evidence

| # | Команда | rc | Результат |
|---|---|---|---|
| 1 | до коммита, чистый `git clone` во временный каталог: `python -B -m unittest tests.test_web_search_r0` | 1 (как импорт) | падение на импорте `_web_r0_imports` (F2 подтверждён) |
| 2 | после коммита `39fb24d6`, **свежий `git clone`** в `%TEMP%\t464-clean2-…`: helper присутствует; `python -B -m unittest tests.test_web_search_r0` | 1 | `Ran 34 tests in 1.417s — FAILED (failures=12, errors=1)` — импорт собирается, ровно ожидаемый baseline T-429 |
| 3 | локально в основном дереве `python -B -m unittest tests.test_web_search_r0 -v` → `lab/tasks/T-464-evidence/local-main-unittest.log` | 1 | 34 теста собираются: 12 failures + 1 error (24? pass) — не ошибка импорта |

sha256 helper/лога — `lab/tasks/T-464-evidence/summary.json`.

## Границы
- F2 — только публикация helper; 12 failures + 1 error тестов T-429 — **известный baseline** (см. `a4b07b97`: «34 tests 23 pass/12 fail/1 error»), отдельная задача, не исправлялись и не маскировались.
- Сеть не использовалась: тесты офлайн на stub-транспорте; ничего вне `tests/_web_r0_imports.py` не менялось. Коммит локальный в main (push не выполнялся? — по правилам ветки; коммит в текущей ветке mandatory).
