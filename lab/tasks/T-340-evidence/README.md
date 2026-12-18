# T-340 — GTD «Входящие» R1 (herness-ui-rs)

Главный отчёт: [T-340-GTD-INBOX-R1.md](../../reports/T-340-GTD-INBOX-R1.md) · [JSON](../../reports/T-340-GTD-INBOX-R1.json).

**Код:** local commit `ca2d246` в `herness-ui-rs` поверх `bb7d12a` (src/gtd.rs new, src/app.rs, src/lib.rs, docs/GTD-R1.md new). Реальный persistent data/gtd.json schema `herness.gtd.r1` (отдельно от goalmap): sidebar «Входящие · N», owner quick capture (Enter/кнопка) → immutable item, лента newest-first, детали с решениями главного агента, derived states, reload по mtime с notice без потери черновика, strict validation, honest empty state. R1 capture+triage только: без worker/auto-pool/исполнения/приёмки.

**Файл данных:** `%LOCALAPPDATA%\herness-ui\data\gtd.json` (override `%HERNESS_UI_HOME%\data\gtd.json`). Активный каталог не менялся; активный gtd.json отсутствует.

**Seed реальных входящих:** пустой валидный шаблон [seed-gtd-r1-empty.json](seed-gtd-r1-empty.json); items: `{id,text,author:"owner",at,status:"new"}`; decisions: `[]` или решения агента по контракту [GTD-R1.md](GTD-R1.md). Если файл уже есть — не перезаписывать. Synthetic fixture [fixture-gtd-7items-6decisions.json](fixture-gtd-7items-6decisions.json) — только temp demo для скриншотов, не production seed.

**Скриншоты 1477×1014:** [main](t340-gtd-main-1477x1014.png) · [new](t340-gtd-new-1477x1014.png) · [history](t340-gtd-history-1477x1014.png) · [empty](t340-gtd-empty-1477x1014.png) · [reloaded (notice + preserved draft)](t340-gtd-reloaded-1477x1014.png). Sidebar: [1280](t340-sidebar-1280.png) · [1477](t340-sidebar-1477.png).

**Тесты:** `cargo test --release` → 163 lib + 10 bin passed, 0 failed (9 gtd + 2 UI t340; T-339/T-332/T-331 kept). Temp reload test — реальный дополнительный append решения во время открытой модалки (см. [reload-test.py](reload-test.py)); temp home/root, не live CUA. **Deploy/seed/CUA:** не выполнялись; lead деплоит `ca2d246`/`ui.patch` под active-guard. Push herness-ui 403 archived/read-only. QF-hold T-317/T-318 blocked.
