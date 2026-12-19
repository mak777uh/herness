# README auto-improvement policy (2026-12-19)

Владелец: README должен быть понятен человеку, который вообще не знаком с проектом; убрать морфогенез/лабораторный жаргон/нерасшифрованные внутренние коды. Смотреть, как принято делать README (GitHub Docs About READMEs: что это, зачем, как начать, где помощь, кто ведёт; детали — в docs/), и организовать автоматическую доработку.

## Практика
- [About READMEs — GitHub Docs](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes): README communicates why a project is useful, what people can do with it, and how to use it.
- [Best practices for repositories — GitHub Docs](https://docs.github.com/en/repositories/creating-and-managing-repositories/best-practices-for-repositories): README + license + contribution guidelines communicate expectations.
- [FreeCodeCamp: How to write a good README](https://www.freecodecamp.org/news/how-to-write-a-good-readme-file/): start with what/why/quick start, keep details linked, add contribution guidance.
- Наш существующий [README-FORMAT.md](README-FORMAT.md) и [README-POLICY.md](README-POLICY.md): обязательный скелет разделов, блок чисел, границы (`Чего это не доказывает`), три бейджа, EN-абзац; контракт проверяет `python bin/readme_check.py`.

## Принципы языка
- Первый экран: название + одно простое предложение «что это и для кого» + 1–2 коротких абзаца проблемы/пользы + быстрый старт.
- Сначала «что» и «зачем», потом «как»; обращение к человеку, активный залог.
- Никаких внутренних ID/кодов (`T-`, `D-`, `F-`, `NC-`, `R0/R2`, `QF`, `LKG`) и терминов вроде «живой организм / адаптация / клетка / граница / процесс-контур / морфогенез» в видимой основной прозе; вместо них — человеческие слова; технические детали оставлять в docs/ и lab-документах по ссылкам.
- Не обещать больше, чем проверено; ограничения не удалять; числа-метрики не дублировать в прозе.
- README — стабильная карта; ежедневные факты — в STATUS.md.

## Автоматическая доработка (замкнутый цикл)
1. **Проверка контракта:** `python bin/readme_check.py` (rc0) и `python bin/readme_check.py --self-test` (rc0).
2. **Проверка ясности (эвристика):** `python bin/readme_readability.py` — находит в видимой прозе внутренние ID, голые акронимы (GAS/QF/R0/R2…), лабораторные термины и морфогенез-жаргон; rc=1 пока находки есть (флаг `--warn` не гейт). Это подсказка, а не приговор — термины, нужные новичку, расшифровываются при первом употреблении.
3. **Scheduled guard:** DSH Automation timer `schedule-6735742e-b2a5-471a-aaac-0529daa45be9` (30 мин, штатный планировщик DSH) на каждом пробуждении велит лиду прогнать обе команды, при находках — переписать README простым языком, закоммитить evidence и/или создать задачи субагентам (executor-ui/research). См. `LEAD-CYCLE-PLAYBOOK.md` и `OWNER-DIRECTIVES.md`.
4. **После правок:** `python bin/readme_numbers.py` при изменении метрик; если README изменился, образ комнаты требует пересборки `acc.img` — это отдельный шаг (root/owner-gated), commit+push исходников не меняет активный root.
5. **Никаких деградаций:** `bin/readme_check.py` остаётся жёстким контрактом (числа/команды/скелет/границы); readability — дополнительный сигнал.

## Журнал
- 2026-12-19: README.md переписан в простом языке (коммиты 39fc06c8, a46623a9); `readme_check` rc0, self-test rc0, `readme_readability` rc0. Карточка владельца в `OWNER-DIRECTIVES.md`; гвард включён в DSH timer prompt.
