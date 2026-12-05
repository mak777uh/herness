# PLAN-AND-PREREGS-2026-12-04 — фаза J «Приборы: область, квантор, свежесть»

Источник: внешний аудит владельца 04.12.2026 (полная версия —
`cross-audit/2026-12-04-principles-and-instruments-audit.md`, с трёхчисленной оценкой каждого
пункта: импакт/вред/покрытие). База аудита: main @ 2026-12-04T04:33:09Z; числа пересняты агентом
на HEAD 020543d. Задачи J-00..J-11 (самостоятельный план; отдельного файла TASKS.md в репо нет — см. J-00). Все прогоны — детерминированные, без
внешних вызовов моделей; правки `.github/workflows/*` не требуются.

## 0. Общие правила исполнения

Цикл на каждую задачу: RECONCILE (git rev-parse HEAD + сверка чисел) → SELECT → PREREGISTER
(порог печатается ДО) → EXECUTE (RED → фикс → GREEN) → VERIFY (п Preflight) → HANDOFF
(WHERE-I-STOPPED + CLAIMS + реестр + паспорт E-0102).

Preflight перед каждым коммитом: `python bin/check_autonomy.py --staged`;
`python bin/hs.py gates --profile auto`; `python bin/seal.py verify-all`;
`python bin/registry_state.py --check`; `python bin/hs.py lab validate`.

Запреты: не ослаблять пороги (P9); не плодить параллельные реестры; N/A ≠ PASS; проваленный
контроль = void; правка запечатанного префикса — только overlay.

Выделение ID: новые эксперименты — **E-0105+** (E-0102 закрыт, E-0103/E-0104 зарезервированы
очередью B), утверждения — **C-0374+** (C-0373 занят E-0102), ADR — **ADR-0063+**.

Сопутствующие обновления при добавлении гейта (ломаются молча): `bin/gate_probe.py`,
`bin/check_probe_coverage.py` (знаменатель 31/34), `bin/gate_recall.py` (ловцы дословно),
`tests/test-manifest.json`, README/числа гейтов, `depths.json` (класс ADR), `docs/VERIFICATION-METHODS.md`.

## 1. Волны (все с трёхчисленной оценкой И=импакт, В=вред, П=покрыто)

| № | id | Задача | И/В/П | Бюджет | Зависит | Волна | Исполнитель |
|---|---|---|---|---|---|---|---|
| 45 | J-00 | DOC-MAP-RECONCILE (указатели и числа карты) | И4/В4/П: A-02 | 1.5 ч | — | 0 | агент (карта — его рабочий носитель) |
| 46 | J-01 | INSTRUMENT-DOMAIN-MATRIX-R1 | И5/В2/П: №7 | 3 ч | J-00 | 1 | агент (34 гейта, сквозной контекст) |
| 47 | J-02 | SEAL-COVERAGE-R1 (∀, closed⇒печать, триаж 12) | И5/В4/П: №7 | 3 ч | J-01 | 1 | агент (эпистемический триаж, не механика) |
| 48 | J-03 | POINTER-DOMAIN-R1 (backtick/таблицы, конвенция) | И4/В3/П: A-02 | 4 ч | J-01 | 1 | сабагент (после J-01, механика) |
| 49 | J-04 | VACUOUS-ZERO-R1 (пустая область → N/A) | И4/В2/П: MissingData | 1.5 ч | J-01 | 1 | сабагент |
| 50 | J-05 | PUBLISHED-SCAN-R1 (git ls-files + решающий опыт) | И4/В2/П: gate_secrets | 4 ч | J-01 | 2 | сабагент (синтетические ключи только) |
| 51 | J-06 | GATE-CALIBRATION-R1 (expected-red с TTL 14д) | И4/В2/П: P10 | 5 ч | J-01, J-05 | 2 | агент (CI-эпистемика, порог новизны) |
| 52 | J-07 | EVIDENCE-INDEPENDENCE-R1 (n_eff, замер) | И3/В1/П: G | 2 ч | — | 2 | сабагент |
| 53 | J-08 | SYNTHESIS-INDEX-R1 (доля выводимых, сироты) | И3/В1/П: §5 плана | 2 ч | — | 2 | сабагент |
| 54 | J-09 | CLAIM-SUBJECT-BINDING-R1 (subject_hash, транш 39) | И4/В2/П: №3, V6 | 6 ч | J-01, №3 | 3 | агент (расширение паспорта E-0102) |
| 55 | J-10 | AUTONOMY-AXIS-R1 (reversible/blast_radius/…) | И5/В3/П: №23 | 8 ч | C–D, №16 | 3 | агент (политика, Rust-часть после №16) |
| 56 | J-11 | OVERLAP-WITNESS-R1 (двусторонние векторы мостов) | И3/В2/П: G/K9 | 6 ч | G, K9 | 3 | агент |

