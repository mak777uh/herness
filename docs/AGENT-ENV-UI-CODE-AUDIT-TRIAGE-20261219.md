# AGENT-ENV-UI-CODE-AUDIT-TRIAGE-20261219 — разбор UI code-review (Inter/egui, 19.12)

**Источник:** сообщение владельца в чате 19.12.2026; нормализованная копия — `docs/audits/HERNESS-UI-CODE-REVIEW-20261219.md`. Это **code review + измерения**: GitHub API `herness-ui` (~7,5k строк `app.rs` + модули), fontTools Inter, геометрия по чистым `layout_with_right`/`feed_column`, сверка egui 0.38. **Не live CUA**; динамика/DPI/фокус не проверены. Локальный head — `14173e95`; UI head — `3c943c7` (T-360). Связанные: `docs/UI-IMPACT-POLICY.md`, `docs/AGENT-ENV-UI-AUDIT-TRIAGE-20261219.md`.

**Правило владельца:** все аудиты сохраняем, ни один пункт не отбрасываем без обоснования, полезное — в задачи/план.

## 1. Резолюция

Аудит **принят как следующий уровень UI-приёмки**: он подтверждает, что базовая гигиена (контраст, типографика, hit-targets, F1 focus-trap, reduced-motion, честность ошибок) уже сильна; фокус — **поток работы, адаптив и консистентность**. Приоритеты:

1. **P1 — авто-сворачивание/фокус + сигнал завершения** (T-380);
2. **P1 — adaptive guard узкой ширины (0px ленты — реальная поломка) + headless layout gate** (T-381);
3. **P1/P2 — таксономия ошибок + единый verdict label + потолок уведомлений + безопасный confirm** (T-382);
4. **P2 — human-first главный экран: телеметрия/dev-чипы под «Детали», «+»-меню, history click** (T-383);
5. **P3 — cheap polish** (T-384) и проверка blended-contrast/CVD/accessibility (T-378).

**Spot-check локального source:** `app.rs` auto-minimize жив (`HERNESS_UI_NO_AUTOMIN=1`, `auto_minimize_step`), `sidebar_fill` и `human_error` присутствуют. Геометрию 0px и метрики Inter independently не перепроверял — считать измерением автора до headless-repro. Полный live CUA остаётся обязательным для `ui_impact=yes` PASS.

## 2. Посекционный разбор

