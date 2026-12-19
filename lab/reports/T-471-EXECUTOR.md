# T-471 — ORCA UI/UX & remote/mobile deep dive (executor-research)

Дата: 2026-12-19. Verdict: **PARTIAL** (docs-level). Pinned `stablyai/orca@a897b7b6541ec3511bd7cd82026a711f486ceb84`. Полный отчёт: `docs/audits/ORCA-UI-REMOTE-20261219.md` (уже записан).

- Прочитаны 10 pinned MDX документов (копии в `lab/tasks/T-471-evidence/raw/`, sha256 в `raw-sha256.json`): mobile, notifications, session-restore, tabs-panes-splits, markdown, remote-worktrees, android-apk, activity, parallel-agents, quick-open. Факты — REPORTED.
- Desktop UI: renderer 15 728 файлов (components 11 555, lib 1 504, store 1 162), appearance-токены/contrast rules для плагин-тем, i18next, tabs/panes/splits, session restore, notifications (agent-finished vs paused, per-workspace mute, custom sounds, Dock badges), experimental Activity inbox, markdown editor (slash menu, callouts, TOC, review annotations).
- Mobile: Agents tab по всем hosts, pairing code/Relay, Chat UI (transcript/composer/permissions/questions/images), Quick Commands синхронизированы с desktop, session tabs sidebar, account switcher с usage/reset countdowns.
- Remote: mobile/ 4 508, cloud/ 408 (relay, cloud-database, connector-contract), native/ 157, ssh/, ssh2; подробные rpc/relay/синхронизация — UNKNOWN.
- Adoption table (§4 отчёта): P1 — agent status model, session restore, inbox/notifications идеи, theme tokens/contrast rules; P2 — tabs/panes, markdown редактор, Quick Open, i18n, mobile companion (не тащить Expo-стек); НЕ брать — Electron renderer, mobile app, cloud relay, телеметрию, бренд, default Full access. Лицензия MIT © 2026 Lovecast Inc. — атрибуция при копировании, идеи clean-room.
- Границы: скриншоты/видео не скачивались и не смотрелись; renderer/mobile/cloud код не читался (кроме имён дерева); тесты не запускались; реального UI/эмулятора/аккаунтов не было; a11y и remote-протоколы — UNKNOWN.

Evidence: `lab/tasks/T-471-evidence/` (raw docs + raw-sha256.json + summary.json), `lab/reports/T-471-EXECUTOR.md`, `lab/tasks/T-471-result.json`.
