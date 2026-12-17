# STATUS — актуальное состояние herness

Ежедневная фактическая сводка (commit, CI, релизы). Идея, реализованное, план и ограничения — в [README.md](README.md). Историю решений см. также в `docs/` и релизах.

<!-- status-facts:begin -->
_Автообновление: 17.12.2026 (UTC). Факты — GitHub; фокус/известные проблемы — ниже, обновляются goal-review._

- **Runtime `main`:** `69ee0af` — T-197: fix monorepo note pointer to UI update_readme.py
- **CI gates:** completed/success · [run](https://github.com/mak777uh/herness/actions/runs/49953092977)
- **Full bundle herness:** stable [v0.2.1](https://github.com/mak777uh/herness/releases/tag/v0.2.1) · rolling [daily](https://github.com/mak777uh/herness/releases/tag/daily)
- **UI herness-ui:** [ui-v0.2.6](https://github.com/mak777uh/herness/releases/tag/ui-v0.2.6)
<!-- status-facts:end -->

## Фокус и известные проблемы

_Обновляется goal-review/lead; не автоматически. Снимок 17.12.2026 (UTC)._

- **Состояние:** root/lead_cycle OK после восстановления образов; активный GUI — d9d486e, PID 31092; HEAD main 69ee0af2. M1 PARTIAL/NOT MET; G2 E-0195 не закрыт; release gate skipped (M1/G2 open).
- **Проверки:** E2E после пересборки текущего hs-core/initramfs (20261217-044934): 3/3 PASS — привеь 3.8с, стих 5.5с, count 9.4с/calls=3; coverage M1 PARTIAL/M2 PASS. OPT-022 (ambient host latency), OPT-023 (count/provider tool-loop) OPEN.
- **UI/monorepo:** исходники и история UI — в herness-ui/; 9 UI-релизов перенесены (ui-v0.1.0…ui-v0.2.6, ui-daily); старый mak777uh/herness-ui архивирован (для удаления нужен delete_repo scope). CI gates/ui-ci success; ui-release/daily workflow в корне.
- **Self-mod/parts:** UI-модули декларативны; unified owner-gated self-extension MVP — спецификация, не реализовано. parts вендорены; новые части не развиваем. write/shell/seal/netprobe остаются отключены; recovery-остаток открыт.
- **Ограничения:** no full WCAG/screen-reader; active ask-card отсутствует; impact-метрика не измеряется (NC-011); нет внешней валидации/первого внешнего пользователя. Внешние аудиты проверяются по текущему коду/CI, не по устаревшим обзорам.
