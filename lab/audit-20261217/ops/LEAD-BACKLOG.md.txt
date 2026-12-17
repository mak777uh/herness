# LEAD-BACKLOG — что лид делает сам в цикле

Правило: в каждом lead-цикле после диспетчера/lead_cycle/inbound взять **один** конкретный пункт отсюда и сделать его (не отчёт ради отчёта). Выполненное — в LEAD-LOG.md; если пункт требует owner/active GUI — не делать, зафиксировать.

- [x] 23:24 — открыть Qwen через `mcp__browse__tabs new` (свой agent-tab, не вкладку пользователя), забрать EXT-005, проверить hashes/запустить checker; findings в VERIFY-20261216-2324.md.
- [x] 23:47 — проверить T-167/T-168 evidence и результат; T-167 PARTIAL (18 evidence), T-168 PASS (21 evidence), CI: 051772b success / 7ceb3e2 UI success, a00f903 root failure (T-169 assigned).
- [x] 23:57 — проверить T-165/T-166/T-169 evidence и UI deploy-preflight; hashes candidate/active проверены; решение: deploy ждёт owner-разрешения (active GUI PID 28424). См. reports/UI-DEPLOY-DECISION-20261216-2357.md.
- [x] 00:32 — вручную (без ожидания часового gate) запущена E2E-проба на temp 8792/8797 (lock): stamp 20261217-002857, 3/3 PASS; M1 PARTIAL (5.1/5.1с >4с), M2 PASS (21.3с/calls=4, answer 44); coverage обновлён. Deploy всё ещё ждёт owner.
- [x] 00:57 — owner разрешил deploy; T-177 PASS; UI d9d486e задеплоен: old PID 28424 → new PID 8048; hashes bb431d27…/f7d9a928…; active G1 3/3 PASS; lead_cycle OK; pending intake/history не изменились.
- [x] 01:00 — lead-цикл OK (fail0/warn0), CI 0ceb136 success; T-178/T-179 active; E2E hourly skipped (T-178 owns lock/rough-10); Qwen unchanged; UI deploy decision updated with fact/PIDs/hashes.
- [x] 00:02 — проверить T-171 decision: PASS, принят path B (host-side декомпозиция вне sealed); T-172 назначен herness-dev. Root fast снова FAIL после docs T-171 — нужен rebuild.
- [x] 00:17 — проверить T-170 PASS/T-172 PARTIAL; T-172: host splitter 20/20 tests, live 0/2 parent PASS (B1 truncated, B5 stall), OPT-021 OPEN; T-173 room-ui (UI preflight 6d1b6a1) и T-174 herness-dev (root rebuild/deep) назначены.
- [ ] Проверить, что Wave-2 public docs/issue #3 актуальны; при новых входящих — триаж.
- [ ] Проверить, что обе задачи агентов активны; если кто-то idle — назначить/создать независимую задачу.
- [ ] Если у Qwen/Mistral есть новый ответ — забрать/проверить (через browser tick; не дублировать).
