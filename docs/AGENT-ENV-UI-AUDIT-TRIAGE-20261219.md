# AGENT-ENV-UI-AUDIT-TRIAGE-20261219 — разбор UI-аудита (скриншоты 18–19.12)

**Источник:** сообщение владельца в чате 19.12.2026 (статический разбор скриншотов из репозитория: `UI-VISUAL-20261218T1700Z`, T-357 screens, старые VF-343). Автор не имел live-доступа к Windows GUI; это не live CUA-аудит. Снимок кода — до `6fdbec3` / UI 67ffc3e; локальный head на момент триажа — `bd144dc6`. Связанные: `docs/UI-IMPACT-POLICY.md`, `docs/AGENT-ENV-INBOX-AUDIT-TRIAGE-20261219.md`, `docs/AGENT-ENV-INBOX-R2-AUDIT-TRIAGE-20261219.md`.

**Правило владельца:** сохраняем аудит; ни один пункт не отбрасываем без обоснования; всё полезное — в задачи/план. Это триаж; оценки UX по скриншотам не выдаём за live-доказательство.

## 1. Резолюция

Сохранить существующую основу (графит, центрированный чат, спокойные цвета, разделение статусов, компактный композер, раскрываемые технические действия). **Не начинать редизайн.** Принять:
- курс на устранение обрезаний/скролл-аффордансов, снижение шума, согласованность вкладок/инспекторов;
- три уровня UI-приёмки: **Visual → Interaction → Usability** (политика D-136 обновлена);
- единая рабочая сущность: одна задача/цель видна в дереве, очереди, истории, Inbox, комментариях, доказательствах и контексте — без ручного поиска по разным местам;
- следующий шаг — **полноценный UI-аудит R2** по этой концепции, а не субъективный редизайн.

## 2. Посекционный разбор

| Пункт | Триаж / действие |
|---|---|
| §1 Ограничение: нет live GUI; смотрел скриншоты 54 + новые T-357; не может подтвердить live-поведение | **Confirmed limitation.** T-374 проводит новый UI-аудит с actual screenshot↔source↔live CUA; без live PASS не закрывать. |
| §2 Что хорошо: графит/спокойные поверхности; центрированная колонка; «Действия» раскрываемы; PASS/FAIL/UNKNOWN/ожидание/ошибка различаются; композер уже; Inter/моноширинный | **Confirmed; сохранить.** Не менять палитру/типографику/раскладку ради вкуса. |
| §3 P1 Прокручиваемые области: обрезаны список задач sidebar, дерево целей, список Inbox, длинный композер, меню доп. действий; возможно scroll работает, но нет аффорданса; нужны видимый scrollbar/индикатор продолжения, последняя строка не «случайно обрезана», колесо/клавиатура; VF-343-2/-3/-6 | **Confirmed by prior screenshots (VF); требуется fresh recheck после T-344/T-345/T-354/T-355/T-357.** T-375: обследовать все scroll-контейнеры, видимый scrollbar/affordance, scroll-padding, last-row-clipping, wheel/keyboard, проверить 1280×720,1536×864,900×700. Не прятать контент; только ясность. |
| §3 P2 Sidebar перегружен на 1280×720/900×700: задачи, субагенты, группы, ожидание, завершённые, настройки авторазбора; нужна сводка состояния (В работе·3, Ожидают·4, Завершено·12; раскрываемые группы) | **Confirmed direction, reconcile D-143/T-358.** Владелец ранее решил заменить разросшееся левое меню тремя кнопками; не возвращать sidebar-свалку. T-358: 3 кнопки + живой список «В работе» под ними; сводные счётчики видны, группы не переполняют экран. T-374 проверяет результат. |
| §3 P3 Weak active view indicator (Дерево vs Карта связей) + narrow map hint conflict; VF-343-1 (T-344 fixed short hint?) and VF-343-5 | **Confirmed old screenshots; VF-343-1 был исправлен T-344, но нужна fresh verify.** T-375: активная вкладка — устойчивый контраст + подчёркивание/заливка; одинаковое поведение во всём UI; узкая карта — hint не пересекается с zoom; проверить live. |
| §3 P4 Inbox перегружен техникой: `raw`, `parent_id`, `note_refs`, `source=quick_capture`, parent message ids, schema; нужна семантика для человека; таблица raw→Исходное сообщение, parent_id→Исходная запись, source=quick_capture→Быстрый захват, note_refs→Связанные заметки, status=new→Ждёт разбора; детали в «Происхождение и технические данные»; исходный текст доступен | **Confirmed + T-368.** Дополнить словарь подписей; технические поля — в раскрываемой секции; raw не прятать как смысл. |
| §4 NN/g 10 эвристик; особенно visibility of status, recognition over recall, progressive disclosure, error prevention/recovery, consistency, minimalism | **Accepted as design criteria.** T-374/T-375/T-376/T-368. |
| §4 Цвет: графит, нейтральный, один спокойный акцент, зелёный успех, жёлтый/амбер ожидание, красный ошибка, синий информация/фокус; не только цветом | **Accepted.** Сохранять существующую палитру; не добавлять декоративных цветов. |
| §4 WCAG 2.2: контраст 4.5:1 обычный, 3:1 крупный; цель ≥24×24 CSS px, aim 32–40 px где возможно; полный WCAG/screen-reader аудит не подтверждён | **Accepted + T-378.** Measure contrast/targets/keyboard; не заявлять WCAG PASS без измерения и screen-reader gap честно. |
| §4 Анимации: минимальные, индикатор реальной активности, ничего бесконечно декоративного, уважать prefers-reduced-motion / reduced-motion | **Accepted + T-378/T-375.** |
| §5 Переход от «чат + окна» к единому рабочему пространству; одна задача существует в дереве, очереди, истории, Inbox, комментариях, доказательствах, контексте; не искать по разным местам | **Direction + T-376.** Единый инспектор/рабочая сущность, cross-view links; не добавлять четыре кнопки; reduce navigation. Согласовано с T-355/T-360/T-366. |
| §5 «Задача T-357: проверить, что сообщения не теряются. В очереди; Главный агент; Есть исходное сообщение; Цель; Источник; Обсуждение; Доказательства» | **Illustration.** T-376: один экран/инспектор собирает эти блоки из существующих state; не дублируя данные. |
| §6 Предлагаемая очередь P1/P2/P3 | **Accepted → T-375/T-368/T-374/T-376/T-378.** См. §3 ниже. |
| §7 D-136 хорош: агент — прокси-человек; но в T-357 синтетические screenshots/183+17 тестов ≠ live CUA; нужны отдельные уровни Visual / Interaction / Usability | **Confirmed.** В `docs/UI-IMPACT-POLICY.md` добавлены три уровня; T-377 автоматизирует/уточнит evidence-контракт; T-374 делает UX-аудит. |
| §7 Usability: достаточно периодически выбирать несколько важных рабочих сценариев и проходить их целиком; не huge research per task | **Accepted + T-374/T-377.** |
| §8 Итог: не начинать с палитры/шрифтов/радиусов/теней/полной перекомпоновки; фокус — scroll/visibility, noise, navigation consistency, единая модель сущностей, real interaction | **Confirmed direction.** T-375/T-368/T-376/T-374; no subjective redesign. |
| §8 Финальная цель: «человеку не приходится управлять каждым действием, но он всегда понимает, что происходит, почему и где вмешаться» | **Accepted как критерий.** D-141 + D-136: low effort + max проверяемость. |

