# ts-skills vendored for herness (T-513)

Источник: https://github.com/the-shop/ts-skills, pinned commit `57f533b0537e3c2957b05268c2c7d0a7d73ff985` (дерево прочитано через GitHub API 2026-12-19).
Лицензия upstream: MIT + NO CLAUDE (MITNC-1.0), SPDX `LicenseRef-MITNC-1.0`, Copyright (c) 2026 The Shop / contributors — текст сохранён в `skills/ts-skills/LICENSE` (без изменений).
Наш корневой `LICENSE` тоже MITNC-1.0 (коммит 8a7ed7bf), так что распространение совместимо при сохранении уведомления и Section 2 (NO CLAUDE EXCLUSION). Альтернативные лицензии не добавлялись; никакие файлы upstream не редактировались (только вендоринг as-is + этот note).

## Что вендорено (19 файлов, 62 361 байт)
- `skills/ts-skills/README.md`, `skills/ts-skills/LICENSE` — оригинальная атрибуция.
- 8 навыков: `ts-context`, `ts-elon`, `ts-handoff`, `ts-plan`, `ts-review`, `ts-rootcause`, `ts-think`, `ts-verify`
  — каждый: `SKILL.md` (YAML frontmatter + один TOON-блок маршрутизации, 136–148 слов) и `reference.toon` (2 938–6 200 байт, полная процедура).
- `skills/ts-skills/ts-handoff/merge_facts.py` — Python-утилита слияния фактов по ключам (для handoff-навыка).

## Как это использовать агенту herness
- Скилл выбирается по `description` из `SKILL.md`; читать `reference.toon` нужно только когда навык выбран (см. `read: "reference.toon"` в routing-блоке). Не предзагружать остальные — это и есть экономия контекста (TOON-справки компактнее markdown).
- Ставить навык в рабочую папку агента (напр. `~/.agents/skills/<name>/` или соответствующую директорию skills выбранного агента) либо читать напрямую из `skills/ts-skills/<name>/`. Файлы навыка должны лежать вместе (`SKILL.md`, `reference.toon`, а для `ts-handoff` ещё `merge_facts.py`).
- Не переписывать существующие `AGENTS.md`/lab-правила herness: upstream-навыки дополняют их как дисциплина (rootcause → diagnose vs authorized fix; verify → свежие доказательства перед заявлением; review/plan/think/context/elon/verify/handoff).

## Проверки (в temp, без live сервисов и без скачивания моделей)
- Upstream `scripts/validate.mjs` (node 24.14.1; devDeps `yaml@2.9.0`, `@toon-format/toon@4.1.1` установлены в `lab/tmp/ts-skills-upstream/node_modules`, не в строй) на нашем копии дерева: **8 skills valid; local documentation links resolve; exit 0**.
- `python test/python/test_merge_facts.py`: **21 tests OK**.
- `node --test test/merge-facts.test.mjs test/package.test.mjs`: **16 pass / 0 fail**.
- Это валидация форматов/упаковки upstream; не оценка качества работы моделей на этих навыках.

## Ограничения / чего это не доказывает
- Навыки не подключены принудительно к рантайму агента: они лежат в репо как портативные файлы для выбранной установки / чтения. Автозагрузку skills в DSH/Herness-агент нужно настраивать отдельно (не сделано).
- Upstream валидатор проверялся на временной копии дерева, а не на самом `skills/ts-skills/` (у нас обёртка `ts-skills/`, у upstream корень `skills/`); содержимое файлов совпадает побайтно (SHA-256 сверены при скачивании).
- Метаданные навыков в upstream заявляют `license: MIT` (это метаданные Skill package, не замена корневой MITNC-1.0 LICENSE The Shop). Не удалять upstream LICENSE; при публикации вендоренного подкаталога прилагать его.
- Модельных проверок (реальные агенты, стоимость токенов) не проводилось; DSH skills-каталог не публикует эти навыки, hook'ов нет.
