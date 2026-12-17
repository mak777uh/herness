from pathlib import Path

issues = Path(r"C:\111\herness-lab\ISSUES.md")
roadmap = Path(r"C:\111\herness-lab\ROADMAP.md")
text = issues.read_text(encoding="utf-8")

replacements = [
(
"| BUG-003 | P0 | Тёплый daemon стартовал уже после запроса; ask шёл через холодный boot; первый фидбек 22 с | warm.log 16:05:16 после ask 16:04:44; E-009 | task-37 (T37.2/D-67) | **IN_PROGRESS** (prestart/fallback в hotfix; не проверено G1) | G1 temp: `warm.log`, `run_start/phase`, first_feedback ≤0,5 с; повторить второй ask без boot |",
"| BUG-003 | P0 | Тёплый daemon стартовал уже после запроса; ask шёл через холодный boot; первый фидбек 22 с | warm.log 16:05:16 после ask 16:04:44; E-009; **G1 temp 20261217-165833** | task-37 (T37.2/D-67; task-37 остаётся in_progress по streaming/другим пунктам) | **CLOSED (17.12.2026)** — fresh temp G1 3/3 PASS calls1; task-1/2/3 warm.log: daemon ready 16:58:59, qemu_pid=10756, boot_ms=4500 до первого ask; first_feedback 36/28/27 мс; task-2/3 тот же pid, без повторного boot (warm_boot_ms=4500). | Критерий G1 temp выполнен; наблюдать warm-регрессии. |"
),
(
"| BUG-006 | P0 | CI gates auto: F-0106 неверный формат (id/поля) + broken-указатель на runtime `intake/done/...`; каскад bridge/closure/README | CI 49552018104 logs | task-37 | **IN_PROGRESS** (herness-dev чинит) | F-0106 по формату; ссылки в рамках baseline; зелёный CI run |",
"| BUG-006 | P0 | CI gates auto: F-0106 неверный формат (id/поля) + broken-указатель на runtime `intake/done/...`; каскад bridge/closure/README | CI 49552018104 logs; fix 8a3898c8; gates 50069713617 (HEAD 6353ab6e) | task-37 | **CLOSED (17.12.2026)** — 8a3898c8 оформил F-0106 по формату lab/failures и убрал runtime-указатель; текущий gates CI success (50069713617), `pointers.py --check` 0 problems. | — |"
),
(
"| BUG-007 | P0 | Полный G1/UI-аудит ещё не завершён; «всё работает» не доказано | CI/G1 pending; UI audit in progress | task-30/task-37/task-49 | **IN_PROGRESS** | G1 temp (3 базовых+rough), UI-AUDIT, сводный PASS/FAIL |",
"| BUG-007 | P0 | Полный G1/UI-аудит ещё не завершён; «всё работает» не доказано | G1 temp 20261217-165833 3/3 PASS calls1 strict44; rough 20261217-104709 9 PASS + 1 known blocked (rubric accepted 1/1); UI-AUDIT 15.12 UI-часть | task-30/task-37/task-54/task-49 | **OPEN (partial)** — temp G1/rough и UI-часть есть; gap: task-30/37/54 ещё in_progress; M1 PARTIAL (165833 3.3/3.5/5.3с, ≤4с не устойчиво; provider/rounds-bound), G2 E-0195 open; active/release G1 не завершён; UI-AUDIT N/A: real stream T37.3, bridge-off, интерактивные клики, Goal/Continuous, task-6/14/15/41/48, память. «Всё работает» не заявлять. | Полный active/release G1 + G2 + оставшиеся N-A. |"
),
(
"| BUG-009 | P2 | Режимы/композер/история task-6/14/15 не завершены; полный UI-аудит режимов не закрыт | queue statuses; room-ui audit | task-6/14/15/49 | **IN_PROGRESS** (UI-аудит завершён 15.12; task-6/14/15 остаются) | UI-AUDIT PASS/FAIL/N-A по всем режимам; G3 |",
"| BUG-009 | P2 | Режимы/композер/история task-6/14/15 не завершены; полный UI-аудит режимов не закрыт | queue statuses; UI-AUDIT-20261215T1808Z ux_debts | task-6/14/15/49 | **OPEN** — task-6/14/15 в queue.json остаются in_progress; UI-AUDIT завершил UI-часть 15.12, но ux_debts: task-6 e2e вложений/vision, реальные Goal/Continuous, таймер, смена модели/effort, streaming-шаги; task-14 host-tool/live-архив/доска; task-15 память/компакция/меню провайдеров/e2e; полный UI-аудит режимов/G3 не закрыт. | Закрыть task-6/14/15 + e2e/G3. |"
),
]
for old, new in replacements:
    assert text.count(old) == 1, old[:80]
    text = text.replace(old, new)

