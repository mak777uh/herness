# STATUS — актуальное состояние herness

> **Исторический снимок 17.12.2026 09:18 MSK, не текущая очередь (18.12.2026).** Актуальная цель, QF-результат T-317 (NO-GO/BLOCKED, QO остановлен) и план — в [docs/HERNESS-OPTIMAL-PLAN-2026-12-18.md](docs/HERNESS-OPTIMAL-PLAN-2026-12-18.md). Старые числа/фокус ниже не считать текущей готовностью.

Ежедневная фактическая сводка (commit, CI, релизы). Идея, реализованное, план и ограничения — в [README.md](README.md). Историю решений см. также в `docs/` и релизах.

<!-- status-facts:begin -->
_Автообновление: 26.12.2026 (UTC). Факты — GitHub; фокус/известные проблемы — ниже, обновляются goal-review._

- **Runtime `main`:** `86f7539` — feat: universal computer-control for agents (MCP + facade + backends + audit brief)
- **CI gates:** completed/failure · [run](https://github.com/mak777uh/herness/actions/runs/51924907280)
- **Full bundle herness:** stable [v0.2.2](https://github.com/mak777uh/herness/releases/tag/v0.2.2) · rolling [daily](https://github.com/mak777uh/herness/releases/tag/daily)
- **UI herness-ui:** stable [ui-v0.2.7](https://github.com/mak777uh/herness/releases/tag/ui-v0.2.7) · rolling [ui-daily](https://github.com/mak777uh/herness/releases/tag/ui-daily)
<!-- status-facts:end -->

## Фокус и известные проблемы

_Обновляется goal-review/lead; не автоматически. Снимок 17.12.2026, 09:18 МСК._

- **Состояние:** HEAD `6c71f22b` (T-272), gates CI success; root/lead OK; active GUI 31092. **M1 PARTIAL/NOT MET**, M2 PASS; G2 E-0195 открыт; stable full bundle не публиковался (v0.2.1 / ui-v0.2.6).
- **Скорость:** свежий E2E `20261217-080039`: 3/3 PASS, strict count 44, `привеь` 6.0с, `стих` 5.9с, count 7.1с, calls 1/1/1. E-0209: mock 4/4 ≤4с, real 4/4 >4с; provider median 78→2326мс (+2248), host_total +486.5мс → provider/rounds-bound. E-0210 low reasoning_effort: n=4/arm, all PASS/calls1, но provider 3420→3842мс, total 6891.5→7875.5мс, paired lower 1/4, ratio 1.123 → NO PILOT SIGNAL, low effort отклонён, default не менялся. Новых микроправок без prereg не делать.
- **Аудит 17.12:** T-254 send outcomes/без повтора; T-255 BUG-022 human message; T-257 canonical citation path; T-260 UI stream; T-262 full read digest; T-264 strict-only-number (OPT-024); T-265 null/duplicate; T-266 B1 slots opt-in; T-267 finalization split; T-269/271 experiments; T-272 release family/CI SHA — PASS, CI green. BUG-014 OPEN; task-59 recovery не реализован; E-0208 real held-out не измерен.
- **Пилот:** EXTERNAL-USE-1 protocol draft (lab/reports, вне repo) — нужны 12 реальных вопросов владельца (6 dev / 6 holdout); impact не измерен (NC-011). G1/rough-10/active после audit-блока не перезапускались; stable release gate skipped.
- **Границы:** write/shell/seal/netprobe отключены; UI только read-only; старый `herness-ui` архивирован (удаление ждёт delete_repo scope). Новые постоянные агенты/части не добавляются.