## 3. Новая очередь (сохраняет существующие задачи)

- **T-374 — Full UI audit R2** (P1, docs-only). Пройти все основные экраны/рабочие сценарии; сопоставить fresh screenshots с actual source; проверить открытые VF-343 (что fixed/actual); собрать concrete prioritized queue с acceptance criteria; no subjective redesign. Обязателен live CUA, где доступен; иначе честно limited.
- **T-375 — Scroll/overflow + active tab/narrow Goal Map** (P1/P2, ui_impact=yes). Перепроверить все scroll-контейнеры (side/inbox/tree/composer/extras), visible affordance, last-row-clipping, wheel/keyboard; активная вкладка (Дерево/Карта связей/Очередь) заметна; narrow hint vs zoom; fresh 3 размера + live CUA. VF-343-2/3/5/6; VF-343-1 verify after T-344.
- **T-376 — Unified entity inspector / working entity view** (P3, ui_impact=yes). One task/goal: queue status, goal, source/inbox raw, comments/history, evidence, knowledge refs, context; cross-links without duplicates; reuse T-355/T-360/T-366; no four new buttons.
- **T-377 — UI acceptance levels Visual/Interaction/Usability** (P1 policy→gate, ui_impact=no). Formalize in D-136 policy (already added text) and task evidence schema/checklist; screenshot != interactive; usability sample scenarios; no huge research; may modify `ui_evidence` validation if needed.
- **T-378 — Accessibility & motion measurement** (P3, ui_impact=yes if changes). WCAG 2.2 contrast 4.5/3, target sizes ≥24 aim 32–40, keyboard traversal, focus, reduced-motion, screen-reader gap; measure current UI and produce prioritized fixes; no WCAG claim without measurement.

**Updates to existing tasks:**
- T-368 (Inbox UI): all 8 previous audit items + this audit's human label table (raw etc), technical details collapsed; keep quick capture without classification selector. This audit's P4 is a requirement augmentation.
- T-358 (main navigation): sidebar overload confirms removal; 3 buttons + running list; summary counters visible; don't bring full sidebar back.
- T-374? new tasks above. T-362 maybe capability matrix use UI visual/interaction/usability separately.
- T-359 agent_impact: not directly changed; usability is human UX not agent impact.
- T-355 etc untouched.

**Immediate change now:** add 3-level acceptance to `docs/UI-IMPACT-POLICY.md` (done in this triage). No UI code changed while T-360/T-361 active; code fixes queued in T-375 etc.

## 4. Recheck status of old VF observations (do not assume)

- VF-343-1 (narrow map hint) **T-344 fixed** (short hint) previously; current T-357-era screenshot may not include? — verify in T-374/T-375.
- VF-343-2 (tree bottom clipped/no cue) — likely open; verify.
- VF-343-3 (board below sidebar fold / small screen) — likely open; verify with T-358 new nav.
- VF-343-4 (plus-menu last row clipped) — likely open; verify with scroll test.
- VF-343-5 (active tab subtle) — likely open; verify.
- VF-343-6 (scroll containers clip row without cue) — likely open; verify.
- Audit says "часть уже записана; не значит, что все остаются в сборке 19 декабря" — мы не заявляем ничего без fresh CUA.

## 5. Границы и решения

- Палитра, Inter/mono, layout, radii — не редизайнить; сохранять.
- Этот UI-аудит — статические наблюдения; live CUA остаётся обязательным для `ui_impact=yes` PASS.
- D-143/144 / graph/list owner requirement remains: T-356/T-360/T-361 not dropped; priority first loop then visual polish.
- Кнопки, таб-индикаторы, контраст: использовать семантику, не цвет как единственный сигнал.
- Не заявлять WCAG-соответствие/скринридер-тест без измерения.

**Ни один пункт UI-аудита не отброшен.** Все принятые пункты отражены в T-374…T-378 и уточнениях к T-368/T-358/политике D-136.
