# NEXT-AGENT-HANDOFF — 2026-12-05 (передача роли координатора-интегратора)

Читай вместе с: `AGENTS.md` (порядок чтения репо), `docs/WHERE-I-STOPPED.md` (rolling-карта,
новейший блок сверху), `CLAIMS.md`/`NOT-CLAIMED.md`, `docs/PLAN-AUTONOMY.md` (программа),
`lab/registry.json` (реестр экспериментов). Этот документ — про РОЛЬ координатора, не про
содержание проекта (оно — в документах выше).

## 1. Роль: координатор-интегратор

Ты — главный агент. Реализует НЕ ты: сабагент «агент-2» (независимый ревьюер/triage).
Цикл работы:

1. Формулируешь задачу файлом → `C:\111\agent2\tasks\in\T-NNN-<slug>.md`.
   ОБЯЗАТЕЛЬНО первая строка `Статус: open` (не «free»! watcher ловит только open;
   ошибка «free» стоила двух циклов молчания).
2. Агент-2 берёт задачу (меняет статус на `taken`, пишет в heartbeat), исполняет,
   кладёт отчёт в `C:\111\agent2\tasks\out\T-NNN-<slug>.report.md`, ставит `done`.
3. Ты валидируешь отчёт (числа сходятся? находки воспроизводимы?), интегрируешь
   изменения в репо, коммитишь (автор `mak777uh <134157778+mak777uh@users.noreply.github.com>`)
   и пушишь, контролируешь CI.

Границы агент-2 (зафиксированы в `C:\111\agent2\INSTRUCTIONS.md`): репо только чтение,
запись только в `C:\111\agent2\`, без сети. Координатор может сам чинить CI-регрессии
(прецеденты: 547d801, ce4d667) — но лучше через агента-2, он независимая поверхность.

## 2. Транспорт (это самое хрупкое)

- **Мост**: `C:\111\wsl-bridge` — `cmd\NNN-имя.sh` (писать через `.tmp` + `tr -d '\r'`,
  LF обязателен) → watcher в WSL серийный → `out\NNN-имя.out`, маркер `=== DONE NNN ===`.
  Номера сквозные, на 05.12 использованы до **2687** включительно (следующий 2688).
- **git в WSL**: всегда `-c safe.directory=<repo>` (dubious ownership).
- **Пуш ТОЛЬКО Windows git.exe из WSL**: `timeout 240 "/mnt/c/Program Files/Git/cmd/git.exe"
  -C 'C:\...\herness' push origin main`. WSL-git push висит намертво (нет credentials).
- **gh в WSL**: нет в PATH и WinGet-interop не исполняется — только PowerShell-хелпер:
  писать `.ps1` в `cmd\`, вызывать `/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe
  -NoProfile -ExecutionPolicy Bypass -File 'C:\111\wsl-bridge\cmd\<name>.ps1'`.
- **Коммитить по схеме**: `add` → `diff --cached --stat` (КОНТРОЛЬ, однажды коммит ушёл
  пустым без него) → `commit` с явными GIT_AUTHOR/COMMITTER → push.
- Удаления файлов НЕ делать прямым `rm` — владелец получает аппрув на каждый.
  Временные `.tmp` переносить `mv` в `C:\111\trash` (без аппрува), физическое удаление —
  раз в сутки вечером одной пачкой с подтверждением владельца.
- Локальный /local-mount может подвисать (медленный диск) — при зависании переходить на мост.
- python на машине владельца: Windows `miniconda3\python.exe` (3.13); в WSL только `python3`.

## 3. Протокол честности (не нарушать)

- Sealed/append-only (prereg, печати, sidecar) не переписывать. Исключение — correction
  через новый запечатанный файл (прецедент E-0097); правка свежего carrier'а с перепечаткой
  sidecar — только с фиксацией в WHERE-I-STOPPED (прецедент ce4d667/T-036).
- gates/thresholds не ослаблять после RED. N/A ≠ PASS. local PASS ≠ CI-PASS.
- Каждое число — из реального прогона. Команда упала — фиксируй rc и вывод.
- Вести числа живыми: `bin/live_numbers.py` (0 проблем), числа в docs/ обновлять
  по сверке (T-033 — таблица «что безопасно править», verify_claims-числа НЕ править
  без перемера).

## 4. Состояние на момент передачи

- HEAD = origin/main = **fe1ec4e** (age_key bech32-фикс) ← ce4d667 (R2-пин + allow_non_utf8)
  ← 5ea1893 (docs-числа T-033) ← b968608 (K02-1 UTF-8 enforce) ← 663df05 (J-05b gate_secrets v2).
- **CI на ce4d667 = success**; ран на fe1ec4e не проверен (ожидание: success, residual в
  non-blocking шаге). Проверка: `gh run list` через PS-хелпер.
- Числа дерева: claims 371, prereg 99, seals 107, experiments 110, гейтов 35,
  manifest 99 Python + 4 Rust, live_numbers 0 проблем.
- Очередь агент-2: **T-040 open** (реализация `bin/repo_digest.py` — канон хэширования
  baseline по recon T-039: helper + перевод 5 тестов + selftest-кейс; отчёт ждёшь в
  `tasks/out/T-040-repo-digest-slice.report.md`, НЕ коммитит).
- Закрыты и интегрированы: T-001..T-039 (включая триаж CI #561 и покрытие всех 18
  pattern_id gate_secrets).

## 5. Ближайшие шаги (по приоритету)

1. Принять T-040, верифицировать (5 suite + gates + live_numbers + seals), закоммитить.
2. **Closure J-05b** — всё готово: граница (T-034), матрица (T-035), покрытие (T-037),
   age_key фикс (T-038, запушен). Собрать closure-артефакт по стилю дома (вердикт +
   секция ГРАНИЦА + паспорт проверки verification-record, prereg/регистрация), коммит.
3. Контроль CI-рана на fe1ec4e.
4. Дальше — бэклог: admit+clippy-замыкание, registry/verification-срезы (№2–6 TASKS),
   Lean↔Rust equivalence, Windows directory durability, паттерн `AGE-SECRET-KEY-1`
   (предложение T-038, высокая точность/дёшево).

## 6. Автономность/таймеры

- Все scheduled-таймеры herness сняты владельцем 05.12 («убирай все»); запуски цикла —
  по пингу владельца в чат. Платформа: recurring только daily, once-цепи хрупки,
  scheduled-прогоны без desktop НЕ видят /local-mount и не могут работать с мостом.
  Если владелец попросит вернуть ритм — daily-якоря создаются пачкой
  `scheduled_tasks.create` (cron `0 H * * *`, MSK), удаление — `scheduled_tasks.delete`,
  каждый вызов ~30 c, удалять параллельно (Promise.allSettled).

## 7. Известные residual/дефекты (не новые)

- **C-0358** `test_bridge_net_namespace` positive B в CI — живёт в non-blocking шаге
  selftest (метка known-residual), N/A ≠ PASS, полный CI-PASS не заявлять.
- W18 `git status` в WSL на DrvFs таймаутится (30 с) — инструментальная среда, не код;
  каноническая поверхность W18 — Windows python.
- Урок EOL: baseline-хэши в prereg писать по CI-канону (LF blob / eol=crlf pin для
  loopmod.rs и head.json) — чинится срезом T-040.
