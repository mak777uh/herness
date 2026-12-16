# SELF-SPAWN — owner-gated запрос сабагента главным (D-92/T-130)

**Статус:** протокол/хост-брокер + CLI + маркер-хук + **runtime/host hook T-133**
(`bin/self_spawn_hook.py` + gated-вызов в `accept-run.ps1`) готовы и покрыты тестами на
temp. **Runtime-tool внутри комнаты и UI-интеграция (опрос очереди/кнопка владельца) в
этом срезе НЕ подключены** — см. «Блокеры/границы». Это не end-to-end self-spawn в
активном GUI/root; активные state/root/GUI/история/ключи/S13/intake не менялись.

## Поток (без прямого write агентом)

```
главный агент/хост
  └─ request (CLI/маркер) ──► data/self-spawn/requests/<id>.json   (status=pending; state НЕ меняется)
owner (owner-auth: env HERNESS_OWNER_PASSPHRASE или getpass)
  └─ approve ──► host-брокер: проверяет лимиты/имя/родителя, атомарно пишет state.json
                  (+ state.json.lkg), добавляет subagent + default-сессию, audit
  └─ deny    ──► status=denied; state не меняется
```

`request` не требует owner-auth: это только заявка. `approve`/`deny` требуют
owner-auth (пароль не принимается аргументом). Агент не получает write в state:
в комнате у него нет такого инструмента; единственный путь — заявка в очередь,
state меняет только host-брокер после owner-approval.

## Команды

```powershell
python bin/self_spawn.py request --parent main --name "Мой сабагент" --ui-home <дом UI>
python bin/self_spawn.py list    --ui-home <дом UI> [--status pending]
python bin/self_spawn.py approve --request SP-... --ui-home <дом UI>
python bin/self_spawn.py deny    --request SP-... --ui-home <дом UI> [--reason owner_denied]
```

- `request` создаёт `data/self-spawn/requests/SP-<UTC>-<hex>.json` (`schema=
  herness.self-spawn-request.v1`, id, parent_id, name, requested_by, trace_id?, at,
  status=pending); **state.json и sessions не меняются**.
- `approve` (owner) проверяет owner-auth, повторно валидирует заявку/лимиты и
  создаёт сабагента: `cells += {id:"sub-<n>-<hex>", name, role:"subagent",
  parent:<main>, created_at}`; `sessions += {id:"<subid>-default", cell_id, title,
  created_at, updated_at, file:"chats/<subid>.jsonl", goal:null, archived:false}`;
  `active_sessions[subid]=sid`. **`active_cell` не меняется** — self-spawn не
  перехватывает фокус владельца. Перед заменой `state.json.lkg` сохраняет прежний
  state; запись через tmp+replace; ошибка записи → state/файлы не полу-создаются.
- `deny` (owner) помечает заявку denied; state не меняется.
- `list` — read-only (id/parent/name/requester/trace/status/created_id/reason).
- Каждая попытка пишет `data/self-spawn/audit.jsonl`: `action` (request/approve/deny),
  `request_id`, `parent_id`, `name`, `result` (ok/refused/error), `reason` (стабильный
  код), `created_id` только при успехе; **без пароля, промпта, state-содержимого**.

## Маркер из ответа главного

Хост/UI может выделить из текста главного маркер (до 2 за один ответ):

```
[[herness-spawn-subagent: name="Имя сабагента"]]
```

`core.self_spawn.request_from_markers(ui_home, parent_id, text, requester=...)` создаёт
**только pending-заявки** (через те же лимиты) и возвращает `{"markers","requests",
"refused"}`; state не меняется. Некорректное имя → `refused: ["invalid_name"]`, заявка
не создаётся.

## Runtime/host hook (T-133)

`bin/self_spawn_hook.py` читает **только финальный ответ главного** (`run/end` из
HSJ-журнала; `user_message.raw_answer`) и вызывает `request_from_markers`. Маркер в
`run/start`/`model/reply`/промпте игнорируется. Хук создаёт только pending-заявки
T-130 (лимиты/аудит), **не вызывает approve/deny, не пишет state и не создаёт
ячейку**; ошибки/мусорный журнал/злые маркеры → no-op/refused, хук не роняет прогон.

