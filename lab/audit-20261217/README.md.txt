# herness — audit bundle 2026-12-17

Снимок работы главного агента herness (goal D-92) за сессию 2026-12-16/17, подготовленный по прямому запросу владельца для внешних аудитов.

## Что внутри

- `LEAD-LOG.md` — журнал lead-циклов: что проверялось, какие решения приняты, evidence.
- `reports/` — зеркало `C:\111\herness-lab\reports` на момент сборки (включая G2-разбор, BUG-022 rubric decision, release-gate skip-отчёты, root/UI deploy evidence и E2E-логи).
- `UI-REVIEW.md`, `STATE.md`, `ISSUES.md` — снимки UI/состояния/дефектов из lab (включая T-184/T-191 sync).
- `ops/LEAD-CYCLE-PLAYBOOK.md`, `ops/LEAD-BACKLOG.md`, `ops/LEAD-CYCLE.md` — playbook и текущий пульс.
- `external-chats/LEDGER.md`, `LAST_CHECK.json`, `TASK-FIT.md` и `VERIFY/RECEIVED`-отчёты — журнал исследований Qwen/Mistral/DeepSeek и наши проверки (не полные стенограммы чатов).
- `MANIFEST-SHA256.txt` — SHA-256 всех файлов этого каталога (кроме самого манифеста).

## Связанные коммиты в основном репозитории

- `a692024` — T-196: canonical count-question instruction E-0197 (3 calls instead of 4), tests/evidence.
- `91385ef` — pointer fix для T-196 REPORT.
- `895f2cd` — T-195: count 4-call root cause и E-0197 candidate.
- `43645a1` — T-194: fresh-vs-warm, OPT-022/OPT-023.
- `9486be9` — T-193: controlled ABAB (no T-189 regression).
- `6e7ebf9` — T-192: idle rough-10 retest.
- `202af40` — T-191: UI docs sync after T-184.
- Task evidence и prereg лежат в `lab/tasks/T-*/evidence` и `lab/prereg/` в основном репозитории.

## Границы снимка

- **Не включены** личные входные сообщения/история `intake/`, active root/history/GUI/intake-состояние, ключи и секреты.
- **Не включены** полные стенограммы/архивы браузерных чатов и внешние research pack'и; в основном репозитории — только ledger и проверочные отчёты.
- Временные локальные изменения `research/outputs/link-check.txt` и `policy-diff.txt` (результаты сетевых/средовых прогонов) не являются выводами этой сессии и не включены в коммит.
- Это не релиз и не заявление production/G1; на момент снимка M1 (простой чат ≤4с warm) **NOT MET**, OPT-022/OPT-023 OPEN, самодификация — спецификация/следующий этап.
