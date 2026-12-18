# T-332 — вход «Мои задачи» + прокручиваемый результат (herness-ui-rs)

Главный документ: [T-332-DENSE-ENTRY-SCROLL-POLISH.md](../../reports/T-332-DENSE-ENTRY-SCROLL-POLISH.md) · [JSON](../../reports/T-332-DENSE-ENTRY-SCROLL-POLISH.json).

**Локальный коммит:** `dece048` поверх `f01e56e` (app.rs). Кнопка «Список» → «Мои задачи»; result-контент в ограниченном вертикальном ScrollArea (`body_max_h = (modal_h-178).max(200)`); простые подзаголовки; старый UI/read-only/acceptance не менялись. Патч: [ui.patch](ui.patch).

**Скриншоты 1600×900:** [expanded top](t332-result-expanded-1600x900.png) · [scrolled to evidence/footer](t332-result-evidence-1600x900.png). Sidebar: [1280×900](t332-sidebar-1280.png) · [1477×900](t332-sidebar-1477.png). Temp fixture, dev-env preselection; не live CUA.

**Тесты:** `cargo test --release` → 145 lib + 6 bin passed; T-332 scroll test + T-331 click test passed. Lead должен задеплоить под active-guard и проверить live CUA; push herness-ui 403 archived/read-only; QF hold/T-318 blocked.
