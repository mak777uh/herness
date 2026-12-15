# STATUS — актуальное состояние herness

Ежедневная фактическая сводка (commit, CI, релизы). Идея, реализованное, план и ограничения — в [README.md](README.md). Историю решений см. также в `docs/` и релизах.

<!-- status-facts:begin -->
_Автообновление: 15.12.2026 (UTC). Факты — GitHub; фокус/известные проблемы — ниже, обновляются goal-review._

- **Runtime `main`:** `27e42aa` — docs: актуальная карта herness (идеи, реализованное, P0-P2, ограничения) + STATUS.md и ежедневный daily-status (D-82/task-52)
- **CI gates:** in_progress/— · [run](https://github.com/mak777uh/herness/actions/runs/49578920956)
- **Full bundle herness:** stable [v0.2.1](https://github.com/mak777uh/herness/releases/tag/v0.2.1) · rolling [daily](https://github.com/mak777uh/herness/releases/tag/daily)
- **UI herness-ui:** [v0.2.4](https://github.com/mak777uh/herness-ui/releases/tag/v0.2.4)
<!-- status-facts:end -->

## Фокус и известные проблемы

_Обновляется goal-review/lead; не автоматически._

- **Сейчас P0:** стабильность тёплого пути — после нескольких запросов подряд возможен UNKNOWN/старый journal (`BUG-015`, расследуется; воспроизводится на чистом temp); BUG-014 «шалом» — рестарт GUI во время прогона + отсутствие orphan-recovery, плюс старый warm; активный pending intake не удаляется; UI уже умеет «Повторить» и guard деплоя.
- **BUG-011** (`расскажи стих`): plain-text после tool/call теперь завершает run; G1-прогон с `b928249` дал PASS, story ×3 — PASS; ожидает финального G2/rough и v0.2.2.
- **Реальный tool-stream:** UI-трейс «Действия» готов и парсит `tool_call`/`tool_result`/`llm_start`; backend пока отдаёт базовый поток — задача после P0.
- **Защищённое ядро/восстановление (D-83, план):** `RECOVERY.md`; задача-58 (design) и 59 (реализация после P0, до self-extension/переезда внутрь): launcher/rescue/updater/owner-auth, safe mode, LKG/откат, watchdog, rescue-агент/CLI, owner break-glass; пока не реализовано.
- **Границы:** комната read-only (S13: read/list/search); write/shell не включены; внешних пользователей/заданий нет; K9/L4 не заявляются. README/STATUS обновляются не только вручную: STATUS и дата в README — ежедневным workflow, план/приоритеты — goal-review.
