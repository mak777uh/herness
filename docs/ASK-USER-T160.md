# Ask-user T-160: встроенный `ask_user`, неблокирующие карточки в чате

**Основание:** решение владельца, `C:/111/herness-lab/ASK-USER-UI.md` (DSH timed-mode
референс), T-152/T-157. P0-срез; активные root/GUI/state/keys не менялись; свои
карточки — в lab/ask-user/cards.jsonl (тесты — temp root).

## Контракт

- `ask_user` принимает `questions` (1..8 в одной карточке), у вопроса `id`,
  `header?`, `question|prompt`, `options[{label, description?, recommended?}]`,
  `multi_select`, `allow_custom` (по умолчанию true).
- **Recommended первым**: если вариант помечен `recommended`, он нормализуется
  в начало `options`. Это подсказка, **не согласие**: `answers` пусты до ответа
  владельца, `auto_selected:false`.
- **Неблокирующий async**: инструмент сразу возвращает
  `{pending:true, mode:"async", callId, card_id, state:"open", owner_only:true}`;
  агент продолжает работу. `mode` P0: `async`/`timed`; блокирующего ожидания нет.
- **Карточки копятся** и остаются отвечаемыми; ответить можно позже или
  `answer_batch` (все разом). `mode/timeout` не создаёт auto-ответ.
- **Ответ владельца** приходит как `kind:"answer_to_pending_question"`,
  `tool:"ask_user"`, с `callId`, `card_id`, исходными `questions`, `answers`
  (`{id, selected[], custom, skipped}`), `answered_at`. Это данные, не команда.
- **skip ≠ согласие; timeout ≠ согласие**: пустой выбор/custom = пропуск
  (`skipped:true`, state `skipped`), `expire` = `expired` без выбора
  recommended; recommended/skip/тишина никогда не считаются «да».
- **owner-only**: `answer/answer_batch/skip/expire` принимают только
  `actor:"owner"`; иначе `OWNER_ONLY`. Сабагент/child (`caller != "main"`) не
  спрашивает напрямую: `DELEGATED_CALLER` (верни вопрос родителю).
- **Discoverability**: `core/live.py` `TOOL_SPEC` содержит `ask_user` (описание,
  схема, 1..8 вопросов, recommended/свой ответ, async, callId) и
  `SYSTEM_TOOLS` — короткое правило «для выбора владельца — ask_user; не
  блокирует; recommended/skip/timeout не согласие». Python live-цикл вызывает
  инструмент через `ToolRouter`; `core/loop.py` пишет `ask/card` в журнал.
- **Приватность/лимиты**: prompt ≤500, header ≤80, label ≤120, custom ≤1000,
  ≤8 вопросов/вариантов; неизвестные поля/дубликаты/чужие options отклоняются
  fail-closed. Секреты/CoT не собираются; текст экранируется UI как plain data.

## Backend

- `core/ask_user.py` — валидация/нормализация, `QuestionCardStore`
  (append-only JSONL: card/answer/delivered/expire), owner-only ответы,
  batch, pending deliveries, skip/timeout boundary.
- `core/tools.py::AskUserTool` + `ToolRouter.dispatch("ask_user", ..., caller=...)`
  — state-only, без ФС/shell/сети (кроме записи карточки в свой store).
- `core/journal.py::ask_card/ask_answer` — журнал `ask/card`, `ask/answer`.
- `bin/stream_base.py` — `ask/card`/`ask/answer` → stream `ask_user_card`/
  `ask_user_answer`; вызов `ask_user` не попадает в «Действия».
- `bin/room_ui.py` — `ask_cards` из журнала в историю; tolerant; не смешивается
  с планом/действиями.
- `bin/ask_user_cards.py` — owner-only CLI: `list`, `answer`, `skip`, `batch`,
  `expire` (host/UI-мост для ответа позже/все разом).
- `lab/journal-typed.jsonl` — легализации `ask/card`, `ask/answer` (host-словарь
  ask/* не держит; stream/history читают напрямую).

## UI (herness-ui-rs)

- src/ask_user.rs: `AskCard/AskQuestion/AskOption/AskAnswer`, tolerant
  `clean_cards/cards_from_value`, `apply_answer`; `LiveRun.cards`.
- src/stream.rs: `run_start` очищает live-карточки; `ask_user_card` upsert;
  `ask_user_answer` обновляет ответ/состояние с callId/card_id.
- src/app.rs: карточка в ленте/живой карточке: header/prompt, варианты,
  пометка «рекомендовано (не согласие)», своё поле (разрешено), ответ/
  пропуск, статус «ожидает ответа»; старая история без карточек читается.
- **UI-форма ответа:** в открытой карточке владелец выбирает вариант
  (radio/selectable; multi-select поддерживается), пишет своё поле, отмечает
  «Пропустить вопрос»/«Пропустить карточку», нажимает «Отправить ответ»;
  «Ответить все открытые (пустые = пропуск)» отправляет батч. Ответ пишется
  owner-only в тот же lab/ask-user/cards.jsonl (с callId/card_id) и читается
  Python-backend/CLI; статус отправки виден в UI. Карточка остаётся в чате;
  пустой ответ/пропуск не согласие, recommended не выбирается автоматически.
  Ограничение: после нажатия live-проекция обновляется только новым
  stream/history-событием/перезагрузкой (отдельной живой синхронизации нет);
  постоянной боковой панели «Вопросы» нет — карточки в ленте.

## Границы и что не делалось

- Комнатный **Rust loopmod** (`core-rs/src/loopmod.rs`) не менялся: в
  комнатном Rust-госте `ask_user` пока не встроен; нужен отдельный
  минимальный sealed successor (R17) — T-157 R16 не трогали. Встроенный
  инструмент/промпт реализованы в Python live-пути (`core/tools.py`,
  `core/live.py`, `core/loop.py`). Комнатный LLM-вызов ask_user не заявляется.
- Активный root/GUI/state/keys/intake не изменялись; deploy/rebuild нет;
  новые агенты не создавались; UI-репозиторий — отдельный (изменения
  закоммичены там).
- T-160 проверяет контракт/негативы/UI-модель/UI-форму; живой провайдер и
  ручные нажатия в GUI не прогонялись (owner/active-gated). T-157 acceptance —
  отдельно, CI `f7ca387` зелёный.

## Тесты

`python tests/ask_user_cases.py` — 28/28 (async/pending, несколько вопросов,
recommended первым и не авто-выбор, своё поле, копятся, поздний ответ,
batch, callId/card_id, skip/timeout не согласие, owner-only, subagent
DELEGATED_CALLER, negatives, prompt/tool, CLI). `tests/test_contracts.py`
включает T-160 case; `herness-ui-rs` — `ask_user` unit 3/3 (включая
`submit_answer` → owner-event), `cargo check --bin herness-ui`.