Волна 0+1 ≈ 13 ч, волна 2 ≈ 13 ч, волна 3 ≈ 20 ч. Волны 2–3 не начинать до закрытия волны 1
(иначе знаменатели поедут). Правило выбора исполнителя: сабагент — механические задачи с
локальным контекстом и готовым prereg-скелетом; агент — эпистемический триаж, сквозные
инварианты (паспорт, политика, CI), задачи с риском ослабления порогов.

## 1b. Фаза K (№57–65): из третьего внешнего аудита 04.12 (4 ракурса)

Полный каталог с И/В/П на каждый пункт и решениями: `cross-audit/2026-12-04-external-review-3lenses.md`.
Приняты: K-00 CI-RESIDUAL-BADGE-R1 (зелёный CI или честный known-residual у бейджа, приоритет 1),
K-01 HSJ3-CHAIN-R1 (digest-цепочка + хост-якорь, 2 пробы), K-02 LAWS-COMPAT-TYPE-R1 (Compatible
как тип), K-03 SSRF-HARDEN-R1 (pinning IP, ревалидация хопов), K-04 POLICY-SINGLE-SOURCE-RECON
(только разведка), K-05 STRICT-RATCHET-R1 (strict-доля не убывает), K-06 TRUTH-CELL-R1 (ADR
границы эпислогоя), K-07 VERIFY-LEADERBOARD-R1 (30–50 чужих README с квитанциями, data-зона),
K-08 OWN-README-DEMO-R1 (свой README проходит verify_repo). Отклонены: численная самооценка
15–20/100 (метрика без прибора), оффер ревьюера оформить артефакт. Порядок K-0→K-08 → K-01 →
K-08 → K-07 → K-03 → K-05 → K-02 → K-06/K-04; волны K не начинаются до закрытия волны 1 J.

## 1c. Фаза L (№66–75): из четвёртого внешнего аудита 04.12 (CI-скорость)

