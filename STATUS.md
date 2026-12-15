# STATUS — актуальное состояние herness

Ежедневная фактическая сводка (commit, CI, релизы). Идея, реализованное, план и ограничения — в [README.md](README.md). Историю решений см. также в `docs/` и релизах.

<!-- status-facts:begin -->
_Автообновление: 16.12.2026 (UTC). Факты — GitHub; фокус/известные проблемы — ниже, обновляются goal-review._

- **Runtime `main`:** `ece5d65` — D-83/T-105: read-only rescue CLI (`status`/`logs`/`last-error`/`export-diagnostics`/`list-lkg`), redaction секретов, destructive-команды отказывают
- **CI gates:** success (`49672277888`) · [run](https://github.com/mak777uh/herness/actions/runs/49672277888)
- **Full bundle herness:** stable [v0.2.1](https://github.com/mak777uh/herness/releases/tag/v0.2.1) · rolling [daily](https://github.com/mak777uh/herness/releases/tag/daily)
- **UI herness-ui:** [v0.2.6](https://github.com/mak777uh/herness-ui/releases/tag/v0.2.6)
<!-- status-facts:end -->

## Фокус и известные проблемы

_Обновляется goal-review/lead; не автоматически._

- **Сейчас P0/P1:** root пересобран 16.12 02:18 после правок docs/README; `--deep` — комната ok, `--fast` — cached ok. G1 temp `20261216-021102`: 3/3 PASS — `привеь` 4.8 с/1 вызов, `расскажи стих` 5.3 с/1, `Сколько строк…?` 13.8 с/4 (44); M1 остаётся PARTIAL из-за скорости >4 с. BUG-017/018 — fixed-verify, активная проверка владельческой истории/«привет» ещё не выполнялась; pending intake «шалом» не удалять. BUG-014 OPEN (orphan-recovery). rough-10 целиком после фиксов не перепрогонялся.
- **BUG-011** (`расскажи стих`): plain-текст после tool/call завершает прогон; G1/G2 подтверждают; ожидает финального rough/закрытия. **T37.3 live/TTFT** — открыт (M5).
- **D-83 recovery:** `docs/RECOVERY.md` + read-only срез `docs/RESCUE.md` / `bin/rescue.py` (T-105): статус, логи, last-error, экспорт диагностики, список LKG; destructive-команды намеренно отказывают. Полный task-59 (owner-auth, safe mode, LKG, watchdog, break-glass, rescue-агент, R1–R10) ещё не реализован; self-modification MVP (task-42/43/76) не включён.
- **D-84/D-85:** UI v0.2.6 — Continuous-лимиты и чистый интерфейс; N-A: точный live tok/s, реальный клик чипа, G3.
- **D-86:** README/docs в образе; после новых правок — rebuild/check. Последний rebuild: 16.12 02:18, `deep`/`fast` ok.
- **Границы:** комната read-only; write/shell не включены; внешних пользователей/заданий нет; K9/L4 не заявляются. README — стабильная карта; STATUS — ежедневные факты; README входит в образ, поэтому не обновляется ежедневно.

