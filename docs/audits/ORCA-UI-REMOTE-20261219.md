# ORCA: UI/UX & REMOTE/MOBILE — deep dive + adoption product review (T-471, executor-research)

Дата: 2026-12-19. Pinned `stablyai/orca@a897b7b6541ec3511bd7cd82026a711f486ceb84`. Метки: **CODE** — прочитан pinned файл/док (копии в `lab/tasks/T-471-evidence/raw/`, sha256 рядом); **TEST** — есть тесты в дереве (не запускались); **REPORTED** — документация; **UNKNOWN** — не проверялось. Живой Orca/Chrome/аккаунты/ключи не запускались; скриншоты из docs не скачивались (только пути и описания).

## 1. UI/UX (desktop) — REPORTED/CODE-имена
- **Renderer**: `src/renderer/src/components` 11 555 файлов, lib 1 504, store 1 162, runtime 818, hooks 220, web 134, app-shell 123, diagnostics 34, i18n 31, attention 30, ssh 17 (CODE-имена дерева).
- **Appearance/темы**: `src/renderer/src/app-shell/appearance/` — `document-theme.ts`, `terminal-app-theme.ts`, `plugin-theme-tokens.ts`, `plugin-theme-contrast-rules.ts`, `theme-accent-*`, `theme-background-video.test.ts` (CODE-имена) → дизайн-система с токенами и contrast-правилами для плагин-тем; i18next локализация; `lint:design-system`-скрипт.
- **Tabs/panes/splits** (REPORTED `model/tabs-panes-splits.mdx`): вкладки группируются в панели; панели делятся на layout (drag tab к краю → split), terminals/editors/diffs/browser tabs, pinned boundaries, tab groups across worktrees. Цель — «watch multiple agents work without losing context».
- **Chat UI / native-chat** (REPORTED `mobile.mdx`+`agents/native-chat`): читаемый транскрипт, composer, permissions/questions, image attachments — «same idea as desktop's Chat UI».
- **Quick Open / omnibox** (REPORTED `model/quick-open.mdx`): Cmd-P Quick Open, new-tab omnibox, Worktree Jump Palette.
- **Session restore** (REPORTED `model/session-restore.mdx`): rehydrate every open worktree, terminal split, scrollback in each pane, focused tab — «session that survives restart» (видео `/docs/videos/session-that-survives-restart.mp4`).
- **Notifications** (REPORTED `notifications.mdx`): «Orca runs agents, not just terminals… knows when an agent actually finishes versus paused» — agent-finished pings (working→idle), persistent bell, mark unread, per-workspace mute, per-machine filters, custom sounds, disable mobile push per host, macOS Dock badges.
- **Activity inbox** (REPORTED `activity.mdx`): experimental Activity inbox; interplay with notifications.
- **Markdown editor** (REPORTED `editing/markdown.mdx`): slash menu, callouts, internal links, search, review annotations, front matter, tables, TOC.
- **Accessibility**: явных a11y-документов в выборке нет → **UNKNOWN** (есть contrast-rules для тем и design-system lint).

## 2. Mobile (REPORTED `mobile.mdx`, `android-apk.mdx`)
- Companion app (Orca Mobile; Android APK страница): **Agents tab** — агенты по всем подключённым десктопам, mark read/clear, статусы working/done/waiting on input; worktrees со всех hosts в одном view (local + remote Orca servers, SSH host health).
- **Pairing**: desktop pairing code (секрет), mobile «Pair»/deep link; предпочтительно Orca Relay (sign-in требуется только для Relay), LAN address picker — опция.
- **Chat UI на мобиле**: transcript/composer/permissions/questions/image attachments; default terminal до выбора Chat UI; per-session переключение.
- **Quick Commands**: общий сохранённый список с desktop, двусторонняя синхронизация; Terminal Command / Agent Prompt; scope global/project; «desktop host enforces…» (REPORTED).
- **Session tabs mobile**: sidebar по статусам need you/working/idle; Source Control, Files, Checks, New tab; bulk close skip dirty markdown (нет save prompt).
- **Account switcher**: как в десктопном status bar, inline usage для неактивных, reset countdowns; switching переключает на paired desktop; usage-limit card → switch account and continue.

