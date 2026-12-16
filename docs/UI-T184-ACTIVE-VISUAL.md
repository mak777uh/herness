# T-184 — активный visual smoke d9d486e через owner-approved restart + in-app screenshot

**Статус: PASS.** Получен реальный active-state screenshot через штатный
in-app `--screenshot`; normal GUI восстановлен. CUA approval не обходился.

## Active-guard и согласие

- Владелец разрешил restart active GUI с active-guard (сообщение lead).
- До остановки: `active_guard.py --root C:\111\herness --json` →
  `{"blocked": false, "reasons": []}`; stream last event `done` (PASS,
  2026-12-17T01:19:37), accept-run/warm-ask процессов нет; lock free.
- Backup (read-only snapshot) active state/history/intake и UI data:
  `C:/Users/Admin/herness-ui-t184-backup/`; hashes в
  `lab/tasks/T-184-evidence/pre-restart.json`.
- После остановки старый GUI PID 8048 закрыт штатным WM_CLOSE
  (`GRACEFUL_CLOSE=True`), повторный guard — false.

## Скриншот active state

- Запущен **тот же** active exe `C:\Users\Admin\herness-ui\herness-ui.exe`
  (sha256 `bb431d27…` = d9d486e / T-177 candidate) с штатными
  `--screenshot <path> --screenshot-delay-ms 5000 --size 1400x1000`,
  без override HOME/ROOT — т.е. с реальными active state/history.
  - `C:/111/herness-lab/results/E2E-PERIODIC/T-184-20261217/active-window.png`
    (`372515` b, sha256
    `1afeac375078492f8125217b66b83fafebacacf91085494464f6b5e87a2a213c`).
  - read_image: окно «herness — комната»; шапка «Настройки / Расписание /
    Заявки / Модули / Расход», «мост: ok», «комната: ok (проверено 01:38)»;
    вкладки «Главная / Проект 2 / Проект 3» (Проект 3 активен);
    «Задачи / История», сайдбар, чат-лента, композер, чип модели
    «deepseek-v4.1-flash · Alibaba · effort high», метры, подсказка доски.
    Текст не наезжает; compact-типографика/кнопки читаемы.
  - Активный чат (Проект 3): две исторические строки «привет» / «Да просто
    ответь.» → «Не удалось проверить результат — подробности в «Детали»»,
    `6.3 c · UNKNOWN` и `5.8 c · UNKNOWN`, кнопки «Детали / Повторить».
    Это старые данные из `data/chats/project-3-affe.jsonl` (2026-12-16
    19:37:30, diagnostic accept-run exit=3), не новый UI-регресс;
    severity P3 (historical data), Retry/Details отрисованы корректно.
- Active screenshot показывает реальный active state; в нём нет ask-card
  (active history ask_cards=0, lab/ask-user отсутствует), поэтому active
  ask-card визуально не проверялся. T-177 candidate ask-form и T-176
  synthetic focus-trap остаются отдельными доказательствами компоненты.

## Восстановление normal GUI и сохранность

- После успешного shot1 guard снова вернул `blocked=true` из-за
  **постороннего** T-183 lab-процесса, в command line которого встречается
  имя accept-run.ps1 (не active-run active root). Поэтому необязательный
  второй shot с overlay был пропущен; normal GUI сразу восстановлен
  (finally): новый PID **31092**, start 01:38:23, Responding=true,
  MainWindowTitle=`herness — комната`, handle `482805924`.
- `post-restart.json`: active history sha256 `989c7265…`/mtime — same as
  pre; active state sha256 `713e4fec…`/mtime — same as pre; intake 50 files
  hash-set — same as pre; active exe sha256 `bb431d27…` same. Active
  history 41 строк; backup сохранён в temp.
- Active client.log: `01:38:16 gui: старт root=C:\111\herness cells=3
  selected=2 bridge_ok=true`, readiness deep ok, warm exit 0,
  `01:38:21 gui: снимок окна ...active-window.png`, затем
  `01:38:23 gui: старт root=C:\111\herness …` (normal GUI). Новых
  panic/ошибок нет.
- Active root/keys/intake не менялись нами; deploy/release/tag не было;
  active run не начинался/не трогался. CUA screenshot не использовался
  (approval недоступен; обход не применяли).

## Limits

- Это снимок, полученный временным active-state экземпляром d9d486e после
  разрешённого restart, а не кадр старого PID 8048; старый PID закрыт
  graceful, normal GUI сейчас — PID 31092. Активная визуальная проверка
  относится к тем же active state/history и тому же exe.
- Active focus-trap overlay screenshot не снят (второй shot заблокирован
  false-positive guard); поведение focus-trap проверено T-176 synthetic
  egui test; active ask-card отсутствует в данных, проверен T-177 fixture.
- Полный WCAG/screen-reader не заявляется. Active screenshot — 100% scale;
  115/150% остаются T-170/T-177 visual regression.

Evidence: lab/tasks/T-184-evidence/ (pre-restart.json, post-restart.json,
restart-run.log, restart_and_shot.ps1, inspect_history.py). Result:
lab/tasks/T-184-result.json.
