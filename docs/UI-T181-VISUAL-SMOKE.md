# T-181 — post-deploy G3 visual smoke active GUI 8048 (d9d486e)

**Статус: PARTIAL — active-window visual smoke BLOCKED.** Доступного
скриншота именно active-окна нет; ниже — что проверено, surrogate-снимок
и честные границы.

## Почему active-скриншот missing

- CUA `getCapabilities`: Windows, sessionLocked=false, accessibility=true,
  screenRecording=true. `listApps` видит `herness-ui` (PID 8048).
- `cua.getApp('C:\\Users\\Admin\\herness-ui\\herness-ui.exe')` →
  `APP_APPROVAL_UNAVAILABLE: Application approval is unavailable in delegated
  tasks...`. Approval prompts отключены; обход не применялся, OS-input/клики
  не выполнялись.
- Штатный in-app screenshot (`--screenshot` / `HERNESS_UI_SHOT`) срабатывает
  только при старте процесса. Active GUI PID 8048 запущен без него; runtime
  команды screenshot нет. Перезапуск active GUI ради снимка не делался.

## Что снято/проверено (surrogate, НЕ active window)

- `C:/111/herness-lab/results/E2E-PERIODIC/T-181-20261217/surrogate-active-history-copy.png`
  — in-app `--screenshot` кандидата d9d486e (sha256 `bb431d27…` = active exe)
  с temp-копией active state/history (temp home/root, active не изменялся).
  read_image: шапка «herness — комната», вкладки «Главная / Проект 2 /
  Проект 3», «Задачи / История», чат-лента, предупреждение комнаты,
  композер, чип модели, метры и нижняя подсказка доски отрисованы, текст
  не наезжает. В surrogate есть «Комната временно не готова» и строки
  `UNKNOWN` — это артефакт temp root без room/lab-результатов, не active
  defect; surrogate **не** доказывает active-чат.
- read_image кандидата d9d486e (T-177 results, те же байты exe):
  `ask-form-initial.png` — ask-карточки (вопрос, options, «Свой ответ»,
  «Пропустить вопрос», «Отправить ответ / Пропустить карточку / Ответить
  все открытые»), подписи читаемы, перекрытий нет; `a11y-focus-trap-100.png`
  — overlay «Клавиатура и фокус» помещается, подписи/focus-ring стиль
  видимы; `plan-live-activity.png` — план/activity strip без наездов.
  Это визуальная регрессия того же бинарника, **не** снимки active-окна.
- Active process после surrogate: PID 8048, Responding=true,
  MainWindowTitle=`herness — комната`; exe hash `bb431d27…`; history
  sha256 `4c9bd351…`/mtime и state sha256 `713e4fec…`/mtime не менялись.
  (T-179: 3 post-deploy PASS rows; active ask_cards=0, lab/ask-user нет.)

## Findings / severity

- P0: в доступных изображениях не видно поломок/наездов/нечитаемых подписей.
- P2 (BLOCKED): active-окно/чат/ask-card/панели и focus-trap overlay глазами
  не проверены; active ask-card в истории отсутствует, overlay на active не
  открывался. T-176 synthetic focus-trap test и T-170/T-177 visual
  regression остаются доказательством компонента, не active-кадра.
- P3 (surrogate artifact): «Комната временно не готова»/`UNKNOWN` в
  surrogate — temp-копия без room/lab данных; не считать active дефектом.

## Побочный эффект и как исправлен

- Запуск temp-кандидата для surrogate на мгновение забрал фокус; active GUI
  по BUG-010 auto-minimize свернулся (в active client.log появилась строка
  `01:11:20 gui: авто-сворачивание при потере фокуса`). Окно восстановлено
  стандартным `ShowWindowAsync(SW_RESTORE)` + `SetForegroundWindow` без
  перезапуска и без взаимодействия с контентом; MainWindowTitle/Handle
  вернулись, PID 8048 Responding=true. Active run/history/state не менялись;
  active exe hash не менялся. Это ограничение smoke, disclosed.

## Limits

- Нет active-window screenshot; вердикт active visual smoke — **BLOCKED**.
  CUA approval недоступен; обход/approval escalation не применялись.
- Surrogate показывает только shell/typography/components; не active run,
  не active chat result. Active history PASS rows из T-179 остаются
  store/log evidence.
- Полный WCAG/screen-reader не заявляется; T-176 focus-trap — synthetic
  egui, не physical keyboard/OС-ввод; T-170 AccessKit tests зелёные, но
  active accesskit tree не читался.
- Повторный deploy/restart/release/tag не выполнялись. T-177 candidate —
  reference; active exe уже d9d486e (bb431d27…).

Evidence: lab/tasks/T-181-evidence/ (cua-attempt.json, surrogate-manifest.json,
screenshots-reviewed.json, active-after.json, active-log-delta.txt).
Result: lab/tasks/T-181-result.json.
