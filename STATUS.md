# STATUS — актуальное состояние herness

Ежедневная фактическая сводка (commit, CI, релизы). Идея, реализованное, план и ограничения — в [README.md](README.md). Историю решений см. также в `docs/` и релизах.

<!-- status-facts:begin -->
_Автообновление: 16.12.2026 (UTC). Факты — GitHub; фокус/известные проблемы — ниже, обновляются goal-review._

- **Runtime `main`:** `cbe4e30` — D-92/T-130,T-132: T-130 self-spawn host PASS принят; T-132 CI path fix PASS; T-133/T-134 (runtime hook + UI queue) назначены агентам
- **CI gates:** in_progress/— · [run](https://github.com/mak777uh/herness/actions/runs/49821921909)
- **Full bundle herness:** stable [v0.2.1](https://github.com/mak777uh/herness/releases/tag/v0.2.1) · rolling [daily](https://github.com/mak777uh/herness/releases/tag/daily)
- **UI herness-ui:** [v0.2.6](https://github.com/mak777uh/herness/releases/tag/ui-v0.2.6)
<!-- status-facts:end -->

## Фокус и известные проблемы

_Обновляется goal-review/lead; не автоматически._

- **Сейчас:** root готов (16.12 08:00, `deep`/`fast` ok после T-119); активный GUI PID 15420 (сборка T-117 с safe-mode). Цель D-92 — **blocked** (WSL-авария 15–17 раундов), после восстановления WSL ждёт явного «продолжай».
- **Self-mod UI:** T-109…T-116 — декларативные модули (`herness.ui-module.v1`), панель «Модули», hot-reload, owner-gate, аудит, LKG enabled, digest; UI-тесты 111/111; активный GUI с ними. Без WASM/кода/сети; owner-auth — только primitive (T-118).
- **Recovery:** T-105…T-108 read-only rescue + LKG-образ/UI state; T-115 LKG enabled; T-117 safe-mode (PARTIAL; root/docs/deploy закрыты T-119); T-118 owner-auth setup/verify/status, к destructive не подключён. Rollback/restore/watchdog — открыты.
- **Проверки:** rough-10 `20261216-034648` — 9 PASS + #9 blocked 6.9 с; M1 `20261216-090017` — 3/3 PASS 4.7/5.1/3.8 с, M1 PARTIAL (цель ≤4 с); T-112/T-113 speed — PARTIAL; T37.3 live/TTFT — открыт.
- **Релизы:** runtime stable v0.2.1, UI stable v0.2.6; T-117/T-118/T-119 не публиковались; release gate skipped (нет свежего active/G1/rough для stable).
- **Границы:** комната read-only; write/shell не включены; ключи не печатаются; task-59/42/43/76 не закрыты; окончательный переезд не выполнен.
