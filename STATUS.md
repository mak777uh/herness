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

- **Сейчас P0/P1:** полный прогон базового пути и оптимальности после фиксов BUG-015 (транзиентный `build_room --check`) и BUG-016 (транспортный обрыв моста; rough #9 — blocked 8.8 с без reset) — rough-10 целиком ещё не перезапускался. Далее: настоящий live-поток/T37.3, затем официальный UI-smoke по согласованию. Pending intake «шалом» не удаляется; активный root обновляется после docs-коммитов.
- **BUG-011** (`расскажи стих`): plain-текст после tool/call завершает прогон; G1/G2 подтверждают; ожидает финального rough/закрытия.
- **D-83 recovery:** `docs/RECOVERY.md` — защищённое ядро, safe mode, последняя рабочая версия, watchdog, owner break-glass, минимальный rescue-агент; задача-58 (design) / 59 (реализация после P0, до self-extension и переезда владельца внутрь); пока не реализовано.
- **D-84/D-85:** Continuous-лимиты (слайдер+число, команда, агентская директива) и чистый интерфейс (шапка без модели/Alibaba/effort, чип модели у композера, датчики токенов/скорости в композере) — UI v0.2.6, 87/87, CI/release success, деплой PID 30520; N-A: точный live tok/s, реальный клик чипа, G3.
- **D-86:** README переписан и получил формат (`docs/README-FORMAT.md`), релизные примечания — `docs/RELEASE-FORMAT.md`; About/топики и release notes v0.2.1/UI v0.2.6 обновлены; README/docs уже в active root (cb1b984; deep ok 20:12); после новых правок README/docs нужна пересборка acc.img/root.
- **Границы:** комната read-only; write/shell не включены; внешних пользователей/заданий нет; K9/L4 не заявляются. README — стабильная карта; STATUS — ежедневные факты; README входит в образ, поэтому не обновляется ежедневно.

