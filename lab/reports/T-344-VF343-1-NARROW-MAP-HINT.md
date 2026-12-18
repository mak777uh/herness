# T-344 / VF-343-1 — узкая «Карта связей» 900×700: hint больше не режется тулбаром

**Статус: локальный фикс готов, тесты/скриншоты есть; live CUA/ui_evidence — за lead; board T-344 оставлен `claimed`, не закрыт.** Исправлен **только VF-343-1** из UI-VISUAL-20261218T1700Z: на узком 900×700 в Goal Map → «Карта связей» подсказка `root → дети слева направо · колесо — масштаб · фон — панорама` залезала под правый тулбар / обрезалась возле «Вписать». Остальные P3 (board below fold, plus-menu clip, active tab contrast, scroll cues) не трогались.

**UI:** `herness-ui-rs`, local commit **`c0ba4c7`** поверх `925d08b` (только src/app.rs). Push снова 403 — remote archived; коммит локальный. Патч: [ui.patch](../tasks/T-344-evidence/ui.patch).

## Причина / фикс

- Было: hint-`Label` и `goal_graph_toolbar_ui` (`Вписать`, %, −, +) в одной horizontal-строке; подпись рисовалась первой на всю ширину текста, а right-to-left тулбар забирал остаток/накладывался. На 900×700 подписи не хватало места → обрезанный хвост «панорам…» вплотную к кнопке.
- Стало: строка карты сначала резервирует **172 px** под тулбар (`GOAL_GRAPH_TOOLBAR_RESERVE`, +8 px зазор), под подпись выделяется точная ширина `available − 172 − 8` с `Label::truncate()`; тулбар рисуется справа-to-left в оставшейся области. Полная легенда используется только если под резервированный label-слот остаётся ≥350 px; иначе показывается короткая **«панорама: фон · масштаб: колесо»**. Полный текст всегда доступен как **tooltip** на подписи. Кнопки, zoom % и поведение не менялись.
- На 1280×720 label-слот ≥350 px → остаётся полная легенда; скриншоты **byte-identical** прежним (см. hashes ниже). На 900×700 короткая подсказка и тулбар разделены зазором, ничего не перекрывается.
- Схема/данные/инспектор/табы/collapsed/zoom-логика не менялись; никакие другие findings не исправлялись.

## Скриншоты

**Narrow 900×700 (до → после):**
- selected: [before T-343](../tasks/T-344-evidence/before-t343-map-selected-narrow-900x700.png) → [after T-344](../tasks/T-344-evidence/t344-map-selected-narrow-900x700.png)
- collapsed: [before T-343](../tasks/T-344-evidence/before-t343-map-collapsed-narrow-900x700.png) → [after T-344](../tasks/T-344-evidence/t344-map-collapsed-narrow-900x700.png)

**1280×720 (после; full legend, identical to T-343):** [selected](../tasks/T-344-evidence/t344-map-selected-1280x720.png) · [collapsed](../tasks/T-344-evidence/t344-map-collapsed-1280x720.png).

На after-narrow видно: `панорама: фон · масштаб: колесо` слева, затем зазор, полностью видимые `Вписать`, `75%`, `−`, `+`; хвост «панорама» больше не обрезан. На 1280×720 — полная строка `root → дети слева направо · колесо — масштаб · фон — панорама` и тот же тулбар.

## Тесты

- `cargo test --release` → **166 lib + 14 bin passed, 0 failed** (было 166+13; +1 bin test t344).
- `app::t344_map_hint_tests::narrow_map_hint_gets_short_text_and_reserved_toolbar_width` — проверяет короткий hint при 460 px (narrow), полный при 746 px (1280), ненулевую reserved label width и резерв тулбара ≥160 px. Лог: [tests-t344.txt](../tasks/T-344-evidence/tests-t344.txt), [tests-release.txt](../tasks/T-344-evidence/tests-release.txt).
- 1280×720 map selected/collapsed скриншоты совпадают по sha256 с T-343 capture (не затронуты); narrow T-344 файлы отличаются от before и содержат короткую подсказку.

## Готовность / NOT-CLAIMED

- **Live CUA/deploy не выполнялись** — lead деплоит `c0ba4c7`/ui.patch под active-guard и проверяет narrow 900×700 «Карта связей» (selected/collapsed): hint short + tooltip, «Вписать»/±/% полностью видимы; 1280 unaffected; затем ui_evidence и закрытие T-344.
- Только VF-343-1; остальные P3 findings T-343 (VF-343-2..6) не менялись. Новых зависимостей/сети/прав нет; active GUI/root/data не тронуты.