note = """

## T-283 — аудит старых BUG-003/006/007/009 (17.12.2026)

- **BUG-003 CLOSED:** fresh temp G1 `20261217-165833` 3/3 PASS calls1 strict count 44; warm prestart `task-1/2/3-warm.log` all `daemon готов 16:58:59, qemu_pid=10756, boot_ms=4500` before first ask; first_feedback 36/28/27 мс; task-2/3 same pid, no reboot (`warm_boot_ms=4500`). G1 temp criterion satisfied; task-37 stays in_progress for streaming/other items.
- **BUG-006 CLOSED:** commit `8a3898c8` formatted F-0106 per lab/failures and removed runtime intake/done pointer; current `gates` CI run `50069713617` at HEAD `6353ab6e` success; `bin/pointers.py --check` reports 0 problems.
- **BUG-007 OPEN (partial):** temp G1 `20261217-165833` 3/3 PASS calls1 strict44 (3.3/3.5/5.3с, first_feedback 36/28/27мс) and rough-10 `20261217-104709` 9 PASS + 1 known blocked (rubric accepted 1/1), UI-AUDIT UI-часть 15.12 exists; exact gap: task-30/37/54 still in_progress, M1 PARTIAL (≤4с not consistently met; provider/rounds-bound), G2 E-0195 open, active/release G1 not complete, UI-AUDIT N/A (real stream T37.3, bridge-off, interactive clicks, Goal/Continuous, task-6/14/15/41/48, memory). No «всё работает» claim.
- **BUG-009 OPEN:** task-6/14/15 remain in_progress in `queue.json`; UI-AUDIT-20261215T1808Z ux_debts lists task-6 attachments/vision e2e, real Goal/Continuous rounds, timer, model/effort, streaming steps; task-14 host-tool/live archive/board; task-15 memory/compaction/provider menu/e2e; full modes UI audit/G3 not closed.
- **BUG-014 production remains OPEN** (unchanged): T-280 backend + T-281 opt-in startup hook are offline/temp-tested only; active root activation/verification owner-gated. No code/runtime/active changes in T-283; read-only audit + ISSUES/ROADMAP docs.
"""
if "## T-283 — аудит старых BUG-003" not in text:
    text = text.rstrip() + note
issues.write_text(text, encoding="utf-8")

