# T-179 — post-deploy G3 UI smoke (active GUI PID 8048, UI d9d486e)

**Статус:** PASS (post-deploy smoke на уровне процесса/стора/лога + synthetic
tests; без перезапуска active GUI и без CUA-обхода). Deploy делал lead;
повторный deploy/restart не выполнялись.

## Active GUI

- PID `8048`, start `2026-12-17T00:56:24.7626162+03:00`,
  `C:\Users\Admin\herness-ui\herness-ui.exe`, Responding=true,
  MainWindowTitle=`herness — комната`.
- `herness-ui.exe` sha256 `bb431d277509fcc757a5c3750da6e4de6d490710e6e8c972fc73d59d5fc5e983`
  (size 28911420) = T-177 candidate / UI d9d486e; `herness-cli.exe` sha256
  `f7d9a928c0b67e4c98c652ed347acad5dcaad0831294c5d2dcec497692c13d1d`
  (21759078). T-177 preflight hashes.
- client.log (active home `%LOCALAPPDATA%\herness-ui\logs\client.log`):
  старт `00:56:24 root=C:\111\herness`; `00:56:25 cells=3 selected=2
  bridge_ok=true`; `00:56:26 readiness deep 1028 ms ok=true problems=0
  fp_match=true`; `warm prestart exit=Some(0)` в `00:56:32`. Panic/panicked
  строк нет во всём логе.
- `intake/history.jsonl`: 40 строк; 3 post-deploy PASS rows:
  `T-20261217T005704...` (NOT-CLAIMED, 23.6 c), `...005728...` (стих, 7.0 c),
  `...005735...` (привет, 6.4 c), все `pending=false`, `kind=ok`.
  `state.json`: sessions=3, cells=3; state/history hashes и mtime сняты
  read-only; тесты их не меняли.

## Synthetic checks

- lib test exe (собран из d9d486e): **139/139**, включая
  `t176_modal_traps_tab_closes_esc_and_restores_focus` — Tab/Shift+Tab
  удерживают focus в overlay, Esc закрывает и возвращает focus, F1 toggles.
- bin test exe: **4/4** (T-161 handlers, T-170 AccessKit names/bounds/Tab).
- Ctrl+K: app code (src/app.rs:4043–4046) — `shortcuts_help.close(&ctx, false)`
  затем `request_focus = true`; T-176 тест покрывает `close(false)` без
  restore. Полный app-level synthetic Ctrl+K key-injection не делался.
- T-170 AccessKit имена/измерения и T-161 ask/refresh тесты остаются
  зелёными; T-179 не менял код.

## Скриншоты / ограничения

- Скриншот **активного** окна не снят: CUA app/window access требует
  approval (в этой сессии `APP_APPROVAL_UNAVAILABLE`; prompts отключены,
  обход не применялся). Ручные клики/ввод не выполнялись.
- Есть temp-скриншоты кандидата d9d486e (sha256 совпадает с active exe):
  T-177 results — ask-form initial/answered-refresh, plan-live-activity,
  a11y-focus-trap 100/150. Это **не** снимок active-окна, а визуальная
  регрессия того же бинарника.
- Запуск synthetic lib tests в 01:03:04 добавил 3 тестовые
  archive/stream строки в active `client.log` (тестовый harness пишет
  туда при дефолтном home). Active run/history/state тесты не меняли:
  history hash/mtime и state hash/mtime совпали до/после. Это ограничение
  smoke; active GUI не перезапускался.
- Окно/чат/история проверены косвенно: process Responding+title, startup
  log, post-deploy history rows; визуальный рендер active-окна глазами
  не проверялся (нет approved CUA). Полный WCAG/screen-reader не заявляется.
- Active root/keys/intake не изменялись нами; deploy/release/tag/restart не
  выполнялись. T-177 candidate остаётся reference.

Evidence: lab/tasks/T-179-evidence/ (active-window.json, active-smoke.json,
synthetic-lib-tests.txt, synthetic-bin-tests.txt, ctrl-k-and-trap-source.txt).
Result: lab/tasks/T-179-result.json.
