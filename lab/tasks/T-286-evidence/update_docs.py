from pathlib import Path

p = Path(r"C:\111\herness\docs\RECOVERY.md")
s = p.read_text(encoding="utf-8")
note = """

## 11. T-286 — recovery launcher foundation (first bounded slice; temp-only, not deployed)

**Статус:** добавлен host-level launcher foundation `core/recovery_launcher.py` + `bin/recovery_launcher.py`: детерминированный pre-launch выбор **L0 normal / L1 safe-mode / L2 rescue** по root/acc.img, существующим safe-mode/watchdog, UI state/LKG и enabled declarative module manifests/digest. `plan` — read-only; `apply` только включает защитный safe-mode флаг при L1 и пишет `ui_home/data/launch-decision.json`; процесс/UI/room/QEMU не запускает, safe-mode не снимает, watchdog/LKG не сбрасывает, owner-gated restore не обходит, повторов/циклов нет. Битый state/extension/enabled-файл/повреждённый watchdog → L1; отсутствие root/acc.img/ui-home → L2. Выход: 0/10/20. Восстановление state/image, снятие safe-mode, reset watchdog и disable-extension остаются owner-gated через break-glass/rescue.

**Проверено (temp):** `tests/t286_recovery_launcher_cases.py` 18/18; `tests/recovery_cases.py` 32/32; `tests/t273_recovery_check_cases.py` 14/14; `tests/test_contracts.py` 90/90. Активный root/GUI не трогались, deployment не выполнялся, T-286 — только foundation.

**Остаётся (не закрыто):** реальный внешний launcher exe/интеграция с UI/room-процессом и restart/reload; Windows Task Scheduler/service + защищённый state path + live health loop; signed staged update/multi-version LKG; immutable protected audit/trust boundary; live QEMU/room fault injections; active/G1/owner acceptance. R1/R2 покрыты только host-level launcher decision (safe-mode/LKG/extension fixtures), не production/G1.
"""
if "## 11. T-286 — recovery launcher foundation" not in s:
    s = s.rstrip() + note + "\n"
p.write_text(s, encoding="utf-8")
print("docs/RECOVERY.md updated", len(s))
