# T-354 / D-139 follow-up — убраны in-app голосовые affordances в комментариях

**Статус:** fix реализован и проверен тестами/скриншотами; board T-354 оставлен `claimed` для **lead live check**. `ui_impact=yes`; UI-изменение видимое (модалка комментариев упрощена). Новых прав/сети/STT/агентов/аудио нет; backend-схема и старые комментарии сохранены.

## Изменение

UI-репозиторий `C:\111\herness-ui-rs`, локальный commit **`691df88e97817a4b50d09d1968b59ac5fa98de50`** (ветка `master`):

- src/app.rs: удалены состояние `comments_voice`, env-hook `HERNESS_UI_COMMENTS_VOICE`, чекбокс «Голосовая диктовка в поле (source=voice)», подсказка `Win+H — системная диктовка…`, чип источника `текст`/`🎙 голос` в ленте и суффикс source в notice «Комментарий сохранён». Модалка оставляет обычное многострочное поле `Напишите комментарий…`, `Отправить`/`Ctrl+Enter`/`Esc`, policy hint, ленту author+UTC+text и notice.
- src/taskcomments.rs: doc-комментарий уточнён (внешняя диктовка Hex просто печатает в поле); добавлен тест legacy `source="voice"` совместимости. `CommentSource::{Typed,Voice}` и строгая схема `herness.taskcomments.r1` не менялись; `source=voice` остаётся валидным/читаемым, UI append всегда пишет `typed`.
- `docs/TASK-COMMENTS-R1.md`: статус, source-правило, UX-описание и новый раздел T-354 обновлены; исходный T-350 report оставлен историческим.
- UI-remote `https://github.com/mak777uh/herness-ui.git` архивирован/read-only; `git push origin master` → HTTP 403. Коммит остаётся локальным (как и предыдущие UI-коммиты); патч сохранён в `lab/tasks/T-354-evidence/ui-diff.patch`.

## Совместимость и поведение

- Старые комментарии с `source=voice` загружаются и отображаются как обычные комментарии (author, UTC, text) без голосового чипа; их поля не переписываются.
- Новый комментарий из UI всегда получает `source=typed`, даже если старый automation env `HERNESS_UI_COMMENTS_VOICE=1` ещё выставлен (hook удалён).
- Append-only, atomic write, unknown-task error, external reload notice и draft preservation не менялись.
- Никаких STT/audio/network/Win+H/новых инструментов/агентов; QF-hold T-317/T-318 сохранён.

## Тесты и evidence

- `cargo test --release` (UI repo; TEMP override на `C:\111\herness-lab\tmp\t354-temp`) → **177 lib passed + 17 bin passed; 0 failed**. В лог: новый `app::t354_comment_modal_tests::t354_comment_modal_has_no_voice_affordances` (source-scan slice модалки: запрещены `comments_voice`, `COMMENTS_VOICE`, «Голосовая диктовка», `Win+H`, `🎙 голос`; присутствуют обычное поле/кнопки) и `taskcomments::tests::legacy_voice_comments_remain_readable_after_ui_cleanup`. Лог `lab/tasks/T-354-evidence/cargo-test-release.log`.
- `cargo build --release` → release exe sha256 `696855d976ed394b73d13b34266b350b8bbfb61a010f26d6d6bab828bd87ddfa`; capture manifest фиксирует UI worktree head `691df88e…`. Лог `cargo-build-release.log`.
- **UI append proof:** `lab/tasks/T-354-evidence/verify_typed_append.py` → `typed-append-proof.json`: UI exit 0; old 3 comments preserved exactly; legacy `source=voice` preserved; +1 owner comment `source=typed`; rev 3→4; old `HERNESS_UI_COMMENTS_VOICE=1` был выставлен, но проигнорирован.
- **Screens (after):** `lab/tasks/T-354-evidence/screens/` — `comments-thread-1280x720.png`, `comments-thread-narrow-900x700.png`, `comments-draft-1280x720.png`, `comments-sent-1280x720.png`, `comments-empty-1280x720.png`; manifest `capture-manifest.json` (5/5, exit 0). В модалке нет чекбокса/подсказки/чипа; лента сохраняет старые комментарии; после отправки notice «Комментарий сохранён · владелец» без source-суффикса, счётчик 3→4.
- **Before (T-350 historical):** `lab/tasks/T-350-evidence/screens/comments-thread-1280x720.png` (был чекбокс `Голосовая диктовка…`, `Win+H` hint, source chip) и `comments-voice-draft-1280x720.png`. После — указанные T-354 screens.
- Docs/pointers: `docs/TASK-COMMENTS-R1.md` обновлён; `cargo test` и capture 5/5; UI-remote push невозможен (архивирован), это не тест-фейл.

## Границы / остаётся lead

- Lead live CUA click-through/визуальная приёмка модалки на живом окне — за lead (в этом срезе автоматические screenshots + unit + UI append proof; ручной live не заявляю).
- Это только удаление голосового UI; модалка, комментарии и backend-контракт не расширялись. Старые T-350 voice-скриншоты/отчёты не переписаны.