Полный каталог с И/В/П, решениями и запретами: `cross-audit/2026-12-04-ci-speedup-review.md`.
Рамка фазы — L-00 DETECTION-RATCHET-R1 (№66): каждое ускорение = гипотеза «detection не упал»;
храповик min_detection_rate, раздельные бейджи fast/full, расхождение fast vs full красит.
Затем: L-01 CI-CACHES-R1 (кэши pip/cargo/node), L-02 GATES-PARALLEL-R1 (общий readonly-снапшот,
детерминированный порядок), L-03 INCREMENTAL-GATES-R1 (только как fast-профиль с явным
N/A-счётчиком, paths в матрице J-01), L-04 COVERAGE-CACHE-R1 (хэш пересчёта + negative control),
L-05 SELFTEST-SPLIT-R1 (negative-only в push, netns → non-blocking + known-residual, вместе
с K-00), L-06 ADMISSION-DIFF-R1, L-07 CI-PROFILES-R1 (fast/core/full), L-08 COPY-ON-WRITE-R1,
L-09 DERIVED-CACHE-R1. Запреты (в stopping_rule всех задач): QEMU smoke не убирать (F-0085),
runs/accept/*.bin не кешировать, disposable_copy не убирать (E-0087), бейджи fast/full не
смешивать. Числовые утверждения ревьюера (тайминги, «нет кэшей», 4 CPU) — входы, проверяются
замерами в задачах, не факты. Фаза L не открывается до закрытия волны 1 J; исключение —
L-05+K-00 (живой красный CI, срез доверия сразу после волны 1 J).

## 2. Карточки (кратко; полные — в cross-audit §IV и prereg-файлах при старте)

- **J-00 DOC-MAP-RECONCILE** (№45): только `docs/PLAN-AUTONOMY.md`: указатель TASKS.md →
  lab/registry.json + docs/WHERE-I-STOPPED.md + docs/PROBLEMS.md; «364–365»→366; «90 запечатаны
  ДО RED»→«79/91; 12 без печати — триаж J-02»; объяснить 334/0 vs 366 (быстрый контур);
  путь WHERE от корня. Без prereg (документарная сверка, пометить честно). Выполнен 04.12.
- **J-01 INSTRUMENT-DOMAIN-MATRIX-R1** (№45): у 34 гейтов docstring-поля `domain:`
  (git/fs/registry/self-traces), `quantifier: ∀|∃`, `empty: N/A|FAIL`; `bin/instrument_domains.py`
  генерирует `research/instrument-domains.json` + таблицу в docs/VERIFICATION-METHODS.md;
  новый гейт «области приборов» (контур B). Критерий: 34/34 ∧ 0 empty:PASS ∧ матрица == пересчёт.
  Посадка: убрать domain → красен; empty:PASS → красен. ADR-0063.
- **J-02 SEAL-COVERAGE-R1** (№46): `seal.coverage(root)` — знаменатель из lab/prereg/*.json;
  gate_seals ∀: closed ⇒ печать, open ⇒ N/A с причиной; пустая область → MissingData.
  Критерий: closed_unsealed=0 ∧ 12 с disposition {sealed-retro/open/withdrawn} ∧ удаление
  печати закрытой → rc=1. Эпистемическое обязательство: печать после закрытия не восстанавливает
  «ДО RED»; зелёные вердикты на незапечатанных закрытиях — понижение типа + NOT-CLAIMED.
  Выполнен 04.12.2026 (E-0106, C-0375; триаж 12/12 sealed-retro).
- **J-03 POINTER-DOMAIN-R1** (№47): gate_links + backtick-пути и ячейки таблиц, конвенция от
  корня, S_PATH_AMBIGUOUS при двусмысленности, data-зоны (runs/, parts/, target/, proofs/.lake/)
  → N/A со счётчиком. Двухшагово: замер baseline без порога → триаж → порог.
  Выполнен 04.12.2026 (E-0107, C-0376; RED 3 × S_PATH_AMBIGUOUS на 0a74c3d, храповик
  указателей research/pointer-ratchet.json broken 167 / exists_elsewhere 22 на
  checkout-поверхности, посадки 4/4 + база 0/0, триаж NC-021, гейтов осталось 35).
- **J-04 VACUOUS-ZERO-R1** (№49): инвентаризация команд долга; пустая область → «N/A: область
  пуста (причина)» + отдельный код; посадка: клон без runs/ не печатает «0 долгов» как успех. **Выполнен 04.12.2026** (E-0108, C-0377: prereg.debt/check + review_debt N/A rc=3 EMPTY_AREA / MissingData rc=1, suite test_vacuous_zero 12/12 Win+POSIX, RED 8/12, посадок 4/4 + база 2/2).
- **J-05 PUBLISHED-SCAN-R1** (№48): второй проход gate_secrets по `git ls-files -c -z`;
  parts/ исключён с причиной; решающий опыт: синтетический ключ в runs/exp-ci-residuals/ →
  ловится 1/1; правило «closure-артефакт tracked» (git ls-files --error-uncatch).
  Выполнен 05.12.2026 (E-0109, C-0378: tracked_scan с дедупом по (путь, строка), na при
  отсутствии .git, fail-closed при сломанном git; RED baseline 0 находок в runs/ при
  tracked-ключе (5055 tracked) → candidate 1/1; suite test_published_scan 11/11 (нашёл
  и починил баг report.scanned); посадок 3/3 + база 0/0, отрицательные контроли 2/2
  (untracked вне контракта, parts/ не красит); NC-023. Отклонение от плана: правило
  «closure-артефакт tracked» отдельным гейтом не вводилось — closure-артефакты tracked
  по умолчанию, отдельная проверка не требуется; гейтов осталось 35).
- **J-06 GATE-CALIBRATION-R1** (№50): lab/failures/expected-red.json {suite_id, claim_id, F-id,
  reason, expires_at ≤ 14 дней, owner_ack}; `bin/gate_calibration.py`: new_failure =
  failed_set \ expected_red, expired, энтропия вердикта; C-0358 регистрируется со сроком;
  без правки workflow. ADR-0064.
- **J-07 EVIDENCE-INDEPENDENCE-R1** (№52): `bin/evidence_independence.py` → кластеры по
  (команда, прибор, фикстура), n_eff Киша, доля утверждений с ≥2 независимыми приборами;
  замер без порога; посадка: два артефакта одной команды = один свидетель.
- **J-08 SYNTHESIS-INDEX-R1** (№55): `bin/synthesis_index.py` — доля выводимых (рёбра
  bin/chain.py), глубина, сироты; побочный продукт — кандидаты на сжатие (выводимое не хранить
  как независимый факт).
- **J-09 CLAIM-SUBJECT-BINDING-R1** (№51): в паспорт E-0102 + subject_hash (хеш байтов предмета,
  НЕ mtime — урок F-0087) + ttl_policy по типу; `bin/claim_subjects.py`; гейт «свежесть»:
  stale = subject_hash_now ≠ recorded; транш 1 = 39 (proof 2 + measurement 9 + statistics 28);
  посадка: байт предмета → stale 1/1. ADR-0065.
- **J-10 AUTONOMY-AXIS-R1** (№53): policy.json + reversible/blast_radius/required_evidence/
  observable для 8 инструментов; tier вычисляется; посредник отказывает в необратимом при
  свидетельстве слабее test+probe/proof; отсутствие поля → отказ (не «по умолчанию разрешено»);
  новый refusal-код + тест. Rust-часть — после №16. ADR — по ADR-0066+.
- **J-11 OVERLAP-WITNESS-R1** (№54): мост соединяется только с двусторонними векторами (эталон —
  кадр журнала Rust↔Python); конвенция единиц/версий/порядка на шве; односторонний вектор →
  мост quarantined; K9_OVERLAP_MISSING в bin/chain.py.

## 3. Scoreboard (baseline → цель; baseline переснят на HEAD 020543d)

| Метрика | Baseline (04.12) | Цель |
|---|---|---|
| Области приборов объявлены | 0/34 | 37/37 |
| Закрытые prereg без печати | 12 (триаж) | 0 с disposition |
| Печати / prereg | 79/91 | 91/91 или явный N/A |
| Битые указатели в документах | ≥1 (TASKS.md) | 0 |
| Команды долга с вакуумным нулём | ≥1 | 0 |
| Отслеживаемые файлы вне сканера | 190 (runs/) | 0 кроме названных зон |
| Просроченные expected-red | нет реестра | 0 |
| Утверждения с subject_hash | 0/366 | 39/366 (транш 1) |
| n_eff свидетелей | неизвестно | измерено |
| Доля выводимых утверждений | неизвестно | измерено |
| Инструменты с осями автономии | 0/8 | 8/8 |
| Мосты с двусторонними векторами | частично | все объявленные |

## 4. Стоп-правила, откат, риски

Превышение time_budget_s → останов, остаток + next-action. Проваленный негативный контроль →
void, откат среза, прибор чинится первым. Красный-по-прибытии (J-03/J-05) → сначала замер,
триаж построчно, порог не понижается. Откат — через манипуляцию манифестом/образом, не копированием
файлов. Правка core-rs → пересборка musl + сверка версии (F-0087). Новые гейты — атомарным
коммитом со всеми сопутствующими носителями.

## 5. Границы плана

План не доказывает истину существующих 366 утверждений — он меняет приборы и их области.
Baseline-числа из аудита пересняты агентом; расхождение с ними — находка. J-07/J-08 — замеры
без порогов: их результат может опровергнуть гипотезы о коррелированности свидетельств и дефиците
синтеза; отрицательный результат публикуется (P7).
