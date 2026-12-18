# T-339 — Goal Map R1 (herness-ui-rs)

Главный отчёт: [T-339-GOALMAP-R1.md](../../reports/T-339-GOALMAP-R1.md) · [JSON](../../reports/T-339-GOALMAP-R1.json).

**Код:** local commit `bb7d12a` в `herness-ui-rs` (src/goal_map.rs, src/app.rs, src/lib.rs, docs/GOALMAP-R1.md). Реальная карта целей: кнопка «Карта целей», закреплённая главная цель, сворачиваемое дерево со статусами/2 из 3, инспектор с формулировкой/done_when/next_step/задачами/evidence/историей и diff, owner edit и add child создают новую ревизию, revision guard, external agent JSON reload по mtime, честный empty state.

**Файл данных:** `%LOCALAPPDATA%\herness-ui\data\goalmap.json` (override `%HERNESS_UI_HOME%\data\goalmap.json`), schema `herness.goalmap.r1`. Активный каталог не менялся.

**Seed настоящей цели:** [seed-goalmap-r5.json](seed-goalmap-r5.json) — кандидат из docs/GOAL.md R5 (statement владельца; done_when/next_step — краткая производная, можно уточнить). Если карта уже есть — не перезаписывать файл, добавлять ревизию по контракту [GOALMAP-R1.md](GOALMAP-R1.md).

**Скриншоты 1477×1014:** [main](t339-goalmap-main-1477x1014.png) · [history](t339-goalmap-history-1477x1014.png) · [edit](t339-goalmap-edit-1477x1014.png) · [empty](t339-goalmap-empty-1477x1014.png). Sidebar: [1280](t339-sidebar-1280.png) · [1477](t339-sidebar-1477.png). Temp synthetic fixture [fixture-goalmap-13rev.json](fixture-goalmap-13rev.json); не live CUA proof.

**Тесты:** `cargo test --release` → 154 lib + 8 bin passed; 9 goal_map + 2 UI t339; T-331/T-332 kept. **Deploy/CUA:** не выполнялись; lead деплоит `bb7d12a`/`ui.patch` под active-guard. Push herness-ui 403 archived/read-only. QF-hold T-317/T-318 blocked.