| Пункт audit | Триаж/решение |
|---|---|
| «Что уже сильно»: contrast tokens/WCAG tests, 8 roles/zoom, hit-targets 36/40 + 28–30, focus-ring 2px, F1 focus trap, AccessKit, reduced motion, честные «—»/«≈»/stale/error banners | **Confirmed (code review) / сохранить.** Не ломать и не переделывать палитру/типографику; не заявлять WCAG полностью — alpha tints/CVD не тестированы. |
| 1. Авто-сворачивание при потере фокуса (focus.rs, BUG-010); тумблера нет, только env; Alt+Tab → окно исчезает; ломает D-124 | **Confirmed в source (auto_minimize_step + env). Принять P1 → T-380.** Видимая настройка, по умолчанию НЕ сворачивать; A/B/счётчик циклов restore→ушёл→restore. Не удалять BUG-010 history; связать. |
| 2. Нет системного сигнала о завершении прогона; внутренние баннеры не видны вне фокуса; opt-in FlashWindowEx/toast | **Принять P1 → T-380.** Opt-in; доставка туда, где внимание; без авто-сворачивания. |
| 3. Первый план занят «миром агента» вопреки D-124: TTFT/LLM/usage/трейс, dev-чипы «Модули/Заявки»; домашка «мои дела↔результат»; доска заперта в 300px sidebar; чат drill-down | **Принять → T-383.** Дефолт «думает… 12с»; телеметрия под «Детали»; dev-чипы в Настройки→Дополнительно; human-first home — направление; не ломать T-358 nav. |
| 4. «+»-меню god-menu: files/create goal form/Continuous + limit slider/commands/model/effort/vision; 480px+scroll; limits дублируются 3× | **Принять → T-383.** Плоский список команд с секциями; create goal — маленький диалог; лимиты только в настройках; проверить Esc/focus. |
| 5. Клик по «Истории» вставляет задачу в композер (`sidebar_fill`) — mismatch; ожидается scroll-to-message | **Confirmed в source. Принять → T-383.** Минимум tooltip «Вставить в поле»; лучше click=scroll-to-message, отдельная кнопка «Повторить/вставить». |
| 6. Узкое окно + 150% + правая панель → CentralPanel 0px; 960@150% 0pt, 1024 43pt, 1280 213pt; header 690>640; 960×600 tests не покрывают; Fix overlay-drawer/sidebar below ~1100pt, right overlay/auto-close/clamp; headless layout_with_right | **Candidate by calculation / high-impact → T-381.** Сначала воспроизвести headless-тестом на текущем коде, затем чинить. Инвариант: сумма панелей ≤ ширина, feed width > 0 при 960/1024/1280 @150%; sidebar drawer (Ctrl+B), right overlay/auto close; не считать runtime-фактом без теста. |
| 7. Панели фиксированные/несворачиваемые: resizable(false), нет toggle; 1280 → 560pt; вернуть пространство нельзя | **Принять → T-381.** Сворачиваемый sidebar + запоминание; right panel collapse; без редизайна. |
| 8. Line length 88 CPL: Inter ~8.66px @16; 760px; optimum 45–75; 680px→79 CPL for prose, code can be wider | **Принять как данные к D-75 (720–820), не вердикт → T-381/T-384.** Ввести измерение CPL и bound для прозы; код-блоки шире. |
| 9. Project tabs: status color-only; active tab loses status color; hover only text; CVD маскирует; add shape+color ✓/✕/⏳ | **Confirmed design issue → T-382/T-378.** Избыточное кодирование; active status visible; text not only color; CVD-check. |
| 10. human_error() flattens all to 2 lines «Сервис недоступен»; refusal is not failure; repeat is wrong; taxonomy refusal/validation/connectivity/readiness/internal with recovery verb | **Принять → T-382.** Respect truthful errors; type + code + repair hint (audit R2); не звать retry для отказа; tests. |
| 11. Verdict terminology drift: raw `10.9 с · PASS` vs sidebar «Проверено/Не получилось»; FAIL quiet; verdict_badge unused | **Принять → T-382.** One source `human::verdict_label`, badge/dot for FAIL; consistent across feed/sidebar. |
| 12. Notifications unbounded: ~28 push, only hide-all, no auto-expiry/per-item ×; cap 3 + «ещё N», successes auto 6s, errors sticky | **Принять → T-382.** Add stack cap, auto-expire, per-item close; tests. |
| 13. Confirm dialogs: destructive primary white; Esc doesn't close; no focus trap; DANGER_FILL unused; toast undo 10s for archive | **Принять → T-382.** Safe default visual, danger styling, focus trap reuse F1, Esc; undo toast for archive (if possible) but no fake undo for irreversible. |
| Polish: type-scale drift 12/12.5 etc below 13; TypeRole only settings; add 0 off-token gate | **Принять → T-384.** `design_coverage`-style test; keep existing 13 base. |
| Polish: primary_btn width from char count; 7 labels safe now, cap test clips 32px; use galley `ui.fonts()` | **Принять → T-384.** Measured width; add long-label test. |
| Polish: «Детали» inside horizontal_wrapped; body gets remaining width; move CollapsingHeader out; test body width ≥ column−ε | **Принять → T-384.** |
| Polish: hardcoded `C:\111\env\secrets\...` in bridge banner vs HERNESS_ENV_DIR; hide layout in public screenshots | **Принять → T-384.** Show actual configured path; privacy; tests maybe path string. |
| Polish: no «Копировать»/message time in feed; duration only; row.at id; explicit copy button + time/hover | **Принять → T-384.** Evidence tool baseline; copy button + local time in meta/tooltip. |
| Polish: double live indication (live-card spinner + activity-strip spinner + sweep) | **Принять → T-384.** One channel; merge. |
| Polish: README drift (labels Вы/herness removed D-102; no accessibility name per message; input/output vs ↑/↓ tooltip) | **Принять → T-384/T-378.** README sync; accessible name per message; tooltips. |
| Polish: rounds slider 1–1000 on 140px ~7 units/px; log/presets 10/50/100/500+number | **Принять → T-384.** Logarithmic or presets; keyboard precise input. |
| Polish: empty state only text; add 2–3 clickable starter tasks | **Принять → T-384.** Recognition over recall; live smoke. |
| «Чего это не доказывает»: no real clicks/screenshots, dynamic focus/stream/DPI; alpha-tint contrast untested; CVD simulation not run; adaptive matrix computed not runtime | **Accepted limitations + T-374/T-378/T-381.** Do headless repro first, then live CUA; add blended contrast formula; CVD check. |
| «Кратчайший путь» top-5 | **Accepted priority → T-380, T-381, T-382, T-383/T-384.** |
| Offer docs/UI-REVIEW-2026-12-19.md + patch with headless tests | **Accepted as follow-up.** Our triage is the durable doc; T-381/T-384 implement tests; not claim ready. |

## 3. Новые задачи и изменения

- **T-380 — P1 Window/focus autonomy + completion signal.** Убрать/сделать настраиваемым auto-minimize (default not minimize), opt-in OS completion signal, counters/tests, no loss.
- **T-381 — P1 Adaptive layout guard + headless matrix gate.** Reproduce 960/1024/1280@150% + panels; invariant sum≤width, feed>0; sidebar drawer/Ctrl+B, right overlay/auto-close, collapsible panels; 3 sizes; line length 680 for prose; tests.
- **T-382 — P1/P2 Truthful errors/verdict/notifications/confirm safety.** Error taxonomy + recovery verbs, unified verdict labels/badges, notification cap/auto-expire, safe confirm/DANGER_FILL/focus trap/Esc/undo.
- **T-383 — P2 Human-first home / flow.** Telemetry behind details, dev chips moved to Settings→Advanced; simple "+" command menu, goal dialog, limits settings; history click scroll-to-message + explicit insert; D-124.
- **T-384 — P3 UI polish/consistency batch.** Type scale token gate, galley primary_btn width, details width, env path privacy, copy/time, single live indicator, README/accessibility name/tooltips, slider presets, empty state.
- **T-378** updated: add blended alpha-tint contrast test, CVD tab-status check, per-message accessible name (with T-384), focus trap confirm (T-382).
- **T-374** updated: include this code-review findings, runtime verify geometry/focus/DPI; T-375 as VF tasks unchanged.

**Не отброшено:** every numbered finding 1–13, every polish bullet, caveats, top-5 priority and offer are in this triage. Code change not done here; T-361 remains claimed pending live CUA; T-362 herness-dev active; T-379 board >1MiB queued; no new powers.
