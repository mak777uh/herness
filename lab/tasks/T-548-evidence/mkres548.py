import hashlib, json, os, subprocess
ev=r'C:\111\herness\lab\tasks\T-548-evidence'; ui=r'C:\111\herness-ui-rs'
ucommit=subprocess.check_output(['git','-C',ui,'rev-parse','--short','HEAD']).decode().strip()
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
report=f'''# T-539-VISUAL-FINAL — offscreen-кадр окна «Подробности готовности комнаты» (T-548)

**Вердикт: PARTIAL** (herness-ui-rs commit `{ucommit}`: capture-хук `HERNESS_UI_READINESS_DETAILS=1`; два новых offscreen-кадра с открытым окном: `shot-1024x768-details.png` (png 1280×960, CSS 1024×768) и `shot-1280x720-details.png` (png 1600×900, CSS 1280×720); temp-home, без сети/deploy, gnu build rc0).

## Что видно на кадрах (read_image, read-only)
- **Окно «Подробности готовности комнаты»** отрисовано по центру сверху, заголовок читаемый, кнопка ✕ закрытия справа сверху.
- **Красная плашка** внутри окна: заголовок «Комната не готова» красным (BAD), фон DANGER_TINT, рамка DANGER_BORDER — красная правда видна.
- **Проблема и подсказка**: строка «• проверка комнаты (`python bin/build_room.py --check`) не прошла: …» и раздел «→ пересоберите образ комнаты: python bin/build_room.py --build …; затем «Проверить снова»». **Дефект, честно зафиксировано:** часть текста проблемы из WSL stderr выводится **кракозябрами** (например «AЂBЂCЅ?Ѕ5.», «ЀЎ>І4 … W s I / E _ A C C E S D E N I E D …») — это сырой вывод WSL/check_room с иной кодировкой (cp866/UTF-8 mismatch при стderr запуска), не связан с окном/вёрсткой; ссылка `https://github.com/microsoft/WSL/issues.` и строка «K»-словацкая текст тоже перемешаны. Требует отдельного фикса декодирования вывода `check_room` (не входило в T-548; не исправлял).
- **Кнопки** «Проверить снова» и «Закрыть» присутствуют, не обрезаны; в кадре 1280×720 окно не перекрывает критическое (сайдбар остаётся слева, сайдбарная плашка «Комната не готова» + Подробности + Проверить снова видны).
- В кадре 1024×768: сайдбар скрыт (как и раньше), верхний чип «комната: временно не готова» виден; окно с деталями открыто поверх ленты; строки композера «ввод активен · комната не готова…» видны.
- Текст внутри окна на 1024 CSS не обрезан по ширине окна; кнопки в пределах.
- Placeholder «Напиши сообщение…» на обоих кадрах яркий (фикс T-538 действует), но текст WSL-ошибки — кракозябры (см. выше).

## Хук и guard-тесты
- `HERNESS_UI_READINESS_DETAILS=1` (только env) открывает `readiness_details_open` при старте; `readiness_details_ui` сам проверяет `room Some(!ok)` и не показывает окно для ok/None. В кадре окно появилось при реальной детекции not-ready (temp-home, fast_readiness None → deep check → RoomCheck !ok).
- `bin-t548-guard.log`: `cargo test --bin herness-ui t548` — **1 passed** rc0 (hook gated env + not-ok); `bin-t547-reg.log`: t547 — **1 passed** rc0.

## Честные границы
- Два статических offscreen-кадра (delay 9000ms, temp-home, gnu debug build); не live CUA, кнопки на кадре не нажимались (клик-путь подтверждён harness T-547 ранее).
- Текст проблем комнаты в кадре частичко **кракозябры** — это реальный вывод WSL check_room, зафиксировано как отдельный дефект (не P1 окна; не исправлялся в T-548).
- Хук — dev/capture-only (env), не меняет production-поведение по умолчанию.
'''
rep=r'C:\111\herness\lab\reports\T-539-VISUAL-FINAL.md'; open(rep,'w',encoding='utf-8').write(report)
evid=[{"kind":"file","ref":"lab/tasks/T-548-evidence/shot-1024x768-details.png","sha256":sha(os.path.join(ev,'shot-1024x768-details.png'))},{"kind":"file","ref":"lab/tasks/T-548-evidence/shot-1280x720-details.png","sha256":sha(os.path.join(ev,'shot-1280x720-details.png'))},{"kind":"test","ref":"lab/tasks/T-548-evidence/bin-t548-guard.log","rc":0,"sha256":sha(os.path.join(ev,'bin-t548-guard.log'))},{"kind":"report","ref":"lab/reports/T-539-VISUAL-FINAL.md","sha256":sha(rep)},{"kind":"file","ref":r"C:\111\herness-ui-rs\src\app.rs","sha256":sha(r"C:\111\herness-ui-rs\src\app.rs")}]
res={"verdict":"PARTIAL","reason":"Capture hook HERNESS_UI_READINESS_DETAILS=1 opens readiness details window on start; two offscreen frames (CSS 1024x768 and 1280x720) show title, red DANGER_TINT panel «Комната не готова», problems/hints, Проверить снова + Закрыть, not clipped; guard t548 1/1 + t547 1/1 rc0. Found issue text from WSL check_room renders as mojibake in problem block (encoding bug of captured stderr — documented, not fixed). Static frames only, not live CUA.","evidence":evid,"limitations":"Static offscreen frames only (no live CUA clicks); problem text from WSL stderr mojibake is a separate encoding defect (not fixed in this task); capture hook is env-gated dev-only.","ui_evidence":"Visual: PASSED two offscreen frames shot-1024x768-details.png (1280x960 png, CSS 1024x768) and shot-1280x720-details.png (1600x900 png, CSS 1280x720): window title «Подробности готовности комнаты», red DANGER_TINT panel «Комната не готова», problems/hints, buttons «Проверить снова»/«Закрыть», not clipped; narrow window sidebar hidden but chip «комната: временно не готова» visible; placeholder bright (T-538). Defect seen: WSL stderr text renders as mojibake in problem line. Interaction: not run live (synthetic pointer path verified earlier in t547 harness); Usability: not run; live CUA not run — limitation. Report lab/reports/T-539-VISUAL-FINAL.md; tests bin-t548-guard.log 1/1 + bin-t547-reg.log 1/1 rc0; source herness-ui-rs/src/app.rs.","agent_impact":"no","agent_note":"не влияет: env-only capture-хук + отчёт визуальной проверки; production-поведение не менялось"}
json.dump(res,open(r'C:\111\herness\lab\tasks\T-548-result.json','w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('written',ucommit)
