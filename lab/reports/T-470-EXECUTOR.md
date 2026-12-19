# T-470 — ORCA architecture & code deep dive (executor-research)

Дата: 2026-12-19. Verdict: **PARTIAL** (read-only срез кода). Object: `stablyai/orca` @ `a897b7b6541ec3511bd7cd82026a711f486ceb84`. Полный отчёт: `docs/audits/ORCA-ARCHITECTURE-20261219.md` (уже записан).

- Стек: Electron/TypeScript (main 19 302 / renderer 15 728 / shared 5 734 / cli 820), mobile (4 508), cloud (408), native Rust (157); pnpm 12.18.0, v1.4.214, 49 091 blobs, 7 671 `.test.` файлов (не запускались).
- Агенты: ACP-слой (`src/main/acp/`, 432 файла) + диалекты провайдеров (Claude Code/claude-agent-sdk, Codex, Grok, Antigravity/Agy, OpenCode, Cursor, Droid, Cline); bounded stdio write queue (`AcpWriteQueue extends ProviderStdioWriteQueue`, maxBytes); agent-hooks tool-call reader; MCP CLI; plugins (T-469); bots/runtime/daemon.
- Безопасность (CODE): permission modes reconciliation; deferred permission hooks; scratch-edit approval boundary (strict realpath containment, `.git/.ssh` sensitive, `write_file/patch` only); provider billing refusal without timer reset.
- AGENTS.md: CI всё на push; `ORCA_BACKGROUND_LAUNCH=1`, никогда не фокусить окна; запрет raw `tsc`.
- Сравнение с Herness и рекомендации (в отчёте §6): брать scratch-edit containment, provider error dialects, bounded queues, `check:changed`; наш T-461 lease соответствует capability-модели; стек/ACP/MCP сейчас не переносить.
- Границы: прочитано 10 файлов кода + README/AGENTS/package.json/tree; agent loop/memory/context compaction и provider auth — UNKNOWN; runtime не запускался; ключи не использовались.

Evidence: `lab/tasks/T-470-evidence/raw/` (tree.json + прочитанные файлы), sha256 в `raw-sha256.json` и `summary.json`.
