# Lead-решение по UI deploy (2026-12-16 23:57 MSK)

## Проверенные факты

- T-165 PASS (13 evidence): root readiness восстановлена; после T-168 docs readiness снова требовала rebuild — T-169 PASS (15 evidence), CI a00f903 success; текущий lead-cycle: root fast OK.
- T-166 PASS (16 evidence): deploy-preflight на UI 928b011; candidate exe/CLI собраны в `C:\Users\Admin\herness-ui-t166-candidate\`.
  - candidate UI sha256 `D1308D6D...F71AC51`, size 28,914,580;
  - candidate CLI sha256 `2C52CE21...167001`, size 21,750,518.
  - active UI/CLI hashes: `532C0F17...720832` / `96E3B72C...926196` (старые); active GUI PID 28424 не трогали.
- T-169 PASS: root/C-0147 fixed; CI a00f903 success; 7f94853 (T-169) in progress at time of check.
- T-170 active (room-ui): UI a11y follow-up; UI repo currently 7ceb3e2 (T-168), CI success. UI deploy remains stale.
- Deploy не выполнялся; active hashes не менялись.

## Решение

**Deploy не запускаю без явного owner-разрешения**: активный GUI PID 28424 используется (active exe не должен подменяться под работающим окном); это owner-gated действие. T-166 candidate готов и проверяем; после разрешения владельца:
1. дождаться окончания T-170/любых UI-изменений и CI UI success;
2. остановить/перезапустить GUI по согласованному active-guard (сохранив intake/history/state);
3. установить candidate UI/CLI (сверить SHA), проверить запуск/чат/ask-user; зафиксировать hashes до/после;
4. только затем E2E/G1/rough и release gate.

**Статус:** ожидает owner-решения на deploy; никаких публикаций/тегов.

## Обновление 00:23: T-173 (актуальный candidate)

- T-173 PASS (deploy-preflight, deploy не выполнялся): UI HEAD `6d1b6a1`, CI `49905228827` success; lib 138/138, bin 4/4, cargo check/build ok.
- Новый candidate: `C:\Users\Admin\herness-ui-t173-candidate\herness-ui.exe` sha256 `b4908a5553e774cc3f2cd384b6356ef476438987d4c515eac936209e0164d333` (size 28 941 107); `herness-cli.exe` sha256 `3c02e023fec1c261fc51ef4b016dc2772dffe9f1a672946fae3f60ddb8486be1` (size 21 756 098).
- Old T-166 candidate (`928b011`) не использовался. Active exe остаётся старым (UI `532c0f17…`, CLI `96e3b72c…`), active GUI PID 28424 не тронут; temp screenshots T-173; CUA manual не выполнялся.
- **Решение без изменений:** deploy только после явного owner-разрешения на остановку/перезапуск active GUI; после T-174/root readiness; без тегов/публикаций.

## Факт 00:56–00:57: owner разрешил, deploy выполнен

- Владелец явно разрешил deploy и перезапуск active GUI (и подтвердил: разрешено всегда).
- T-177 PASS (UI d9d486e; candidate UI sha256 `bb431d277509fcc757a5c3750da6e4de6d490710e6e8c972fc73d59d5fc5e983`, CLI `f7d9a928c0b67e4c98c652ed347acad5dcaad0831294c5d2dcec497692c13d1d`).
- Active-guard: stream done/old, no accept-run, lock free; old GUI PID 28424 stopped; new GUI **PID 8048**; pending intake sha256 `098fe9eb…` and history hash unchanged. Logs: `ui-deploy-20261217-005618-{before,after}.json`, `deploy-t177-20261217.log`.
- Active G1: 3/3 PASS (h-count 23.7с, poem 7.06с, привеь 6.5с); `lead_cycle` OK (00:57). T-175 PARTIAL — M1 ≤4с not met; preflight fix 1115→296ms; rough-10/G2 — T-178, G3 — T-179. CI 0ceb136 success; 32e424a cancelled by T-177 push.
