# T-XXX: P0 — UIA Invoke/Value на hidden desktop (H3 аудита)

Дата: 20.12.2026. Статус: **PASS (с оговорками)**.

## Вопрос

Работают ли UIA-паттерны (Invoke/Value/Toggle) на окнах hidden
desktop без переключения input desktop? (Гипотеза H3 внешнего аудита
AV-EXTERNAL-AUDIT-R2-2026-12-20.)

## Метод

`lab/demo/hd_uia_act.py` — процесс внутри hidden desktop `herness`
(запуск через `hd_launch.py` + `STARTUPINFO.lpDesktop`):

1. Chrome temp-profile + `--force-renderer-accessibility` +
   `webapp.html` (Acme Portal).
2. comtypes UIA in-process: `FindAllBuildCache` 81 элемент,
   `GetCurrentPattern(10000/10002)` → `QueryInterface` паттерна.
3. `Value.SetValue` в `#uname`/`#email`, `Invoke` на `#create`.
4. Независимый read-back: повторный `FindAllBuildCache`, поиск
   новой строки в таблице `#users`.

Скрипты: `hd_uia_act.py`, результат `hd_uia_act_result.json`,
launcher `hd_launch.py`.

## Результат

| Шаг | Вердикт | Свидетельство |
|---|---|---|
| Invoke `#create` | **PASS** | После Invoke повторное UIA-чтение нашло `agentuser`/`agent@test.dev` в таблице — действие реально выполнено приложением, не «API вернул OK» |
| Value.SetValue | **FAIL чтения, PASS действия (предположительно)** | `pat.CurrentValue` вернул stale `jdoe`/`jdoe@acme.io`, но созданный пользователь содержит наши значения → SetValue сработал в DOM, а `CurrentValue` того же pattern — ненадёжный канал верификации. Требуется верификация через DOM/OCR/независимый read |
| Toggle | не проверен | на webapp нет toggle-элемента; проверить на Settings-приложении |

## Производительность (cold, первый прогон)

- launch Chrome: 88 мс
- enum windows + UIA root + tree (81 эл.): ~6.9 с от старта
  (включая 5 с sleep на прогрев Chrome)
- `GetCurrentPattern`+SetValue: **~2050 мс на действие** —
  доминирует первый COM/UIA-provider вызов
- Invoke: ~2060 мс (тот же first-call штраф)

Вывод: tier-A работает, но **только через тёплый персистентный
worker** — процесс-на-действие непригоден (2 с/действие).

## Выводы для архитектуры

1. **H3 подтверждена**: UIA patterns исполняют реальные действия
   на hidden desktop без input desktop. Невидимый контур tier-A
   существует и проверен end-to-end (действие → независимая
   верификация состояния).
2. `EXECUTED ≠ PASS` подтверждено на практике: Invoke «успешен»,
   но вердикт дал только read-back таблицы.
3. `CurrentValue` UIA-паттерна — НЕ оракул в Chrome: верификация
   обязана идти независимым каналом (повторный tree-read, DOM,
   OCR).
4. Побочное наблюдение: в hidden desktop остались notepad-окна
   от старого PoC — single-instance приложения загрязняют
   desktop; нужен cleanup/lease-механизм.

## Следующие шаги

- Тёплый worker: персистентный процесс на hidden desktop,
  pipe/file-протокол команд, цель <300 мс/действие.
- Toggle-проверка + негативный контроль (decoy-кнопка → отказ).
- Chrome-click bug (tier-B, видимый desktop).
- Матрица изоляции приложений (Notepad/Chrome/Edge/Teams/VSCode).