Встраивание в `core-rs/accept-run.ps1`: после `user_message.py` при `verdict=PASS`
вызывается `Invoke-SelfSpawnHook` **только если** `HERNESS_SELF_SPAWN_HOOK=1` и задан
`HERNESS_UI_HOME`; по умолчанию (активный root) хук выключен и state не трогается.
Включать только после run-free/решения владельца; deploy/rebuild не выполнялись.
`--journal`/`--text` CLI: `python bin/self_spawn_hook.py --journal <bin> --ui-home <дом> --parent main`.

## Лимиты и forbidden cases

| параметр | значение |
|---|---|
| имя | 1..64; буквы/цифры (латиница/кириллица), пробел, `_ . -`; без `/`, `\`, переводов строк, `.`/`..`; дубль имени у того же parent (casefold) запрещён |
| parent | только существующая главная (`role=lead|main` или id=`main`); сабагент/неизвестный → отказ |
| сабагентов у одного parent | ≤ 8 |
| всего сабагентов | ≤ 16 |
| pending-заявок у parent | ≤ 4 |
| size очереди | ≤ 64 request-файлов |
| попытка approve/deny | owner-auth обязателен; без/неверный → отказ, state/заявка не меняются |
| повторный approve | `not_pending`; второй сабагент не создаётся |
| нет/битый state.json | `no_state`/`state_invalid`; заявка/state не создаются |

Ошибка/отказ не создаёт ячейку: state байт-в-байт не меняется, pending-заявка
остаётся pending (или не создаётся вовсе). Успешный approve создаёт ровно одного
subagent + одну сессию; остальные cells/sessions/active_cell/history не меняются.

## Тесты

`tests/self_spawn_cases.py` (32 проверки) запускается из `tests/test_contracts.py`
(T-130): request без изменения state; approve без/с неверным owner-auth (state и
заявка целы); успешный approve (subagent/session/LKG/audit/active_cell); повторный
approve; deny; невалидные имена; неверный parent; дубль имени; лимиты 8/4; нет/битый
state; CLI request/approve/error; пароль не в stdout/stderr/audit; маркер → только
pending; плохой маркер отвергнут. Все тесты используют temp `ui_home`; активный
state не читается/не пишется.

## Блокеры/границы (честно)

1. **Runtime-tool в комнате не добавлен**: у модели сейчас только `search/list/read`;
   чтобы главный агент сам вызвал request/маркер в живом прогоне, нужен tool в
   `hs-core`/политике/реестре и **пересборка образа комнаты и рестарт active QEMU**
   (сейчас active QEMU держит `acc.img`; root-пересборка/деплой не выполнялись —
   это отдельный блокер, не скрыт). Host-хук готов и gated-вызов в accept-run есть,
   но в активном root он выключен (`HERNESS_SELF_SPAWN_HOOK` не задан), а UI его не
   вызывает; живого прогона с маркером не было.
2. **UI-интеграция не подключена**: активный GUI не опрашивает
   `data/self-spawn/requests` и не вызывает `approve_spawn`; host-брокер — отдельный
   процесс/CLI. Запись `state.json` из host-брокера в **активный** UI-home может
   гоняться с работающим GUI (in-memory state) — не запускать approve на активном
   UI-home, пока UI не интегрирован; использовать temp/остановленный UI. Для
   полноценного owner-подтверждения в UI нужен endpoint/кнопка + reload state
   (UI-репозиторий, отдельный срез); end-to-end self-spawn в активном GUI **не
   заявляется**.
3. Нет UI-панели заявок/архивации/revoke для self-spawn (архив — существующий D-103,
   не входит); нет автоматического удаления/сроков жизни; лимиты — константы кода.
4. Owner-auth — локальный PBKDF2-примитив (как в slice 1); audit — JSONL без
   подписи/цепочки (не HSJ-доказательство).
5. Этот срез не реализует «сабагент = отдельный агент/процесс/комната»: создаётся
   ячейка/сессия в UI-модели (как `Store::create_subagent_for`), без отдельного
   runtime; активные агенты/ячейки не создавались.