## 3. Remote / multi-device / sync (REPORTED/CODE-имена)
- `mobile/` (4 508 файлов: app, plugins, rpc-foundation, web-entry, fastlane, modules), `cloud/` (408: relay app, cloud-database packages, connector-contract), `native/` (157), `src/renderer/src/ssh/`, `ssh2` dependency, `src/renderer/src/web/`.
- Remote worktrees (`recipes/remote-worktrees.mdx`): Setup/Run/Disconnects (23 строки — детали кратки); parallel agents (`recipes/parallel-agents.mdx`).
- Протоколы relay/rpc/multi-device/offline sync подробно не читались → **UNKNOWN** (только имена файлов rpc-foundation, relay telemetry regional-rehome).
- Безопасность: pairing code — секрет; Relay sign-in; Our `ORCA_BACKGROUND_LAUNCH=1` / no focus policy (AGENTS.md, T-470).

## 4. Adoption plan (для Herness UI / herness-ui-rs) — что взять
| # | Идея Orca | Куда в Herness | Приоритет | Риск/лицензия |
|---|---|---|---|---|
| 1 | **Agent status model** working/done/waiting-on-input + finished vs paused (notifications) | herness-ui-rs attention/status, task board badges | P1 | идея, clean-room; MIT атрибуция при копировании |
| 2 | **Session restore** (worktrees/panes/scrollback/focused tab) | herness-ui session persistence (ср. T-391 corrupt state) | P1 | код не копировать целиком; JSON-модель состояния |
| 3 | **Tabs/panes/split layouts + pinned boundaries** | UI layout | P2 (зависит от текущей модели) | низкий |
| 4 | **Activity inbox / notifications** (per-workspace mute, mark unread, finished pings) | Herness inbox/attention (T-370/T-372 уже есть control/noise) | P1 | переосмыслить; без чужой телеметрии |
| 5 | **Markdown editor affordances** (slash menu, TOC, review annotations, callouts) | compose/evidence preview | P2 | низкий |
| 6 | **Mobile companion** (Agents tab, Chat UI, Quick Commands, account switcher) | НЕТ мобильного клиента у Herness; не тащить Expo-стек | P2/не сейчас | большой объём; отложить |
| 7 | **Quick Open / omnibox / worktree jump** | UI поиск по задачам/файлам | P2 | низкий |
| 8 | **Theme tokens + contrast rules для плагин-тем** | plugin themes Herness | P1 | хорошая идея для plugin API |
| 9 | **i18n** (i18next) | Herness UI локализация | P2 | библиотека — наша альтернатива |
| 10 | **Who can ask / bot statuses** в мобильном списке | см. T-468 §9/§10 | P1 (только идеи) | не копировать cloud |
| НЕ брать | Electron renderer целиком, mobile app, cloud relay, телеметрию, бренд, default Full access | — | — | — |

## 5. Licenses / attribution
Orca — MIT License © 2026 Lovecast Inc. (LICENSE, pinned); при заимствовании кода — сохранить copyright notice и лицензию (файл NOTICE/благодарности в Herness); UI-идеи/паттерны переосмыслить clean-room. Логотипы/медиа из docs/assets (feature-wall, readme-features) — не копировать в Herness без необходимости, они под MIT как часть репо, но бренд Orca чужой.

## 6. Границы / UNKNOWN
- Прочитаны 10 MDX-доков (mobile, notifications, session-restore, tabs-panes-splits, markdown, remote-worktrees, android-apk, activity, parallel-agents, quick-open) — REPORTED-факты; скриншоты/видео не скачивались и не смотрелись.
- Код renderer/mobile/cloud не читался кроме имён из tree.json; тесты не запускались; реального UI/эмулятора/браузера/аккаунтов не было. Подробные remote/rpc/relay протоколы — UNKNOWN.
