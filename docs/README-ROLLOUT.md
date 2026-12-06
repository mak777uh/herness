# README-ROLLOUT — внедрение контракта витрины

Дата: 06.12.2026. Основание: `docs/README-POLICY.md`. Правило 0 `AGENTS.md`: перед новым
механизмом — `python bin/hs.py refs search "README дрейф проза"`; если класс уже покрыт
гейтами `живые числа`/`документы` — расширить существующий, не плодить второй прибор.

## Что уже проверено (песочница, 06.12.2026)

- `readme_check.py --self-test`: 10/10 (8 негативных пойманы, 2 позитивных не краснеют).
- На реконструкции прозы текущего README: 9 дефектов — дрейф 41/35, 32/33, 383/374, 0.58/0.59,
  числа без команд, мерка F-0094 доля 0.0 (7 чисел, 0 команд — совпало с записью F-0094).
- На прозе нового README: 0 дефектов, мерка доля 1.0.
- Ложное срабатывание прибора найдено и исправлено: ID `F-0088` захватывался как значение
  покрытия; закрыто исключением backtick из зазора + стражем «покрытие ≤ 1.0».
- Финальные прогоны — на дереве владельца (WSL); эта запись не заменяет их.

## T1 — coder: положить артефакты одним коммитом

Файлы: `README.md` (замена), `docs/README-POLICY.md`, `bin/readme_check.py`, этот файл.
Коммит один: витрина ссылается на прибор, прибор на витрину — порознь гейты краснеют.

    python bin/readme_check.py --self-test     # ожидается 10/10, rc=0
    python bin/readme_check.py                 # на новом README rc=0
    python bin/readme_numbers.py --fix         # блок чисел из артефактов этой машины
    python bin/readme_numbers.py               # сверка, rc=0

## T2 — coder: гейт «витрина» в bin/hs.py (контур B)

Добавить функцию рядом с `gate_readme_numbers`:

    def gate_readme_policy(root: Path) -> list[str]:
        """Витрина под контрактом: скелет README, проза не расходится с блоком чисел,
        числа-метрики с командой рядом (собственная мерка verify_repo, F-0094),
        команды ссылаются на существующие скрипты.
        Область прибора (J-01/ADR-0063): domain: fs; quantifier: ∀; empty: FAIL.
        """
        try:
            mod = load_gate_module(root, "bin/readme_check.py")
        except Exception as exc:  # noqa: BLE001
            return [f"проверка витрины недоступна: {type(exc).__name__}: {exc}"]
        return mod.problems(root)

Зарегистрировать в `gate_circuits()` сразу после `("README", gate_readme_numbers)`:

        ("витрина", gate_readme_policy),

Обязательные сопутствующие шаги (контракты репозитория):
- `research/instrument-domains.json`: объявить область нового гейта (`bin/instrument_domains.py`,
  сверить дрейф живым пересчётом — гейт `области приборов`).
- Экзамен recall (`bin/gate_recall.py`): имена контуров дословны — назначить ловца новому гейту.
- Проба гейта (`bin/gate_probe.py`): добавить пробу по образцу существующих — подложить
  «41 гейтов» в прозу при блоке 35, гейт обязан покраснеть; откат байт-в-байт.
- Число гейтов изменится → `python bin/audit.py` → `python bin/readme_numbers.py --fix`.

    python bin/hs.py gates --profile auto      # гейт «витрина» ok, N/A с причиной как раньше
    python bin/hs.py gates --circuit b

## T3 — coder: CI и selftest

В `.github/workflows/gates.yml`, job `selftest`, добавить шаг (блокирующий):

      - name: Витрина README (негативные контроли прибора)
        run: python bin/readme_check.py --self-test

Job `gates` уже гоняет `hs.py gates --profile auto` — гейт «витрина» попадёт туда сам.
Дополнительно: suite в `tests/test-manifest.json` по образцу существующих
(id `readme_check_selftest`, команда `python bin/readme_check.py --self-test`),
чтобы `hs.py selftest` и `test_manifest.py --check` видели покрытие.

## T4 — exper/main: сверить знаменатели (не угадывать)

`gate_circuits()` содержит 19+22=41 гейт; артефакт `audit-report.txt` даёт «гейтов: 35».
Гипотезы: (а) 35 = оценено в auto-профиле (41 − N/A), (б) артефакт устарел. Не выбирать
правдоподобную — исполнить:

    python bin/hs.py gates --profile auto      # строка «оценено X из Y; N/A …»
    python bin/audit.py                        # что считает audit-report
    python bin/readme_numbers.py               # блок == артефакт

Если области разные — подписать обе в артефакте/CLAIMS («всего 41; оценено 35 в auto»),
если дрейф — обновить артефакт и блок. Результат — claim типа measurement с командой.

## T5 — ver: закрыть F-0094 квитанцией

    python bin/verify_repo.py . --out research/verify
    python bin/verify_repo.py . --json         # доля >= 0.90

Запись в `lab/failures/F-0094.md`: было 7/0 (доля 0.0), стало <из квитанции>, команда сверки,
sha256 входа. Claim в `CLAIMS.md` (тип measurement). Строку в «Чего это не доказывает»
про мерку оставить: она читает только прозу — это граница прибора, не долг.

## T6 — coder (потом): части

Таблица частей в `parts/README.md` генерируется из `parts/MANIFEST.json` (коммиты/размеры
сейчас расходятся с манифестом: VecDHT 750 vs 764). Мини-скелет README части — в POLICY R9.
Сначала справочник: `python bin/hs.py refs search "генерация таблицы из манифеста"`.

## Правило 9 для AGENTS.md (патч)

    9. **Витрина под контрактом.** README — витрина CLAIMS.md и артефактов, не источник
       утверждений. Метрики из блока чисел в прозе не дублируются; у каждого числа рядом
       команда; границы не удаляются молча. Правила — `docs/README-POLICY.md`.
       how: скелет + блок numbers + колонка «проверка» в таблицах.
       check: `python bin/readme_check.py` (гейт «витрина»), `python bin/readme_numbers.py`.

## Критерии приёмки (объявлены до прогонов)

1. `readme_check.py --self-test` → 10/10, rc=0.
2. `readme_check.py` на СТАРОМ README → FAIL (негативный контроль на реальном дефекте).
3. После T1–T3: `readme_check.py` rc=0; `verify_repo.py .` доля ≥ 0.90; квитанция в git.
4. `hs.py gates --profile auto` зелёный; гейт «витрина» оценён (не N/A); области приборов
   обновлены; проба нового гейта ловит подложенный дефект.
5. CI зелёный; F-0094 закрыт записью с квитанцией; знаменатель 41/35 подписан (T4).
6. Порог 0.90 не ослаблялся; любое ослабление — ADR.