rt = roadmap.read_text(encoding="utf-8")
r = [
("# ROADMAP — волны и порядок работ (goal-review 17.12.2026, 09:18 МСК)",
 "# ROADMAP — волны и порядок работ (обновлено 17.12.2026 после T-283)"),
("- Аудит 17.12 (P0/P1/P2) в основном закрыт: T-254 send outcomes/без повтора после possibly_sent; T-255 BUG-022 человеческое сообщение; T-257 канонический путь цитат и per-citation; T-262 полный digest/EOF; T-264 strict-only-number (OPT-024); T-265 null/duplicate; T-266 B1 slots opt-in; T-267 финализация execution/delivery/telemetry; T-272 явные релизные семейства/CI SHA.",
 "- Аудит 17.12 (P0/P1/P2) в основном закрыт: T-254 send outcomes/без повтора после possibly_sent; T-255 BUG-022 человеческое сообщение; T-257 канонический путь цитат и per-citation; T-262 полный digest/EOF; T-264 strict-only-number (OPT-024); T-265 null/duplicate; T-266 B1 slots opt-in; T-267 финализация execution/delivery/telemetry; T-272 явные релизные семейства/CI SHA; T-274/T-277 finalization visibility + BUG-023 ro,noload; T-278/T-279 B1 slot audit + opt-in prompt/adapter (live held-out HOLD); T-280/T-281 BUG-014 orphan backend + opt-in room_ui hook (default off; production open); T-282 OPT-025 observation (extra model tool round, not regression)."),
("1. **M1 ≤4 с / G2 E-0195 — PARTIAL, не закрыт.** Свежий периодический E2E `20261217-080039`: 3/3 PASS, strict `44`, `привеь` 6.0с, `стих` 5.9с, count 7.1с, calls 1/1/1.",
 "1. **M1 ≤4 с / G2 E-0195 — PARTIAL, не закрыт.** Свежий периодический E2E `20261217-165833`: 3/3 PASS, strict `44`, `привеь` 3.3с, `стих` 3.5с, count 5.3с, calls 1/1/1, first_feedback 36/28/27 мс; rough-10 `20261217-104709`: 9 PASS + 1 known blocked (rubric accepted 1/1)."),
("2. **G1/rough/active и релизный gate.** После блока T-254…T-272 свежих G1/rough-10/active-приёмки нет; stable full bundle не публиковался (v0.2.1 остаётся stable, ui-v0.2.6 — UI stable). Публикация только по release-gate (CI+G1/G2/rough+active, verify_release после).",
 "2. **G1/rough/active и релизный gate.** Свежие temp G1 `20261217-165833` (3/3 PASS) и rough-10 `20261217-104709` (9 PASS + 1 known blocked, rubric accepted) есть; активная/релизная приёмка G1 не завершена, stable full bundle не публиковался (v0.2.1 stable, ui-v0.2.6 UI stable). Публикация только по release-gate (CI+G1/G2/rough+active, verify_release после)."),
("4. **BUG-014 OPEN** (orphan-recovery/active intake не трогать без owner-guard); recovery task-59 — первый P1 после P0.",
 "4. **BUG-014 production OPEN** — T-280 orphan-recovery backend + T-281 opt-in room_ui startup hook (env/flag, default off) готовы и temp-tested; активация/проверка на active root не выполнена, owner-gated; orphan-recovery/active intake не трогать без owner-guard; recovery task-59 — первый P1 после P0."),
("5. **CI/root:** gates `6c71f22` success; root/lead OK; HEAD `6c71f22b`. Root/образ пересобран после последних правок; проверять перед релизом.",
 "5. **CI/root:** на момент аудита T-283 gates CI `50069713617` success, HEAD `6353ab6e`; active root/GUI T-280…T-282 не деплоились, перед релизом проверить root fast/deep и актуальный HEAD."),
("- **E-0208 B1 5+5** — opt-in валидатор работает (E1..E10 34/34, synthetic 9→1), но реальная held-out приёмка не измерена; не расширять rollout без неё.",
 "- **E-0208 B1 5+5** — opt-in валидатор работает (E1..E10 34/34, synthetic 9→1), T-278 HOLD: live held-out не заявлять; T-279 добавил opt-in prompt contract + host slots adapter (offline, default unchanged), нужен новый sealed prereg + unseen held-out; rollout не расширять."),
("`queue.json` (updated 17.12) → `QUEUE.md` (build_lab.py). Верх: task-37 (M1, in_progress; provider-bound), task-30/53/54 (G1/G2/ops), task-59 (recovery P1), task-76/42/43 (self-mod, после recovery), task-28/45/46/40/47 (P1). Точный порядок и причины — в queue.json/QUEUE.md; новые audit-задачи T-254…T-272 завершены.",
 "`queue.json` (updated 17.12) → `QUEUE.md` (build_lab.py). Верх: task-37 (M1, in_progress; provider-bound), task-30/53/54 (G1/G2/ops), task-59 (recovery P1), task-76/42/43 (self-mod, после recovery), task-28/45/46/40/47 (P1). Точный порядок и причины — в queue.json/QUEUE.md; новые audit-задачи T-254…T-282 завершены (T-283 — аудит ISSUES)."),
]
for old, new in r:
    assert rt.count(old) == 1, old[:100]
    rt = rt.replace(old, new)
roadmap.write_text(rt, encoding="utf-8")
print("ISSUES and ROADMAP updated")
