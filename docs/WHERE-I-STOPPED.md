# ГДЕ ОСТАНОВИЛСЯ — 26.11.2026 (rolling-карта смены)

> **HISTORICAL ROLLING MAP — NOT CURRENT (T-305).** Snapshot dated 26.11.2026 with later 06.12 notes; preserved for history. Current plan: docs/HERNESS-OPTIMAL-PLAN-2026-12-18.md; current Audit 2 facts: lab/reports/AUDIT-2-CODE-SECURITY-20261217.md; live lab status: C:/111/herness-lab/STATUS.md. Do not treat the numbers/statuses below as current.

> **Принято в план 06.12.2026, VITRINA-R1 (задача №45; аудит принят владельцем
> дословно: «все правильное — в план»).** Класс дефекта: витрина (README)
> дрейфует от источников — проза разошлась с собственным блоком чисел (41/35
> гейтов, 32/33 проб, 383/374 утверждений, 0.58/0.59 strict при зелёном гейте
> README), а собственный README не проходил собственную мерку verify_repo
> (F-0094: 7 чисел, 0 команд рядом, доля 0.0). Ревизия внешней модели 06.12
> (песочница): прибор bin/readme_check (скелет/дрейф/команды/мерка),
> --self-test 10/10, на реконструкции текущей прозы 9 дефектов, на новой
> прозе 0; по пути ревизия поймала своё ложное срабатывание (F-0088 как
> значение покрытия) — урок «прибору нужен свой прибор». Досье с 4 готовыми
> артефактами (README, docs/README-POLICY, bin/readme_check,
> docs/README-ROLLOUT с T1–T6 и критериями приёмки) —
> research/AUDIT-README-VITRINA-2026-12-06.md; числа в артефакте — снимок
> ревизии, перед кодом блок перегенерируется readme_numbers --fix. Порядок:
> prereg ДО кода → T1 артефакты одним коммитом → T2 гейт «витрина» в контур B
> (+область прибора, recall, проба гейта; число гейтов изменится) → T3 CI
> selftest → T4 знаменатели 41 (gate_circuits) vs 35 (артефакт) — исполнить,
> не угадывать → T5 F-0094 квитанцией → T6 генератор parts/README.md из
> MANIFEST.json. Порог мерки 0.90 — предрегистрация, ослабление только ADR.
> Очередь: после №16 ADMIT-R1 (или раньше по решению владельца).

> **Обновление 21.12.2026 (6), owner task creation + autopool-run UI.**
> Топ-gap daily-driver закрыт: кнопка «+ Задача» в шапке очереди
> (`QueueUiAction::AddTask`, `taskqueue.add_task` атомарно, id
> `tq-YYYYMMDD-NNN`, goal: selected→root→first). Autopool run-visibility:
> `src/autopool.rs` читает `autopool-run.json` (AUTOPILOT_RUN schema),
> `sync_runs_from_disk` по mtime+len; карточки очереди показывают
> «slot-N · с HH:MM» для running; панель «Автопул» — секция
> «Активные запуски» с countdown lease. rs `4d891fd6`, monorepo
> `b56c3cce`; exe `5B690648…` deployed; evidence
> `lab/tasks/T-351-evidence/autopool-runs-1280x720.png`.
> Очередь почти пуста: в queued только tq-351 (owner-gate). Board:
> 75 задач (63 blocked, 11 done, 1 accepted T-668).

> **Обновление 21.12.2026 (5), autopool audit #3/#4/#9 + alerts + deploy.**
> Subagent-фиксы: reorder_queued хранит worker/note/updated_at на слоте
> (worker=slot-N не слетает при drag); Slot.enabled (default true) в Rust
> и Python-зеркале, refusal «слот выключен»; reconcile отдаёт
> skipped_tasks [{task_id,run_id,reason}]. app.rs: away_alert_scan —
> flash+notify на новые question/autopool события (primed, без спама).
> rs `8dacd8b0`, monorepo `8cd39e3d`; exe `91B109F2…` deployed.
> Audit daily-driver: топ-gap — у владельца нет UI-создания queue-задач
> (в работе у сабагента); autopool run status виден только в Autopool-панели.

> **Обновление 21.12.2026 (4), away-digest + autopool audit-фиксы.**
> Панель «Вопросы» получила секцию «Пока вас не было»: read-only дайджест
> goalmap/queue/cards/autopool-run с `last_seen` (`away-seen.json`), кнопка
> «прочитано»; без метки — окно 24ч. `src/away.rs` +3 теста, lib 252/252.
> Автопул по аудиту: `sweep_expired` (протухший lease → run=expired, задача
> назад в queued), `slot_busy`/`live_run` учитывают `lease_until`,
> queue-revision check до записей в claim, `append_jsonl_rotated` для
> executor-autodispatch.jsonl; t351 33→43 checks. Коммиты: rs `e801ed40`,
> monorepo `1f1a76f6`+`f9a5bf78`+`e097faeb`; exe `BCBEC50C…` задеплоен.
> T-305 закрыт docs-правкой (осталась одна устаревшая строка в плане).
> Owner-карточка `qcard-86b7c6b6ca399b43`: закрыть 53 legacy-вопроса
> Q-0001..53 + 6 merged Q-0059..64 как superseded? Ждёт ответа владельца.

> **Обновление 21.12.2026 (3), UI-фурк reconciled + deploy.**
> Обнаружено расхождение двух UI-контуров: deploy собирается из
> `C:\111\herness-ui-rs` (DEPLOY-POLICY.md), а autopool/questions
> работа ушла в monorepo `herness-ui/`. Выполнен 3-way merge
> (base = консолидация `2358a31a`): rs src = union обеих веток
> (autopool S1–S4, Questions inbox, T-524..T-548, T-603 decoder).
> Коммиты: rs `a39a33be` (master), monorepo `6452ac23` (main);
> src-деревья идентичны. Release exe задеплоен владельцу
> (`deploy_ui_owner.ps1 -SkipBuild`, sha `588220AA…`, GUI не
> перезапускался — подхватится при следующем открытии). Тесты:
> 249/249 lib в обоих деревьях; для gnu-release нужен writable TMP.

> **Обновление 21.12.2026 (2), панель «Вопросы» + S5-фиксы lead_cycle.**
> `RightPanel::Questions` — глобальный owner inbox ask_user-карточек
> (`ask_user::store_cards` сворачивает cards.jsonl; чип «Вопросы ·N» в
> шапке, dev-hook `HERNESS_UI_OPEN_PANEL=questions`). Раньше карточки без
> live-run были невидимы владельцу. Плюс: `executor_autodispatch` —
> autopool timeouts 30s→8s и флаг `claimed`, `lead_cycle` timeout 30s→60s
> и пометка «автопул claim» в check. Скриншоты панели: `lab/tasks/T-351-evidence/`
> (questions-panel-1280x720.png + autopool-panel-*). Автономный вопрос
> владельцу создан: `qcard-d18e235ee200e490` (следующий блок работ).
> cargo test --lib 242/242.

> **Обновление 21.12.2026, T-351 AUTOPPOOL закрыт (S1–S4) + R20-базлайн T-157/W03/W18.**
> T-351 (автопул задач): S1/S2 read-model и eligibility (`34c9a446`,
> `f3454957` — бейджи Авто/паспорт на карточках очереди), S3 claim-контур
> (`34207c4b` — `core/autopool.py` + `bin/autopool.py` + `bin/task_add.py`,
> canonical intake, owner decisions; `c76c1903` executor-outbox bridge;
> `1402daf7` `--no-outbox` dry-run), живой E2E `99818b89`
> (tq-20261221-001 → board T-668 accepted), S4-UI `6f653029` — панель
> «Автопул» (`herness-ui/src/app/autopool_panel.rs`, RightPanel::Autopool):
> редактор scope слотов, три-стейт «Авто», поля паспорта; запись через
> atomic API, revisions append-only, readiness fail-closed; D-63 — автопул
> не запускает агентов. Попутно: R20 successor baseline для T-403 loopmod
> egress (`9d21c5f2`, W03/W18, гейты зелёные); a11y t176 —
> `textures_delta.clear` в modal_frame (`2544d0f9`), herness-ui lib 242/242;
> аудит F-AUD-3/4/5 верифицирован — `docs/audit-triages/AUDIT-VERIFY-F-AUD-345-20261221.md`
> (F-AUD-3 rejected, F-AUD-4 partial, F-AUD-5 rejected), E-0215/E-0216
> preregs привязаны в реестр (`d1206611`). Очередь: все плановые задачи
> выполнены; единственный известный долг — UI evidence/скриншоты новой
> панели (ui_impact=yes требует скриншоты по T-377 при PASS board-задачи).
> RECONCILE: `git rev-parse HEAD` может дрейфовать — на момент записи
> `6f653029`; проверки перед продолжением — §4 SELF-TOOLING.

> **Закрытие 06.12.2026, CLAIM-REPLAY-R1 (E-0126 → closed, claim C-0391;
> successor E-0127/E-0128 → closed).** Волна D №15 — третий срез «честной
> семантики»: опора DONE с токена на цитату. Baseline e5c3f06: claim_anchor =
> пересечение токенов (loopmod.rs:1822, F10 ревью 04.12) — перевранная
> строка давала anchored, точная подстрока не проверялась нигде, мерила
> опоры не существовало. ЛАТЕНТНАЯ ДЫРА baseline (найдена диагностикой
> zzz_probe на git-archive e5c3f06): «: » в ответе («готово: a.md») рождает
> в split пустой токен, вакуумное "".all(is_ascii_digit) пропускает его
> как «чистое число», а contains с пустым паттерном матчит любой результат —
> quarantined-отказ S13 «опорил» ответ без единой реальной опоры:
> claim/anchored с ПУСТОЙ деталью, статус done; тесты w03_final known-zero и
> zero-cost были зелёные на baseline именно из-за дыры (ZZZ3_ANCHOR=
> Some("")). R1: цитата-тройка (путь, строка, точная подстрока) из DONE
> (guillemet_quotes/parse_citations), сверка ТОЛЬКО по журналу
> (корреляция tool/call→tool/result по pending-паттерну; стем p01↔p01.md,
> read «N: текст», search «путь:N: текст»; живая ФС не читается);
> вердикты claim/anchored (деталь path:line:quote), claim/misquoted
> (перевранная подстрока при читанном файле), claim/unanchored (нет
> сверяемой ссылки-цитаты — заменяет claim/unverified для DONE; S15-контур
> E-0120 сохранён: partial-scan), derive_status: done → misquoted →
> unanchored → unverified (старые журналы); read печатает sha256-хвост в
> обеих ветках (дайджест тем же стримом до EOF); промпт DONE требует
> точную подстроку; accept.py — стадии misquoted/unanchored перед
> unverified; decode_event/Resumed.pairs/resume_state пополнились,
> partial-scan не тронут. Сознательные смены ожиданий старых тестов
> (POST-RED, с диагнозом в комментариях): неизвестный_инструмент и
> прогон_пишет_журнал unverified→unanchored, w03_final known-zero и
> zero-cost done→unanchored (вектор tests/vectors/w03-lifecycle.json
> заморожен; loop_succeeded сравнивается с (expected==done) — принят прогон
> со свeренной цитатой, а не с нулевым расходом). Прибор bin/claims_replay.py
> (fail-closed): статические маркеры механизма, манифест, корпус
> citation-случаев с предписанными вердиктами через модель
> bin/oracle_anchor.py (синхронную рантайму), replay_verified_fraction с
> явными знаменателями, anchored/strict рядом; дробь 1 при живых
> misquoted — провал. Корпус 199→210 (citation-verified 3, citation-
> misquoted 3, citation-no-citation 3, citation-unread 2; шестое поле
> call), oracle_run печатает replay 37.5% (3/8) рядом с FNR 1.4% и FPR
> 9.4% — 5 из 8 заявленных цитат на токен-семантике принимались бы
> токенами, теперь измерены. RED 3/6 @ e5c3f06 (prereg a28c28c1 до кода,
> артефакт 5fcc8faf: lib 0 провалов, --tests 0, rule_genesis 13 —
> отрицательный контроль регресса; красные: 0 claims_replay-тестов,
> манифест, прибор). GREEN @ 6dd740e: suite 6/6 POSIX+WINGPY (8/8
> claims_replay, lib 0, --tests 0), manifest --run --only 6/6,
> rule_genesis 13 кодов/36 строк (не вырос), gates auto 39/41 0 FAIL
> (N/A 2: журналы, индекс прогонов), review3 9/9 (successor5 E-0128
> c07555e2, carrier E-0127 866d290d: loopmod 17a0c0f0 + accept.py
> 35cd1696; loops R1–R4 пропускают оба пути), W18 пины checkout
> 269948 байта/5068 CRLF/17a0c0f0, blob LF 264880/a2f3d43a, seals 152/0,
> verify_claims --fast 352/0, claims_audit 141/384, манифест 110 Python
> + 4 Rust, CI candidate success с первого раза (run 47632441935).
> Граница: сверка по журналу, не по живой ФС; цитата не проверяет
> истинность утверждения (anchored ≠ истина); токен-канал заморожен как
> есть (дыра закрыта только для входа в DONE-вердикт); replay на корпусе
> 210 случаев, не на живых прогонах; pass@1 не пересчитан; полный
> CI-PASS не заявлен (residual C-0358). ДАЛЬШЕ: волна D 3/3 закрыта
> (№13 SCAN-COVERAGE, №14 PATH-MATRIX, №15 CLAIM-REPLAY); следующий
> срез — №16 ADMIT-R1 (E-волна/компилятор: допущение у Tools Room на
> утверждение владельца; №33 blocked до №32 OWNER-KEY).

> **Закрытие 06.12.2026, PATH-MATRIX-R1 (E-0123 → closed, claim C-0390).**
> Волна D №14 PLAN-AUTONOMY — второй срез «честной семантики» (до Main
> Experiment): единая семантика путей. Baseline 4d8e25d: три политики
> симлинков в одной комнате — read/list/search/seal канонизировали путь
> (resolve_in следует симлинкам, «симлинк внутрь» разрешал), write
> открывал через openat2 RESOLVE_BENEATH+NO_SYMLINKS (отказ), search/list
> молча пропускали симлинк-записи, list следовал целям и висячий симлинк
> валил листинг целиком; один класс пути — разные вердикты, матрицы
> «инструмент × класс» не существовало. Prereg f5264460 (schema 2, до
> кода). RED (артефакт, печать 41c9dd09): candidate-suite 3/6 на
> git-archive-снапшоте 4d8e25d — 0 path_matrix-тестов, манифест и прибор
> красные, полный lib, --tests и rule_genesis 13 зелёные (отрицательный
> контроль регресса). GREEN 614bd5a: read_beneath (openat2 O_RDONLY +
> RESOLVE-набор write) у read/seal (лексический ресурс без canonicalize,
> read_refusal ELOOP→S6), deny_symlink_arg у search/list + честный счёт
> пропущенных симлинк-записей, висячий симлинк больше не валит листинг;
> 8 Rust-тестов path_matrix_*, прибор bin/path_matrix.py 8×9=72
> fail-closed, suite 6/6 POSIX+WINGPY, rule_genesis 13 кодов (не вырос),
> манифест 108→109 Python, гейты 39/41 0 FAIL. ГЛАВНОЕ ОТКРЫТИЕ СРЕЗА:
> policy.json побайтово заморожен genesis-событием реестра (policy_digest
> 2f135171 в событии 0) — правка policy.json из prereg ломала
> computed_state комнаты (W18 «genesis: policy_digest не совпадает с
> policy.json», list_contract красный); объявление symlink:deny
> перенесено в незамороженный lab/tools/path-semantics.json, policy.json
> восстановлен побайтово (2f135171), прибор на новом источнике
> fail-closed, отклонение от prereg раскрыто в closure (prereg не
> перепечатывался). Governance loopmod: successor E-0124 (carrier
> 2e60ba18) + E-0125 (R4 dba1aaeb), W03 Review3 9/9, W18 14/14
> (checkout 244819 байта/4605 CRLF/9182f0f6, blob LF 240214/e5a62e8b).
> CI candidate 614bd5a success с первого раза (run 47622753586).
> Граница: TOCTOU read-side у search/list латентен (declaring, not
> alarm), pass@1 не пересчитан, смена политики — отдельный
> governance-срез. Далее волна D: №15 CLAIM-REPLAY-R1.

> **Закрытие 06.12.2026, SCAN-COVERAGE-R1 (E-0120 → closed, claim C-0389).**
> Волна D №13 PLAN-AUTONOMY — первый срез «честной семантики» (до Main
> Experiment): sound отрицательный ответ search/list. Baseline e6a6f9c:
> collect_files обрезал выдачу молча (MAX_FILES=500/MAX_DEPTH=4, ранний
> return), «найдено 0» неотличим от «нет в просмотренном подмножестве»,
> claim_anchor опирался на обрезанный отрицательный скан как на
> свидетельство, статуса «просмотрено не всё» не существовало, приёмка
> require_status done пропускала ложное готово. Prereg 504af897 (schema 2,
> до кода). RED (артефакт, печать 6ce5c279): candidate-suite 2/6 на
> git-archive-снапшоте e6a6f9c — 0 scan_coverage-тестов, полный lib и
> интеграционный зелёные (отрицательный контроль регресса), rule_genesis
> 12 кодов, манифест и генезис красные. GREEN 63390a2: ScanCoverage
> (file_capped/depth_capped/skipped) в collect_files, машинные хвосты
> scan:/list:, маркер S15_SCAN_PARTIAL, claim_verdict со стадией
> partial-scan (S15-результаты исключены из пула опор, чистая опора
> сильнее), событие claim/partial-scan, статус partial-scan в
> derive_status; 8 Rust-тестов scan_coverage_*, suite 6/6 POSIX+Windows,
> rule_genesis 13 кодов (S15 constructive, origin — спека волны D),
> манифест 107→108 Python, гейты 39/41 0 FAIL. Governance loopmod
> (первое изменение с E-0089): successor-цепочка E-0121 (hash-carrier
> ddabaa65) + E-0122 (W03-REVIEW3-SUCCESSOR-BASELINE-R3, c869d172) по
> прецеденту E-0091/E-0112 — W03 Review3 9/9, константы W18 (checkout
> 214302 байта/4085 CRLF/d4b74070, blob LF 210217/57f8b79e) обновлены.
> POST-RED раскрытие: прогноз «старые тесты не ломаются» неточен в узком
> смысле — 8 тестов w12_list пинировали точную строку выдачи list, хвост
> меняет контракт намеренно, тесты обновлены с сохранением смысла. CI
> candidate 63390a2 success с первого раза (run 47615719749). Residual
> вне среза: journal-фикстуры /tmp/hsj_*.bin (фиксированные имена,
> кросс-пользовательские в WSL), allowlist suite Windows-mojibake в
> subprocess capture (POSIX 8/8 зелёный); живые срабатывания S15 не
> измеряются — нужна живая серия. Далее волна D: №14 PATH-MATRIX-R1,
> №15 CLAIM-REPLAY-R1.

> **Закрытие 06.12.2026, RULE-GENESIS-R1 (E-0119 → closed, claim C-0388).**
> Фаза C №12 PLAN-AUTONOMY — последний срез фазы C; спека восстановлена
> из модели (TASKS.md п.12: генезис правил — реактивные/конструктивные,
> трассировка к живой F-XXXX или вывод из объявленной функции ячейки).
> Baseline 02a02bc: 23 правила policy.json + 12 кодов отказа core-rs
> (S1_SCHEMA, S5_POLICY_DRIFT, S6_CLOSURE_BREACH, S10_NOT_FOUND,
> S11_NOT_REGULAR, S12_ENCODING, S13_TOOL_INACTIVE, S14_ALREADY_EXISTS,
> K4_RESOURCE_LIMIT, K6_DATA_CLASS_UNKNOWN, K6_SECRET_EGRESS,
> K11_ADMISSION_REQUIRED) = 35 субъектов, разметка генезиса 0. Прогноз
> prereg (печать a633f3a9, schema 2, до кода) зафиксирован ДО прогона:
> правила 0/23 реактивных, коды 2/10 (S14/S6 → F-0083: запись по
> симлинку наружу и молчаливая перезапись, fix 96470e9) — и
> подтвердился ровно (доли 0.00/0.17). RED TOOL-ABSENT (артефакт
> RULE-GENESIS-R1-RED.txt, печать 29ca8f85): candidate-suite 0/12 на
> git-archive-снапшоте 02a02bc; первая печать f2c46b3e аннулирована
> перепечаткой до первого коммита (баг mkdir в make_root —
> FileExistsError на проверке 1). Реализация 940cc7a: манифест
> lab/rule-genesis.jsonl (35 строк), прибор bin/rule_genesis.py
> (правила — id из policy.json fail-closed; коды — сырой регэксп вне
> тест-регионов, конвенции импортируются из write_closure; реактивный
> исток валидируется живым F-случаем lab/failures; конструктивный с
> F-origin краснит), гейт «генезис правил» (контур A, 41-й,
> git/∀/FAIL), regen матрицы областей (41), suite
> tests/test_rule_genesis.py 12/12 POSIX+Windows, манифест 106→107
> Python, registry E-0119. Инциденты GREEN (все до коммита): подстрока
> F-случая в suite (родительный падеж), мутант проверки 12 — дубликат
> маскировал origin-валидацию, переделан в замену строки; RED после
> фиксов побайтово идентичен запечатанному. CI candidate 940cc7a
> success с первого раза (run 47574420185). Метрики живых
> срабатываний («мёртвая толщина», «живой отказ») не измеряются —
> runs/** untracked, открытый вопрос владельцу. Фаза C закрыта — далее
> волны D–L PLAN-AUTONOMY (docs/PLAN-AUTONOMY.md).

> **Закрытие 05.12.2026, WRITE-CLOSURE-R1 (E-0118 → closed, claim C-0387).**
> Фаза C №11 PLAN-AUTONOMY; спека утеряна — скоуп восстановлен из кода/recon:
> closure_probe (E-0114) судит write-маркеры только в телах tool-функций
> против реестра, production-записи комнаты вне инструментных тел не измерял
> никто. Baseline e82c67a: ровно 10 инфра-функций (journal.rs
> open/append/quarantine, loopmod.rs write_beneath/run_task_resume, main.rs
> capabilities/export_journal/journal_durability/init_mode, relay.rs run),
> учёт 0, prereg-таблица 10:10, печать a67187f5 (schema 2, до кода). RED
> TOOL-ABSENT (артефакт WRITE-CLOSURE-R1-RED.txt, печать ef3b79a4):
> candidate-suite 0/10 на git-archive-снапшоте e82c67a, чисто с первого
> раза (проверки substring-safe). Реализация 5ab7727 (+13 файлов):
> манифест lab/write-closure.jsonl (10 строк {key, kind, reason, date}),
> прибор bin/write_closure.py (WRITE_MARKERS импортируется из
> closure_probe — единственное определение записи; классификация
> use-импорты/тесты/tool-тела; ключ — пара (relpath, fn); fail-closed в
> обе стороны; --root/--manifest), гейт «замыкание записи» (контур A,
> 40-й гейт, git/∀/FAIL), regen матрицы областей (40), suite
> tests/test_write_closure.py 10/10 POSIX+Windows, манифест 105→106
> Python, registry E-0118. Инциденты GREEN (все пойманы до коммита, RED
> не затронут): suite 2/10 — temp-корни без closure_probe и его
> зависимости build_registry; составной cfg-атрибут head.rs
> #[cfg(all(test, target_os = "linux"))] не ловился регэкспом (17
> тест-функций в находках); байтовый литерал admission.rs с непарной }
> и многострочная raw-строка loopmod.rs преждевременно закрывали
> тест-модуль; регэксп-путь raw-строк давал ложные начала (r в конце
> обычного литерала) — регэкспы заменены конечным автоматом
> _strip_literals (литералы атомарно, времена жизни не литералы).
> CI candidate 5ab7727 success с первого раза (run 47566333193).
> Gates auto Windows-питон 38/40 оценено 0 FAIL (N/A 2). Closure
> WRITE-CLOSURE-R1-CLOSURE.txt (PASS + ГРАНИЦА: записи легализованы, не
> устранены; прибор судит учёт call-сайтов в git-дереве, не исполнение;
> определение записи делегировано WRITE_MARKERS; манифест не запечатан)
> + claim C-0387. Числа: claims 380, experiments 118 (открытых 0),
> prereg 107, gates 40, probes 35, manifest 106 Python + 4 Rust.
> Residual: C-0358 netns (non-blocking), N/A не PASS. Следующий срез:
> фаза C №12 RULE-GENESIS-R1 (последний прибор фазы C), затем волны D–L
> по PLAN-AUTONOMY.

> **Закрытие 05.12.2026, BRIDGE-POLICY-R1 (E-0117 → closed, claim C-0386).**
> Фаза C №10 PLAN-AUTONOMY; спека утеряна с агентом-2 — скоуп восстановлен из
> кода/recon (policy.json net-правила, loopmod.rs/main.rs default-копии,
> check_net_policy.py константа BRIDGE, фикстуры/черновики карточек,
> make_initramfs resolv.conf). Слепая зона соответствия копий адреса моста
> политике (класс E-0115/E-0116): политика разрешает ровно один net-адрес
> (мост net:10.0.2.2:8790), но адрес размножен по дереву (8 production
> файлов), restrict-гость 10.0.2.15 и nameserver 10.0.2.3 (DNS-резолвер
> initramfs) в коде политикой не разрешены; паритет судит только карточку
> head. Recon: первый срез (2793) с pathspec bin+core-rs дал 11; полный
> pathspec — 14 асимметрий baseline (10 копий 10.0.2.2 + 4 адреса вне
> политики), учёт 0. Prereg sealed 69c65717 (schema 2, до кода; первая
> печать 08903656 аннулирована перепечаткой до первого коммита среза —
> честный счёт 14/20, domain: git по словарю матрицы областей). RED
> TOOL-ABSENT (артефакт, печать 74487102): candidate-suite 0/10 на
> git-archive-снапшоте 87baf40 (первый прогон 1/10 — подстрока «policy» в
> TOOL-ABSENT сообщении, проверка уточнена до «policy.json», переснято
> начисто). Реализация 321c9e8 (+13 файлов): манифест
> lab/bridge-policy.jsonl (20 строк {key, kind, reason, date}: 14 baseline
> + 6 самоупоминаний прибора/гейта/suite), прибор bin/bridge_policy.py
> (семейство и разрешения выводятся из policy.json, поверхность .py/.rs
> вне docs/runs/research/evidence/сборок/policy.json, assert-строки
> исключены, адреса вне /24-семейства вне домена, ключ «relpath|host»,
> fail-closed в обе стороны, --root/--manifest), гейт «политика моста»
> (контур A, 39-й гейт, git/∀/FAIL), regen матрицы областей (39), suite
> tests/test_bridge_policy.py 10/10 POSIX+Windows (контракт custom-main
> применён с первого коммита), манифест 104→105 Python, registry E-0117.
> CI candidate 321c9e8 success с первого раза (run 47561278594).
> Gates auto Windows-питон 37/39 оценено 0 FAIL (N/A 2). Closure
> BRIDGE-POLICY-R1-CLOSURE.txt (PASS + ГРАНИЦА: копии и нелегализованные
> адреса легализованы, не устранены; консолидация, разрешение
> 10.0.2.15/10.0.2.3, restrict-этап 1.3 — решения владельца; прибор судит
> учёт в git-дереве, не исполнение сети; манифест не запечатан) + claim
> C-0386. Числа: claims 379, experiments 117 (открытых 0), prereg 106,
> gates 39, probes 35, manifest 105 Python + 4 Rust. Residual: C-0358
> netns (non-blocking), N/A не PASS. Следующий срез: фаза C №11–12
> (WRITE-CLOSURE-R1, RULE-GENESIS-R1), затем волны D–L по PLAN-AUTONOMY.

> **Закрытие 05.12.2026, JOURNAL-TYPED-R1 (E-0116 → closed, claim C-0385).**
> Фаза C №9 PLAN-AUTONOMY; спека утеряна с агентом-2 — скоуп восстановлен из
> кода/recon (core/journal.py писатель, journal_event.py TYPES, registry_state
> EVENT_TYPES, host_journal валидатор, session_types протокол). Слепая зона
> типизации журналов (класс E-0115): писатель core/*.py производит литералы
> kind без словаря (fail-open), словарь проекции TYPES не знает 4 производимых
> типа и держит 7 вакансий, поле event хост-журнала v2 — произвольная строка,
> EVENT_TYPES держит 3 неиспользуемых. Recon на baseline ed4c4ad: 15
> асимметрий (4 run_type_untyped: assistant/message, run/budget, run/flail,
> run/snapshot; 7 dictionary_type_never_produced; 3 registry_type_never_used:
> admitted, expired, revoked; 1 host_event_untyped), учёт 0. Инцидент
> разведки: первый срез мерил производство по данным runs/**/events.jsonl —
> прогоны untracked, поверхностью не являются; переопределено на call-сайты
> писателя ДО запечатывания prereg. Prereg sealed cdab07df (schema 2, до
> кода). RED TOOL-ABSENT (артефакт, печать 5232704f): candidate-suite 0/10 на
> git-archive-снапшоте ed4c4ad, разведка прогоном. Реализация c7a7577
> (+12 файлов): манифест lab/journal-typed.jsonl (15 строк {key, kind,
> reason, date}), прибор bin/journal_typed.py (fail-closed в обе стороны,
> production = call-сайты core/*.py, --root/--manifest), гейт «типизация
> журнала» (контур A, 38-й гейт, registry/∀/FAIL), regen матрицы областей
> (38), suite tests/test_journal_typed.py 10/10 POSIX+Windows, манифест
> 103→104 Python, registry E-0116. CI candidate c7a7577 красный шаг Selftest:
> вывод suite вне контракта custom-main (ok:/пройдено вместо [ok]-маркеров,
> 0/10 checks при rc=0) → fix 6a255b8 (формат как test_policy_hygiene.py),
> CI success (run 47556232091). Gates auto Windows-питон 36/38 оценено 0
> FAIL (N/A 2). Closure JOURNAL-TYPED-R1-CLOSURE.txt (PASS + ГРАНИЦА:
> словари TYPES/EVENT_TYPES и контракт host-журнала v2 не менялись —
> вакансии легализованы, миграция решение владельца; прибор судит учёт,
> не целостность; данные runs/**/events.jsonl вне git-поверхности; манифест
> не запечатан) + verification-record fd9a285e + печать 60163f92 + claim
> C-0385. Числа: claims 378, experiments 116 (открытых 0), prereg 105,
> seals 128, gates 38, probes 35, manifest 104 Python + 4 Rust,
> claims_audit 135/378, verify_claims --fast 346/0, seal verify-all 128/0,
> live_numbers 0 проблем (README 37→38 гейтов). Residual: C-0358 netns
> (non-blocking), N/A не PASS. Следующий срез: фаза C №10–12
> (BRIDGE-POLICY-R1, WRITE-CLOSURE-R1, RULE-GENESIS-R1) или волны D–L
> по PLAN-AUTONOMY.

> **Закрытие 05.12.2026, POLICY-HYGIENE-R1 (E-0115 → closed, claim C-0384).**
> Фаза C №8 PLAN-AUTONOMY; спека утеряна с агентом-2 — скоуп восстановлен из
> кода/recon (policy.py, check_policy_parity, policy_sync, loopmod.rs). Слепая
> зона согласованности политики (класс T-034 №1): правила, чья пара (tool,
> action) не запрашивается policy_allows вне assert-строк, инструмент вне
> реестра или вне диспетчера — никем не проверялись. Recon на baseline db6f0ba:
> 14 асимметрий (12 rule_not_queried, tool_outside_registry net,
> tool_not_dispatched head), учёт 0. Prereg sealed 3c45dab5 (schema 2, до
> кода). RED TOOL-ABSENT (артефакт, печать 126894c8): candidate-suite 0/10 на
> git-archive-снапшоте, разведка прогоном. Реализация 0402305 (+13 файлов):
> манифест lab/policy-hygiene.jsonl (14 строк {key, kind, reason, date}),
> прибор bin/policy_hygiene.py (fail-closed в обе стороны, счётчики явно,
> --root/--manifest), гейт «гигиена политики» (контур A, 37-й гейт,
> fs/∀/FAIL), regen матрицы областей (37), suite tests/test_policy_hygiene.py
> 10/10 POSIX+Windows (post-RED: UTF-8-декод выхода прибора — Windows locale
> cp1251 давал ложные FAIL подстрок, сиблинг E-0104 тот же артефакт, раскрыто),
> манифест 102→103 Python, registry E-0115. Gates auto Windows-питон 35/37
> оценено 0 FAIL (N/A 2). CI 0402305 success (run 47551738881, все job'ы).
> Closure POLICY-HYGIENE-R1-CLOSURE.txt (PASS + ГРАНИЦА: асимметрии
> легализованы, не устранены; прибор судит учёт, не исполнение; policy.json
> не менялся; net/head остались — решения владельца) + verification-record +
> claim C-0384. Числа: claims 377, experiments 115 (открытых 0), prereg 104,
> seals 125, gates 37, probes 35, manifest 103 Python + 4 Rust, claims_audit
> 134/377, live_numbers 0 проблем. Residual: C-0358 netns (non-blocking), N/A
> не PASS. Следующий срез: фаза C №9–12 (JOURNAL-TYPED-R1, BRIDGE-POLICY-R1,
> WRITE-CLOSURE-R1, RULE-GENESIS-R1) или волны D–L по PLAN-AUTONOMY.

> **Закрытие 05.12.2026, ALLOWLIST-AUTOMATION-R1 (E-0104 → closed, claim C-0383).**
> Фаза B №4 PLAN-AUTONOMY; спека среза была утеряна с агентом-2 — скоуп
> восстановлен из кода/отчётов (T-021 §3, T-034 №1, T-037, recon). Слепой
> квадрант секретов (allowlist tests/, lab/fixtures/, hn-корпус) учтён:
> подавление = строка-легализация {path, pattern_id, reason, date} в
> lab/secrets-allowlist.jsonl; прибор bin/allowlist_audit.py + гейт «allowlist»
> (контур B, 36-й гейт, domain fs/∀/N/A) требуют взаимно-точного соответствия
> манифеста живым подавлениям, fail-closed в обе стороны. Prereg sealed
> d57916f0 (schema 2, до кода). RED @ 2e56ac4: bare gho_-токен в tests/ —
> 0 проблем gate_secrets (слепота прогоном), в docs/ — пойман gh_token;
> инцидент-протокол: первая редакция RED смешала корни — переснята чистыми,
> печать перепечатана. Реализация 7129b0d (+397/−3, 13 файлов): манифест (1
> строка baseline), прибор (--root/--hs), гейт, regen матрицы областей (36),
> suite tests/test_allowlist_audit.py (манифест 101→102 Python) 8/8, живой
> прогон PASS 1 пара 1 строка, gates auto 33/36 оценено 0 FAIL. Фактический
> CI 7129b0d: success (run 47544945155, все 6 job'ов). Closure
> ALLOWLIST-AUTOMATION-R1-CLOSURE.txt (PASS + ГРАНИЦА: слепота легализована,
> не устранена; reason не судится на правдивость; пары, не строки; зоны
> остались константой) + verification-record. Числа: claims 376, experiments
> 114, prereg 103, seals 121+, gates 36, manifest 102+4 Rust, live_numbers
> 0 проблем. Открытых экспериментов 0. Residual: C-0358 netns (non-blocking),
> N/A не PASS. Следующий срез: фаза C приборы №8–12 (POLICY-HYGIENE-R1,
> JOURNAL-TYPED-R1, BRIDGE-POLICY-R1, WRITE-CLOSURE-R1, RULE-GENESIS-R1) или
> волны D–L по PLAN-AUTONOMY.

> **Закрытие 05.12.2026, CLOSURE-PROBE-R2 (E-0114 → closed, claim C-0382).**
> Фаза C №7 PLAN-AUTONOMY: прибор closure_probe переведён с fail-open на
> fail-closed — потеря покрытия (тело не найдено, пустой реестр, нет
> loopmod.rs, нет реестра) краснит rc=1 с именованной причиной, а не даёт
> «0 нарушений» rc=0. Prereg запечатан ДО реализации (c82a1f98…); RED
> старого прибора @ 3a0df0c на мутантах минимального корня
> (CLOSURE-PROBE-R2-RED.txt): M1/M2/M5 — ложный зелёный rc=0 при потерянном
> покрытии, M3/M4 — rc=1 traceback'ом без имени. Реализация 4287f9a
> (--loop/--registry/--out, examined обязателен, suite
> tests/test_closure_probe_r2.py, манифест 100→101 Python). Инцидент:
> битый prereg-JSON (склейка predecessor конкатенацией) покрасил CI
> gates#575 (пре-регистрация 1, утверждения-проверка 2, C-0082) —
> починен в 338c759, фактический CI success (run 47539757862). GREEN:
> suite 7/7 (M0–M6; M6 write-в-обёртке — усиление из RED-находки),
> живой прогон rc=0 покрытие 6/6 нарушений 0 (closure-check.txt),
> prereg check 102/102 без [FAIL]. Closure CLOSURE-PROBE-R2-CLOSURE.txt
> (PASS + ГРАНИЦА) + verification-record, запечатано 999acf98….
> Числа: claims 375, experiments 113, prereg 102, seals 119, manifest
> 101+4 Rust, claims_audit 132/375, live_numbers 0 проблем. Открытых
> экспериментов в реестре 0. Residual: C-0358 netns (non-blocking), N/A
> не PASS. Следующий срез: E-0104 ALLOWLIST-AUTOMATION-R1 (нужен recon)
> или фаза C приборы №8–12, волны D–L.

> **Закрытие 05.12.2026, PARAPHRASE-RECALL-R1 (E-0103 → closed, claim C-0381).**
> Prereg lab/prereg/PARAPHRASE-RECALL-R1.json запечатан ДО реализации
> парафраз-набора (09f93631…); в bin/gate_recall.py добавлены 10
> inject_*_paraphrase + PARAPHRASE_SCENARIOS + флаг --paraphrase (коммит
> 3639016). Прогон на HEAD: recall 7/10 must_catch, void 0, baseline чист —
> отчёт research/outputs/gate-recall-paraphrase.txt (sealed). Главная находка:
> 3 dropped-класса = ЛИТЕРАЛЬНАЯ привязка, дословный экзамен завышал
> покрытие — doc-drift (live_numbers DOCS фиксирован, WHERE-I-STOPPED
> exempt), invented-number (gate_docs — только (док,regex,цель)-тройки в
> CONTINUE.md), task-spec (gate_requirements парсит только `## R-NNNN`).
> Follow-up F-PGR-1/2/3 в closure; парафраз-набор — постоянный регресс
> (--paraphrase). Инцидент-плюс: POSIX-литерал пути чекаута в исходнике
> инжектора покрасил живые гейты на самом инструменте — пойман
> preflight, fail-closed контур сработал на авторе. Closure
> PARAPHRASE-RECALL-R1-CLOSURE.txt (PASS с находками + ГРАНИЦА) +
> verification-record, всё sealed. Числа: claims 374, experiments 112,
> prereg 101, seals 116, gates 35, manifest 100+4, claims_audit 131/374;
> live_numbers 0 проблем. Открытых экспериментов в реестре по-прежнему 0.
> Следующий срез: E-0104 ALLOWLIST-AUTOMATION-R1 (спека детального списка
> утеряна с агентом-2 — скоуп восстанавливается из кода/плана) или фаза C
> приборы (CLOSURE-PROBE-R2 первым — fail-open→fail-closed).

> **Registry-триаж 05.12.2026 (894c422): 0 open/running в lab/.** 14 «вечных»
> экспериментов (E-0025 running, E-0054…E-0063, E-0066/68/69, E-0075, E-0078)
> закрыты как superseded — каждый получил NEEDS_CHANGES на review, работа
> завершена в successor-цепочках (C-0346…C-0354); conclusion →
> research/outputs/REGISTRY-OPEN-TRIAGE.txt (карта поглощения + граница:
> вердикты не пересмотрены, NEEDS_CHANGES ≠ PASS). Все 14 prereg уже были
> запечатаны — покрытие gate «печати» сохранено (113/0). Открытый вопрос
> семантики: в словаре статусов нет void/failed — если владелец хочет
> отличать «superseded/NEEDS_CHANGES» от «closed-PASS», это отдельный срез
> схемы реестра. Числа: experiments 111 (100 closed/7 retro/4 case), seals 113,
> claims 373, prereg 100; live_numbers 0 проблем.

> **Закрытие 05.12.2026, GATE-SECRETS-V2-R1 / J-05b (E-0113 → closed, claim C-0380).**
> Prereg lab/prereg/GATE-SECRETS-V2-R1.json запечатан ДО канонического RED-прогона
> (3ea89cbd…, допечатан d7dd9b51 после добавления полей схемы primary_metric/
> stopping_rule — критерии не менялись, урок: prereg schema 2 требует эти поля);
> RED-артефакт research/outputs/J05B-SECRETS-RED.txt + closure
> GATE-SECRETS-V2-R1-CLOSURE.txt (PASS + ГРАНИЦА) + verification-record, всё sealed
> (печати 109→112). Числа: baseline d7aa1f0 — 0/11 новых классов и 0/5 новых расширений
> при 22 инъекциях (+3 ложных срабатывания на allowlist-зонах); candidate — 19/19 с
> верным pattern_id, allowlist чист; suite test_published_scan.py 38/38; живое дерево
> gate_secrets 0 проблем; CI 47524920540 success. Понижение типа свидетельства
> зафиксировано честно: реализация влита до prereg (663df05, fe1ec4e) — критерий до
> RED-прогона, не до реализации (ср. NC-020). Урок механики: verify_claims матчит
> ожидание по stdout команды (эхо check_artifacts), не по тексту артефакта —
> expectation без экранированных скобок (фикс 33e54bb); claims-coverage.json
> регенерируется coverage.py --out при каждом новом claim. Живые числа: claims 373,
> experiments 111, prereg 100, seals 112, gates 35, manifest 100+4, claims_audit
> 130/373; live_numbers 0 проблем, lab validate связен (111), check_artifacts
> C-0380/C-0379 ok, seal verify-all 112/0. Все HSJ3- и J-05-линии закрыты; в реестре
> остаются 13 open + 1 running экспериментов ранних волн (E-0054…E-0078 — отдельный
> разбор, не блокер CI). Следующая работа по PLAN-AUTONOMY фазы B/C
> (срезы №2–6, приборы №7–12) требует новых prereg.

> **Закрытие 05.12.2026, HSJ3-CHAIN-R1 (E-0110 → closed, claim C-0379; агенты нет — координатор
> работает один).** Closure-пакет: research/outputs/HSJ3-CHAIN-R1-CLOSURE.txt (PASS + ГРАНИЦА)
> + HSJ3-CHAIN-RED.txt (RED-свидетельство T-005, перенесено из C:\111\agent2\workspace\hsj3-red)
> + verification-record; оба артефакта sealed (печати 107→109). E-0111/E-0112 (hash-carriers
> accept.py) закрыты тем же conclusion — по прецеденту E-0067/E-0097; W03 Review3 9/9,
> W18 13/14 до коммита (scope-check на незакоммиченные closure-файлы — закрывается этим
> коммитом). Свежие GREEN-прогоны на 0ec4f37: frame_vector ok (chain_head==b5c4dcd1),
> journal_chain 4/4, forgery ok, false_done 3/3, accept 24/24, review3 7/7, integrity 6/6,
> plugin journal.test.js 10/10, cargo 202/202 (T-031), CI 47521947075 success.
> Граница зафиксирована честно: валидный префикс без Commit и полный recompute-forgery всей
> цепочки парсером неотличимы — детекция через require_commit/committed + host_match.
> Расхождение prereg↔impl (journal_frame_v3.json/test_hsj3_chain.py → фактически
> vectors/journal_frame.json + распределённые кейсы) зафиксировано в closure.
> Живые числа: claims 372, experiments 110 (open: 0 HSJ3-линии), prereg 99, seals 109,
> gates 35, probes 35, manifest 100+4, claims_audit 129/372; live_numbers 0 проблем,
> lab validate связен, check_artifacts C-0379 ok, seal verify-all 109/0.
> Следующее по handoff-приоритету: J-05b (gate_secrets v2) — prereg → RED → closure
> по стилю этого среза (фактура есть в отчётах T-021/T-030/T-034/T-035/T-037/T-038/T-040).

> **Correction 05.12.2026, CI selftest 47510981995/47515940180 (триаж T-036 агент-2, интеграция координатора).**
> Красный selftest-job на b968608/5ea1893 — не K02-1 и не J-05b: R2-коррекция E-0112
> (создана в T-029, d7aa1f0) записала в `baseline_sha256` CRLF-worktree-хэш carrier
> HSJ3-ACCEPT-BASELINE-R1.json (afab73ef), а канонические LF-байты checkout/CI дают
> c5e1b042 (он же в sidecar) → review3 8/9, каскад W18 13/14. Фикс: R2-пин переписан
> на c5e1b042, печать R2 перепечатана (8e3d0cad → 7fdf84e7), R1.json нормализован
> LF-байтами (content-identичен). Второй дефект того же рана: test_host_journal_authority_review
> strict-local-utf8 строил фикстуру чужого журнала с не-UTF8 payload без `allow_non_utf8`
> (пропущен при K02-1) — добавлен флаг. Оба исправления верифицированы в WSL:
> authority_review 7/7, review3 9/9. Урок: baseline-хэши в prereg писать по CI-канону
> (LF blob), не по worktree-байтам — долг записан в очередь срезов.

> **Обновление 05.12.2026, пост-ревизия L-05+K-00 (62556fc, 1a9825e; проверки агента-2 T-001/T-003/T-006).**
> Независимое ревью агента-2 нашло два дефекта L-05+K-00: (а) N/A-строка `--skip` была мёртвой —
> `only=` исключал suite из run_manifest, поэтому цикл печати known-residual в hs.py не срабатывал;
> (б) регрессия tests/test_ci_rust_prefetch.py — точный матч `run: python bin/hs.py selftest`
> сломан добавлением `--skip test_bridge_net_namespace.py` в gates.yml. Коммит 62556fc: печать
> N/A-строки skipped-suite перенесена до run_manifest, prefetch-тест матчит run по префиксу,
> удалена дубль-строка NC-001 в NOT-CLAIMED.md:32. Отдельно закрыт AttributeError в
> test_dual_root_docs (runs/exp-ci-residuals/t003-w11-full-2623.txt): gate_seals дёргал
> `seal_mod.coverage(root)` напрямую — на stub'е bin/seal.py без coverage падал краш прибора
> вместо красного гейта; 1a9825e — getattr-guard + fail-closed строка «seal.py: нет
> coverage(root) — гейт печатей неполон», origin-чек dual_root_docs терпим к добавочной проблеме
> (`"seal-code-B" in seal_origin`), NOT-CLAIMED.md добавлен в w11-фикстуры test_dual_root_docs
> и test_gate_loop_disables_subprocess_bytecode. Независимая проверка агента-2 на HEAD:
> tests/test_gates_w11.py — 16 checks, 0 failures. CI: success run 47493284792 (gates, 1м30с).
> Живые числа после правок: claims 371, prereg 99 (HSJ3-CHAIN-R1 запечатан, печать d371dd7e…),
> seals 107, experiments 110, failures 87, gates 35, probes 35, manifest 99+4; live_numbers — 0 проблем.

> **Обновление 05.12.2026, L-05+K-00 SELFTEST-SPLIT-R1 / CI-RESIDUAL-BADGE-R1.** Selftest в CI
> разделён: блокирующая часть — `hs.py selftest --skip test_bridge_net_namespace.py` (негативные
> тесты прибора), известный residual netns (C-0358, positive B) вынесен в отдельный non-blocking
> шаг с continue-on-error и честной меткой «known-residual C-0358»; hs.py selftest получил
> `--skip ID` (исключённый suite честно печатается как N/A-строка «known-residual»). README:
> бейдж gates у заголовка. Граница: residual остаётся residual'ом — N/A ≠ PASS, непройденный
> netns positive B в CI-контейнере не объявлен починенным, он больше не красит блокирующий контур.



> **СТОП 26.11.2026 / HANDOFF.** Владелец остановил техническую работу и попросил записать
> продолжение для следующего агента. Полная передача — [`docs/NEXT-AGENT-HANDOFF-2026-11-26.md`](NEXT-AGENT-HANDOFF-2026-11-26.md).
> Stop-point baseline — `3630801f31e2e0d0174de07c75faf72255e7fb59`; на момент остановки он был
> локальным, `origin/main` = `a907126`. Сопровождающий handoff commit/push сохраняет `3630801`,
> E-0090/E-0091 candidate state и evidence; актуальный HEAD после push сверять `git rev-parse HEAD`.
> E-0089 list runtime candidate: focused Rust 8/8 Windows/POSIX; полный WSL regression 210/0 и
> Windows 165 passed / 3 старых platform failures выполнены **до** изменения embedded registry state.
> E-0090 append-only description v4: registry 40/40 и list contract 8/8 Windows/POSIX; genesis snapshot
> и prefix seq=0..9 byte-exact, `active=[]`, list остаётся quarantined. E-0091 sealed W03 successor:
> Review3 9/9 Windows/POSIX, исторические sealed W03 файлы не переписаны. W18 development 14/14 —
> **не clean-clone PASS**. Последний `lab validate` — 91/7. Последние полные gates не завершены:
> `WinError 32` при очистке `C:\Users\Admin\AppData\Local\Temp\hs-gates-copy-6v_o8vpg`, rc=1,
> evidence SHA-256 `aac926a1a137f845e5b6c17e6db7bdbabed3847221edc2b170dd14941de40255`.
> C-0364, E-0089/E-0090/E-0091 closure, полный Rust regression после нового state, clean Windows
> selftest, clean-clone W18, independent review, claims/coverage/conclusion и CI остаются открытыми.
> Утверждённый план — `C:\Users\Admin\.qoder\plans\final-river-bison.md`. Продолжать техническую
> работу только после нового разрешения владельца; DSH/`app.asar`/`~/.dsh`, sealed history, gates,
> thresholds, corpora и production activation не трогать.

> **Обновление 05.12.2026, C-0378 CLOSURE (E-0109 J-05 PUBLISHED-SCAN-R1).** Слепая зона F9 устранена:
> первый проход gate_secrets не обходит SKIP_DIRS (runs/, parts/), но runs/exp-ci-residuals добавлен в
> git принудительно (git add -f) — published-поверхность оставалась вне сканера секретов. Прибор:
> `tracked_scan(root, seen)` в bin/hs.py — второй проход по ровно tracked-файлам (git ls-files -c -z)
> теми же SECRET_PATTERNS с дедупликацией по (путь, строка); отчёт tracked/scanned/skipped_parts/
> skipped_filtered; нет .git (снапшот git archive, мини-дерево selftest) → na с причиной (не PASS);
> git не найден/сломан/превысил 60 с на дереве с .git → проблема fail-closed (не вакуумный зелёный);
> parts/ исключён с причиной (счётчик skipped_parts, NC-023); untracked вне контракта. Suite
> tests/test_published_scan.py (11 проверок, манифест 99 Python + 4 Rust, minimum_checks 10):
> suite нашёл баг прибора (report.scanned не инкрементировался) — починен. Prereg E-0109 запечатан ДО
> канонического RED (1ed03ea6…). RED: снапшот bfe67c4 + git init + git add -A -f + tracked-ключ в
> runs/exp-ci-residuals/ — baseline gate_secrets 0 находок в runs/ при 5055 tracked-файлах (слепота),
> candidate 1/1 (research/outputs/J05-PUBLISHED-RED.txt, 9496046b…). GREEN: suite 11/11 rc=0; gates
> «секреты: 0 проблем»; instrument_domains 35/35; гейтов 35 (не менялось). Посадки 3/3 + база 0/0 на
> /tmp/j05-plant (батч 2639): tracked-секрет в runs/ → 1/1; tracked-секрет в docs/ → ровно 1 проблема
> (дедуп не удваивает); git сломан → fail-closed проблема; отрицательные контроли 2/2: untracked в
> runs/ → 0 находок, tracked parts/ → 0 находок и skipped_parts++ (не красит). Closure
> research/outputs/PUBLISHED-SCAN-R1-CLOSURE.txt (0a464bf4…; Вердикт: PASS, Посадок: 3/3, секция
> «Граница (что это не доказывает)») + паспорт проверки (sha256:901021b6…); NC-023 в NOT-CLAIMED.md.
> Замечание о поверхности WSL: гейт «утверждения-проверка» в контуре a краснеет на /mnt/c
> платформенно («python: not found» — нет python-алиаса; в CI python есть) — пре-существующее
> свойство среды, не дефект J-05; claims проверены WINGPY --fast отдельно. Граница: скан
> published-поверхности, не история git (ключ из старых коммитов — отдельный эксперимент); parts/
> вне сканера (NC-023) — N/A с причиной, не гарантия; na не PASS; полный CI-PASS не заявлен
> (residual C-0358).
>
> **Обновление 04.12.2026, C-0377 CLOSURE (E-0108 J-04 VACUOUS-ZERO-R1).** Класс «пустая область
> долга → вакуумный зелёный ноль» устранён: в чистом клоне runs/ отсутствует (.gitignore), и prereg.debt
> печатал нулевой счётчик долгов с кодом успеха (F10 внешнего аудита). Теперь: пустая область →
> «N/A: область пуста (причина)» с отдельным кодом rc=3 (EMPTY_AREA); пустой lab/prereg → MissingData
> rc=1 (debt и check); review_debt при CLAIMS.md без строк-утверждений → N/A rc=3; честный ноль на
> непустой области сохранён (rc=0, suite-проверки). Прибор: bin/prereg.py (area_state,
> EMPTY_AREA_CODES), bin/review_debt.py, suite tests/test_vacuous_zero.py (12 проверок, манифест
> 98+4). Prereg E-0108 запечатан ДО RED (e9c7ff48…). RED: снапшот aff970d + подложенный candidate-
> suite — 8 провалов из 12 (J04-VACUOUS-RED.txt, 25005eb8…); важно для честности: git-archive-снапшот
> содержит tracked runs/exp-ci-residuals (git add -f), поэтому прямой прогон на снапшоте — честный
> ноль непустой области, вакуумная сторона показана мини-деревом suite. GREEN: 12/12 Win (WINGPY 3.13)
> + POSIX (3.14). Посадки 4/4 + база 2/2 на /tmp/j04-plant (клон без runs/ → rc=3; пустой runs/ → rc=3;
> пустой lab/prereg → rc=1; CLAIMS без строк-утверждений → rc=3; база: зарегистрированный runs/exp-a →
> rc=0). Инвентаризация команд долга: audit.py уже честен (WARN «нет runs/index.json»); hs.py/pointers.py
> /gate_probe.py — «долг» только в прозе. Closure research/outputs/VACUOUS-ZERO-R1-CLOSURE.txt (Вердикт:
> PASS, Посадок: 4/4, секция «Граница (что это не доказывает)») + паспорт (sha256:1367bbb4…);
> check_artifacts C-0377 rc=0; паспортов 8/0. Числа: claims 370, prereg 95, печатей 101/0, lab 106/7,
> verify --fast 338/0 (WINGPY), гейтов 35 (не менялись), NC-022 в NOT-CLAIMED.md. Граница: инвентаризация
> на дату — не полный список будущих команд; новые команды долга обязаны повторять трихотомию
> ok/N-A/MissingData на уровне suite; N/A не PASS; полный CI-PASS не заявлен (residual C-0358).

> **Обновление 04.12.2026, C-0376 CLOSURE (E-0107 J-03 POINTER-DOMAIN-R1).** Гейт ссылок расширен до прибора указателей: новый `bin/pointers.py` (~200 строк) сканирует backtick-пути и bare-ячейки таблиц в *.md; конвенция репозитория — пути ОТ КОРНЯ; S_PATH_AMBIGUOUS (резолв только от документа или в разные цели) красит всегда (∀, вне храповика); битые указатели — храповик `research/pointer-ratchet.json` (baseline снят с checkout-поверхности: broken 167 / exists_elsewhere 22 — батч 2615; больше baseline красит, меньше — можно, храповик обязан убывать); нет храповика — MissingData rc=1 (не вакуумный PASS); N/A-классы со счётчиками: data-зоны runs/, parts/, target/, proofs/ + компоненты target/boot (gitignored-каталоги), плейсхолдеры lab/prereg/H-XXXX, диапазоны lab/failures/F-NNNN.., приват-зоны room/, home/, ID-ссылки docs/ADR-NNN / lab/experiments/E-NNN, внешние хосты; исключённые скоупы docs/research/external/, cross-audit/, parts/ (внешние ревью, субпроекты, сырые свидетельства); gate_links делегирует модулю там, где он есть — мини-деревья негативных тестов деградируют до md-ссылок без исключения; число гейтов не менялось (35), матрица областей без дрейфа. Prereg E-0107 запечатан ДО RED (sidecar `6f60c9a9…`). RED: снапшот 0a74c3d + подложенный прибор — 3 × S_PATH_AMBIGUOUS (PROPOSAL-0002 ×2, DECISIONS-R5 ×1) + excess interim-храповика 172/107, «[FAIL] ссылки: 4 проблем» в контуре B, rc=1 (`research/outputs/J03-POINTERS-RED.txt`, `755c1e12…`). Ключевой урок среза: baseline храповика обязан сниматься с checkout-поверхности, не с живого Windows-дерева — Windows скрывает case-несовпадения (docs/cycle.md vs CYCLE.md, 41 токен: CI видит битыми) и gitignored-каталоги; расхождение 107 live против 172 checkout разобрано (батч 2614), 5 сборочных указателей выведены в data-зону N/A. GREEN: ambiguous=0 (3 docrel-фикса; 6 каталогов сняты правилом «от корня» без правок текста), pointers --check rc=0, gates circuit b «[ok] ссылки: 0 проблем» (20 ok + 1 N/A), lab validate 105/7 (E-0107 привязан до RED), verify_claims --fast 336/0, seal verify-all 96/0, instrument_domains --check 35/35. Selftest: 2 новые негативные пробы ok («ловит docrel-двусмысленность», «требует храповик — MissingData»); дифф [FAIL]-строк против чистого HEAD — 0 новых провалов, все 7 локальных общие с HEAD (пре-существующие: w11-мини-деревья без NOT-CLAIMED.md после J-02 coverage-гейта, живой guard rc=2 в test_activation_guard_coverage — follow-up вне J-03, кандидат в следующий срез). Посадки 4/4 на /tmp-кандидате + база 0/0 (батчи 2616–2617; первая попытка 2615 имела красную базу из-за sed-артефакта посадки — честно отмечено в closure). Триаж остатка: NC-021 в NOT-CLAIMED.md (чужие репо в ADOPTION/P38/LEXSPEC, удалённые черновики, плановые инструменты фаз K/L, case-несовпадения, приват-зоны — приняты в baseline, история не переписана; каждая правка опускает baseline). Closure `research/outputs/POINTER-DOMAIN-R1-CLOSURE.txt` (Вердикт: PASS, Посадок: 4/4, Храповик указателей: 167/22, секция «Граница (что это не доказывает)») + паспорт проверки. Замеры скоупа: 259 проблем (2611) → после N/A-классов и фиксов 189 битых на checkout → храповик 167/22. Носители чисел тем же коммитом: CLAIMS.md +C-0376 (369), registry 105, PLAN-AUTONOMY 369/105/94, PLAN-AND-PREREGS «Выполнен 04.12.2026 (E-0107, C-0376)», README (369), claims-coverage/audit-report перегенерированы после артефакта. Следующие: J-04 VACUOUS-ZERO-R1 (№49, ~1.5ч), затем J-05 PUBLISHED-SCAN-R1, срез доверия K-00/L-05; follow-up: selftest-мини-деревья w11 без NOT-CLAIMED.md (2 провала) + живой guard rc=2 — пре-существующие, не J-03.
>
> **Обновление 04.12.2026, C-0375 CLOSURE (E-0106 J-02 SEAL-COVERAGE-R1).** ∀-семантика печатей пре-регистраций:
> `gate_seals` = `seal.verify_all` + новый `seal.coverage` — знаменатель `lab/prereg/*.json`; закрытый эксперимент
> реестра обязан иметь печать (closed_unsealed красит), незапечатанный prereg обязан иметь disposition
> {sealed-retro/open/withdrawn} в `lab/prereg-coverage.json` с кодом в NOT-CLAIMED.md (молчаливое допечатывание
> запрещено); sealed-retro без печати и open/withdrawn с печатью — противоречие; пустая область → MissingData.
> Декларация flip: self-traces/∃/N/A → registry/∀/N/A (ADR-0063), матрица research/instrument-domains.json +
> таблица VERIFICATION-METHODS перегенерированы тем же коммитом, 35/35, --check rc=0. RED на git-archive-снапшоте
> e40a23d с подложенным прибором: 24 проблемы (12 closed_unsealed + 12 нет disposition), rc=1, гейт «печати» FAIL
> (J02-SEALS-RED.txt, ca611ffc…); GREEN: closed_unsealed=0, 12/12 sealed-retro (E-0031..E-0044), 93/93 prereg
> запечатаны (12 ретроактивно 04.12), verify-all 94/0, coverage rc=0, circuit b «[ok] печати: 0 проблем»; посадки
> 3/3 на /tmp-снапшоте (снятие печати закрытого → rc=1; противоречие disposition → rc=1; пустая область →
> MissingData rc=1). Эпистемическое обязательство: ретро-печать не восстанавливает «ДО RED», вердикты
> C-0324/C-0327–C-0336 пониженного типа (NC-020 в NOT-CLAIMED.md). Prereg SEAL-COVERAGE-R1 запечатан до RED
> (55e9dbb4…); паспорт проверки валиден (check_artifacts rc=0, check-all 6/0). Числа: claims 368, prereg 93,
> печати 93/93, экспериментов 104, гейтов 35. Граница: coverage проверяет покрытие и словарь dispositions, не
> качество вердиктов закрытий; декларация области не доказывает её правильность; полный CI-PASS не заявлен;
> N/A не PASS. Следующее: волна 1 J — J-03 POINTER-DOMAIN-R1 (№47), J-04 VACUOUS-ZERO-R1 (№48); после волны 1 —
> срез доверия K-00+L-05.

> **Обновление 04.12.2026, C-0374 CLOSURE (E-0105 J-01 INSTRUMENT-DOMAIN-MATRIX-R1).** У всех гейтов обоих контуров (35 после нового гейта «области приборов» в контуре B) объявлены docstring-поля `domain:` (git/fs/registry/self-traces), `quantifier:` (∀/∃), `empty:` (N/A/FAIL; empty:PASS запрещён); `bin/instrument_domains.py` (--check/--write) строит `research/instrument-domains.json` из gate_circuits() (знаменатель — код контуров, не следы парсера) + таблицу в docs/VERIFICATION-METHODS.md; гейт красит необъявленное поле, значение вне словаря, empty:PASS, дрейф матрицы против живого пересчёта и дубликат гейта. RED на 78530eb: 1/35 объявлено, 102 проблемы, rc=1 (J01-DOMAINS-RED.txt); GREEN: 35/35, rc=0; посадки 3/3 на мини-дереве (удаление domain → rc=1; empty:PASS → rc=1; tamper матрицы → дрейф rc=1). ADR-0063; prereg запечатан до RED (5a6813ef…); паспорт проверки C-0374 построен и валиден (check_artifacts rc=0); verify --fast 334/335 на Windows (1 провал устранён: команда claim заменена на check_artifacts), WSL-прогон 333/335 — платформенный артефакт «python: not found» (прецедент MANIFEST-PLATFORM-NA-R1, не регрессия); claims 367, prereg 92, seals 80/0, экспериментов 103, гейтов 34→35 (README/depths тем же коммитом). Гейт «ссылки» остался красным (12 известных битых путей от корня в markdown-ссылках — класс J-03, не регрессия J-01). Разобраны третий аудит (4 ракурса: фаза K №57–65, cross-audit-3lenses) и четвёртый (CI-скорость: фаза L №66–75, cross-audit-ci-speedup); рамка L-00: каждое ускорение = prereg «detection не упал», запреты QEMU/журналы-кэш/disposable_copy/смешение бейджей. Граница: декларация области не доказывает её правильность; gate_seals честно задекларирован self-traces/∃/N/A (чинит J-02); полный CI-PASS не заявлен; N/A не PASS. Следующее: волна 1 J — J-02 SEAL-COVERAGE-R1 (№46), J-03 POINTER-DOMAIN-R1 (№47, сабагент), J-04 VACUOUS-ZERO-R1 (№48, сабагент); после волны 1 — срез доверия K-00+L-05.

> **Обновление 04.12.2026, C-0373 CLOSURE (E-0102 VERIFICATION-RECORD-R1).** Машиночитаемый паспорт проверки verification-record-v1 (`bin/verification_record.py`) прикрепляется к closure-артефакту: commit, interpreter, toolchain, живые числа дерева (claims/prereg/seals/manifest/experiments), generated_at UTC, self-seal sha256 канонического JSON. `check_artifacts` для closure-claims с датой >= 04.12.2026 требует паспорт рядом с артефактом: отсутствие/тампер/неполнота — rc=1 (fail-closed), claims до cutover не тронуты. Backfill-паспорта C-0370/C-0371/C-0372 (PRE-E0102, история не переписана). RED 8/10 провалов на git-archive-снапшоте baseline `aa43574` Win+POSIX (e0102-verrecord-red-*), GREEN 10/10 Win/POSIX (`bc56ba2`, e0102-verrecord-green-*). Prereg `VERIFICATION-RECORD-R1.json` (2580f10b…) запечатан до RED. Граница: паспорт — условия прогона, не корректность артефакта; привязка к commit/числам, не к байтам (CI-секция follow-up не инвалидирует паспорт). Начата исследовательская программа универсальной организации: `docs/RESEARCH-UNIVERSAL-ORGANIZATION.md`, задачи 38–44 (TASKS.md, раздел J); правило аудита владельца — п.5 правил ведения TASKS.md.

> **Обновление 04.12.2026, C-0372 CLOSURE (E-0101 REGISTRY-CARD-LIST-R1).** Карта list привязана к производному реестру: append-only событие seq=11 (type=quarantined, body card+card_sha256+reason) закрывает «карта не в реестре» из границы E-0098. `registry_state.derive` читает card из non-candidate событий и валидирует привязку при каждом чтении: путь внутри lab/tools/cards/, schema_version=tool-card-v1, id==tool_id, tool_card.validate пуст, card_sha256==sha256 файла; `check_files` дополнительно проверяет существование/валидацию карты и дайджест-пин. Тампер карточки красит `registry_state --check` rc=1 (поймано в зеркале: подмена kind → «не валидна», дайджест-мутация → «расходятся»). Допуск не меняется: list остаётся quarantined (authorize → S13_TOOL_INACTIVE), active пуст, history без candidate/active. Suite `tests/test_registry_card_list.py` (10 checks, зеркало дерева в temp): RED 6/10 провалов на git-archive-снапшоте baseline `8ad2908` Win+POSIX (e0101-card-red-windows/posix), GREEN 10/10 Win/POSIX (e0101-card-green-windows/posix). Manifest 96+4. Prereg `lab/prereg/REGISTRY-CARD-LIST-R1.json` (7337ed81…) запечатан до RED. Candidate `d7c2cc1`, green-артефакты `67a1baa`. Rust не менялся: loopmod embeds state через include_str! и перечитает его при следующей сборке. Граница: card pointer — не допуск (admission только owner-событием с подписью), head без card_sha256-пина (байты пинует test_head_cards), check_files ловит валидность/владельца карты раньше дайджеста. CI: см. follow-up-секцию closure-артефакта.
> **Обновление 04.12.2026, C-0371 CLOSURE (E-0099 ACTIVATION-GUARD-COVERAGE-R1).** Guard `bin/activation_guard.py` переписан с head-only на по-инструментную модель: SEALED["covered_tools"]=["head","list"], tool_classifications (head: declarative 4 / enforced_runtime 2; list: declarative 5 / enforced_runtime [max_entries]), matrix_sections {head: "classification", list: "list_card.classification"}, скан политики по токенам своего инструмента (шум чужих секций убран). Новый suite `tests/test_activation_guard_coverage.py` (10 checks, мини-дерево head.json+list.json+head.rs+loopmod.rs): RED 10/10 на baseline `618769a` (red-windows `f9731d2f…`, red-posix `60746f35…`), GREEN 10/10 Win `357ec9c4…` / POSIX `6506f495…`. Старый `tests/test_activation_guard.py`: check'и 1–2 переведены с list на sentinel ghost, регресс 10/10 Win+POSIX. Correction `lab/prereg/ACTIVATION-GUARD-COVERAGE-R1-SUITE-CHECKS-CORRECTION.json` (E-0100, sha `65d88e16…`), исходный prereg `9166e1f7…` не редактировался. Candidate `acad1de` (amend `2950d74`, родитель `618769a`). Заявленный прогон на чистом HEAD: activation_guard --write rc=0 «проблем: 0», «активных: 0», «матрица: зелёная», «покрыты матрицей: head, list» (`ae1b5672…`). Closure-батч: verify_claims --fast 332/0, gates auto Win 32/34 + 2 N/A, coverage 364/364 strict 213/361 ANCHORED_WEAK, audit FAIL «- нет», lab validate 100/7, prereg 89/89, manifest 95+4, seal verify-all 77/0, live_numbers: 2 исправления README (claims 364). Registry: E-0099 и E-0100 closed (`f19c6cc2…`), CLAIMS.md C-0371. Independent review PASS, 0 блокирующих (`c98f46b5…`); conclusion — `research/outputs/ACTIVATION-GUARD-COVERAGE-R1-CLOSURE.txt`. Граница: guard не активирует list (covered_tools), K9_proven не выдаётся, list остаётся quarantined; declarative-лимиты (4+5) не принуждаются runtime — блокируют activation-утверждения; скан guard'а — подстрочный по политике/карточкам, не по бинарнику. CI: см. follow-up-секцию closure-артефакта.
> **Обновление 04.12.2026, C-0370 CLOSURE (E-0098, W12 list card matrix).** Матрица enforcement покрывает второй инструмент: карточка `lab/tools/cards/list.json` — первый инструмент кроме head с запечатанной карточкой tool-card-v1 (3489 байт, sha `2cce4b7d…`: kind=directory_read, 11 лимитов, выход entries ≤ 100 + remainder + truncated, determinism lexicographic, 4 примера; `tool_card --check` rc=0 Win/POSIX) + SEALED-секция list_card в `bin/enforcement_matrix.py` (`ec341594…`→`b46abf5b…`): 11 лимитов + выход max_entries классифицированы 1 enforced_runtime (max_entries: LIST_LIMIT=100, 8 негативных контролов w12_list_* в loopmod.rs) / 6 enforced_construction (max_bytes_read, max_files, max_depth, max_processes, write_bytes, broker_requests — строение tool_list_in) / 5 declarative (wall_ms, cpu_ms, memory_bytes, output_bytes, max_open_fds — не принуждаются, блокируют activation-утверждения через guard E-0096); привязка outputs.entries.max == LIST_LIMIT; каждый дрейф → rc=1; секция head побайтово не меняется (suite E-0095 10/10 Win/POSIX, вывод = эталон); head-only дерево остаётся rc=0 (контракт suite E-0095); `test_head_cards` эволюционировал раскрыто: v1-карточки {head, list}, head единственная canonical head, 17/17 Win/POSIX; manifest 94 Python. Sealed prereg `lab/prereg/W12-LIST-CARD-MATRIX-R1.json` (sha `1f5c78bf…`); baseline `186eb66`; RED на git-archive-снапшоте baseline: 10/10 FAIL Win/POSIX (red-python `113bdd98…`, red-posix `57bbcf85…`); candidate `01db7e2` запушен: focused 10/10 Win/POSIX, регресс suite E-0095 10/10 Win/POSIX (вывод = эталон), verify --fast 330/0, gates auto Win 32/34 + 2 N/A (POSIX 31/34 + 3 N/A платформенный), coverage 362/362 strict 211/359, audit FAIL «- нет», lab 98/7, prereg 87/87, live_numbers 0 проблем (claims 362, seals 75). Главный урок среза: DrvFs mode-quirk — на /mnt/c shutil.copy даёт mode 777 (git мини-дерева коммитит 100755), unlink+recreate — 644, git status видит «M» при побайтово идентичном контенте (diff только mode); фикс — restore через rename (inode/mode сохраняются); suite после финального RED не менялся (`5024da26…`), правка раскрыта в prereg iteration_note и review; транзиентный WinError 32 — ретраи (прецедент W11). Заявленный прогон на чистом HEAD 01db7e2: `enforcement_matrix --write` rc=0 «проблем: 0» (отчёт `1588dca7…` с list-секцией 1/6/5), `activation_guard --write` rc=0 «матрица: зелёная» «активных: 0» (`2c3dd04d…`), POSIX-матрица rc=0, seal verify-all 75/0. CI run 47221633467 на candidate: test_head_cards 17/17 и test_list_card_matrix 10/10 в CI зелёные, единственный failed suite — прежний test_bridge_net_namespace positive B (503) — residual C-0358; новых дефектов нет, raw failed log `runs/exp-ci-residuals/e0098-candidate-01db7e2-ci-failed.log` (`29141cb5…`). Independent review PASS, 0 блокирующих findings — `research/outputs/W12-LIST-CARD-MATRIX-R1-FINAL-REVIEW.txt`; conclusion — `research/outputs/W12-LIST-CARD-MATRIX-R1-CLOSURE.txt` (артефакт содержит секцию «ЧТО ЭТО НЕ ДОКАЗЫВАЕТ (ГРАНИЦА)»). Граница: секция list — только при наличии карточки (удаление не краснит; наличие запечатано в suite); карточка не в реестре (registry slice будущий); list остаётся quarantined, admission/K9_proven не заявляются; declarative list (5) не принуждаются; covered_tools guard'а остаётся [head] — активация list избыточно fail-closed, обновление — будущий срез; полный CI-PASS не заявлен; N/A не PASS. CI-фиксация: run 47230609232 на closure 128bd94 — единственный failed suite прежний residual C-0358, raw log e0098-closure-128bd94-ci-failed.log (d162483cd3275d77…), candidate CI-лог e0098-candidate-01db7e2-ci-failed.log добавлен в git следом.

> **Обновление 03.12.2026, C-0369 CLOSURE (E-0096, W12 activation claim guard).** Механический consumer матрицы enforcement закрыт: `bin/activation_guard.py` требует зелёной матрицы E-0095 на audируемом дереве (красная/дрейфующая → RED — activation-утверждения неоценимы), сверяет SEALED guard'а (declarative 4 == матрице, enforced_runtime 2 == матрице) при каждом прогоне, требует покрытия матрицей каждого активного инструмента (covered [head]) и сканирует activation-поверхности (registry.state.json reason активных; registry.events.jsonl события active и production admission test_only=false) на declarative-токен + enforcement-глагол (10 запечатанных) без honest-маркера (5 запечатанных) в том же предложении → RED с цитатой; честная формулировка не краснит; битый state → rc=1 fail-closed; грязная инструментация → VOID rc=2 без --allow-dirty; отчёт `research/outputs/activation-guard.txt` только --write при rc=0; guard не активирует инструменты и не выдаёт K9_proven. Sealed prereg `lab/prereg/ACTIVATION-CLAIM-GUARD-R1.json` (sha `aebb129c…`); baseline `d64c474`; RED сохранён (red-python `69cb3c3e…`, red-posix `f81f7cd7…`, 10/10 failures на обеих поверхностях); candidate `71cd02b` запушен: focused 10/10 Win/POSIX, регресс suite E-0095 10/10 Win/POSIX (вывод побайтово = эталон E-0095), verify --fast 329/0, gates auto Windows 32/34 + 2 N/A (POSIX 31/34 + 3 N/A платформенный), coverage 361/361 strict 210/358, audit FAIL «- нет», lab 96/7 → 97/7, prereg 85/85 → 86/86, manifest 93 Python + 4 Rust. Post-RED правки раскрыты в review: (1) `load_matrix` compile+exec вместо importlib — SourceFileLoader писал bin/__pycache__ в audируемое дерево, dirt-контроль ловил собственный байткод (первый focused green 5/10, вывод сохранён в журнале моста); (2) sealed correction E-0097 `ACTIVATION-CLAIM-GUARD-R1-MATRIX-ALLOWLIST-CORRECTION.json` (sha `026e3cb6…`, прецедент E-0067): противоречие prereg — критерий (11) «матрица не меняется» против критерия (1) «SEALED == матрице с литеральными токенами», fake-token скан необходимо красит consumer; wall_ms_allowlist расширен ровно на activation_guard.py, исходный prereg не редактировался, классификация/контроли не тронуты, suite E-0095 10/10 сохранён; (3) транзиентный WinError 32 cleanup у первого регресс-прогона E-0095 на Windows — ретрай чист (прецедент W11-WIN-CLEANUP-RETRY-R1). Заявленный прогон на чистом HEAD 71cd02b: rc=0, «проблем: 0», «активных: 0», «матрица: зелёная» (`research/outputs/activation-guard.txt`, `4b398048…`; артефакт `runs/exp-ci-residuals/e0096-claimed-guard.txt`, `83933bdb…`); seal verify-all 74/0. CI run 47195383778 на candidate: пять jobs, test_activation_guard 10/10 и test_enforcement_matrix 10/10 в CI зелёные, единственный failed suite — прежний test_bridge_net_namespace positive B (503) — residual C-0358; новых дефектов нет, raw failed log `runs/exp-ci-residuals/e0096-candidate-71cd02b-ci-failed.log` (`f761addb…`). Independent review PASS, 0 блокирующих findings — `research/outputs/ACTIVATION-CLAIM-GUARD-R1-FINAL-REVIEW.txt`; conclusion — `research/outputs/ACTIVATION-CLAIM-GUARD-R1-CLOSURE.txt` (артефакт содержит секцию «ЧТО ЭТО НЕ ДОКАЗЫВАЕТ (ГРАНИЦА)»). Closure-батч: check_artifacts C-0369 rc=0, verify --fast 330/0 (claims 362), live_numbers --fix (claims 361→362), readme_numbers --fix, coverage 362/362 strict 211/359, audit FAIL «- нет», lab 97/7, prereg 86/86, manifest 93 Python + 4 Rust. Граница: скан по запечатанным глаголам — парафразы не ловятся; покрыт только head; CLAIMS.md не сканируется; guard не активирует и не выдаёт K9_proven; allowlist матрицы — ручной список, каждый новый файл требует отдельной correction; N/A не PASS; полный CI-PASS не заявлен. Closure-коммит 9aebb76 запушен; CI run 47202878897 на нём: test_activation_guard 10/10 в CI, единственный failed suite — прежний test_bridge_net_namespace positive B (503) — тот же residual C-0358; полный CI-PASS не заявлен, raw failed log runs/exp-ci-residuals/e0096-closure-9aebb76-ci-failed.log (4a6de790…). Sealed history, thresholds, corpora не менялись. Следующий срез — по выбору владельца: карточки кроме head (матрицы остальных инструментов), автоматизация allowlist-коррекций, или следующий принцип marfagenez.

> **Обновление 03.12.2026, C-0368 CLOSURE (E-0095, W12 enforcement matrix).** EXT-33 закрыт механически: `bin/enforcement_matrix.py` — единая fail-closed матрица enforcement карточки head по слоям (карточка → schema tool-card-v1 → runtime head.rs → OS/launcher): SEALED 11 лимитов, входы line_count [1,200] / max_bytes_read [1,65536], 6 runtime-констант + потолок `MAX_HASH_BYTES = 8*1024*1024` (выражение — парсер вычисляет), 4 привязки карточка↔runtime (`limits.output_bytes=OUTPUT_BYTES`, `limits.max_bytes_read=MAX_MAX_BYTES`, `inputs.line_count.max=MAX_LINES`, `inputs.max_bytes_read.max=MAX_MAX_BYTES`), классификация enforced_runtime 2 (`max_bytes_read`, `output_bytes`) / enforced_construction 5 (`max_files`, `max_depth`, `max_processes`, `write_bytes`, `broker_requests` — строение кода, ревью) / declarative 4 (`wall_ms`, `cpu_ms`, `memory_bytes`, `max_open_fds` — блокируют activation-утверждения), 10 sealed негативных контролов head.rs; дрейф/unknown/missing/исчезнувший негативный контроль/wall_ms вне allowlist/появление setrlimit → rc=1; грязная инструментация → VOID rc=2 без --allow-dirty; отчёт `research/outputs/enforcement-matrix.txt` пишется только --write при rc=0; общий timeout инструмента за wall_ms не выдаётся. Sealed prereg `lab/prereg/W12-ENFORCEMENT-MATRIX-R1.json` (sha `615e7ea8…`); baseline `313599e`; RED сохранён (red-python `6e908f39…`, red-posix `336f0d67…`, 10/10 failures на обеих поверхностях); candidate `463d999` запушен: focused 10/10 Win/POSIX, verify --fast 328/0, gates auto Windows 32/34 + 2 N/A (POSIX 31/34 + 3 N/A — платформенный: гейт «утверждения-проверка» требует `python`, которого в WSL нет; прецедент MANIFEST-PLATFORM-NA-R1), coverage 360/360 strict 209/357, audit FAIL «- нет» (Windows; POSIX-audit каскадно писал «гейты не зелёные» — платформенный артефакт, исправлен каноническим Windows-прогоном, оба артефакта сохранены), lab 95/7, prereg 84/84, manifest 92 Python + 4 Rust. Заявленный прогон на чистом HEAD 463d999: rc=0, «проблем: 0», 11 строк матрицы, разбиение 2/5/4 (`research/outputs/enforcement-matrix.txt`, `370d9929…`; артефакт `runs/exp-ci-residuals/e0095-claimed-matrix.txt`, `6511c06f…`). Post-RED правка раскрыта в review: `_card_value` научен ходить по списку inputs (привязки входов раньше не разрешались — 2 ложные проблемы на чистом дереве; правка усиливающая, suite не менялся, sha `59f56870…`). CI run 47171751540 на candidate: пять jobs, единственный failed suite — прежний test_bridge_net_namespace positive B (503) — residual C-0358; новых дефектов нет, test_enforcement_matrix в CI зелёный; raw failed log `runs/exp-ci-residuals/e0095-candidate-463d999-ci-failed.log`. Independent review PASS, 0 блокирующих findings — `research/outputs/W12-ENFORCEMENT-MATRIX-R1-FINAL-REVIEW.txt`; conclusion — `research/outputs/W12-ENFORCEMENT-MATRIX-R1-CLOSURE.txt` (артефакт содержит секцию «ЧТО ЭТО НЕ ДОКАЗЫВАЕТ (ГРАНИЦА)»). Closure-батч: check_artifacts C-0368 rc=0, verify --fast 329/0 (claims 361), live_numbers --fix (claims 360→361), readme_numbers --fix, coverage 361/361 strict 210/358, audit FAIL «- нет», lab 95/7, prereg 84/84, manifest 92 Python + 4 Rust. Граница: матрица только для карточки head; enforced_construction — ревью строения кода, не отдельный контроль; declarative лимиты не принуждаются никаким слоем; OS-принуждение (setrlimit/RLIMIT_) отсутствует и не заявляется; механический consumer матрицы для activation gate — будущий срез; N/A не PASS; полный CI-PASS не заявлен. Sealed history, thresholds, corpora не менялись. Closure-коммит `02ed582` запушен; CI run 47176933154 на нём: пять jobs, test_enforcement_matrix 10/10 в CI, единственный failed suite — прежний test_bridge_net_namespace positive B (503) — тот же residual C-0358; полный CI-PASS не заявлен, raw failed log `runs/exp-ci-residuals/e0095-closure-02ed582-ci-failed.log` (`a55264e0…`). Следующий срез — по выбору владельца: mechanical activation-gate consumer матрицы, карточки кроме head, или следующий принцип marfagenez.


> **Обновление 03.12.2026, C-0367 CLOSURE (E-0094, W12 gate recall exam).** Принцип 3 marfagenez (gate_recall_exam) закрыт механически: `bin/gate_recall.py` — периодический экзамен recall гейтов: 12 запечатанных сценариев (10 must_catch по одному дефекту на класс реестра отказов + 2 задокументированных пробела с gap_note: GR-11 invented-premise, GR-12 loop-design); каждая инъекция меняет disposable-копию живого дерева (иначе VOID), базовая линия чистой копии обязана быть 0 проблем (иначе VOID), назначенный гейт обязан покраснеть сам (молчание — rc=1, даже если поймал другой: чужой дрейф не поимка), silent plant/пустой набор/грязная инструментация — VOID; recall = поймано/всего — живое число прогона; отчёт `research/outputs/gate-recall.txt` пишется только --write на чистом HEAD; debug-прогоны (--allow-dirty) не заявляются. `bin/hs.py` менялся только экстракцией `gate_circuits()` (контуры A/B дословно, cmd_gates использует ту же функцию), гейты не ослаблены. Sealed prereg `lab/prereg/GATE-RECALL-EXAM-R1.json` (sha `3c6baa43…`); baseline `50169e1`; RED сохранён (red-python `876e988e…`, red-posix `fbc13b88…`, 10/10 failures на обеих поверхностях); candidate `f94fd60` запушен: focused 10/10 Win/POSIX, verify --fast 327/0, gates auto 32/34 + 2 N/A, coverage 359/359 strict 208/356, audit FAIL «- нет», lab 94/7, prereg 83/83, seals 71/71, manifest 91 Python + 4 Rust. Заявленный экзамен на чистом HEAD f94fd60: recall 10/12, must_catch 10/10 назначенными гейтами, void 0, rc=0 (`research/outputs/gate-recall.txt`, `06b92989…`). Post-RED правки раскрыты в review: исход «пропущен» краснит экзамен; inject_mutable_baseline пишет b"x" вместо b"\n" (canonical() rstrip делал "\n" ноопом); чек 5 сьюта усилен вторым mini-exam'ом без ловца (проверок 10). CI candidate run 47150816982 вскрыл дефект: quiet_gates в test_gates_readonly/test_gates_w11 патчил по префиксу gate_* оркестрационную `gate_circuits` (не гейт) → TypeError (readonly 2/9, w11 15/16); исправлен follow-up `b53b1a3` (исключение из патча, как gate_env; не ослабление): focused перегнан — readonly 9/9 и w11 16/16 Win/POSIX (локальный POSIX w11 требует safe.directory — окружение WSL, не код), gate_recall 10/10 Win/POSIX; CI run 47159794425: все три сьюта зелёные, единственный failed suite прежний test_bridge_net_namespace positive B (503) — residual C-0358. Independent review PASS, 0 блокирующих findings — `research/outputs/GATE-RECALL-EXAM-R1-FINAL-REVIEW.txt`; conclusion — `research/outputs/GATE-RECALL-EXAM-R1-CLOSURE.txt` (артефакт содержит секцию «ЧТО ЭТО НЕ ДОКАЗЫВАЕТ (ГРАНИЦА)»). Closure-батч: check_artifacts C-0367 rc=0, verify --fast 328/0 (claims 360), live_numbers --fix 2 исправления (README 359→360 утверждений, «128 слабых из 359»→«из 360»), gates auto 32/34 + 2 N/A, coverage 360/360 strict 209/357, audit FAIL «- нет», lab 94/7, prereg 83/83, manifest 91 Python + 4 Rust, seals 71/71. Closure-коммит `a957d95` запушен; CI run 47163453654 на нём: пять jobs success, test_gate_recall 10/10, test_gates_readonly 9/9, test_gates_w11 16/16, test_live_numbers 10/10 в CI, единственный failed suite — прежний test_bridge_net_namespace positive B (503 вместо 200) — тот же residual с C-0358; полный CI-PASS не заявлен, raw failed log `runs/exp-ci-residuals/e0094-closure-a957d95-ci-failed.log` (`f8826c9a…`). Граница: recall измерен только по запечатанным сценариям известных классов; истинность прозы и неограниченные циклы — пробелы (GR-11/GR-12); N/A не PASS. Sealed history, thresholds, corpora не менялись. Следующий срез — полный W12 enforcement matrix (E-0095: единая матрица enforcement по слоям + card limits→runtime mapping, EXT-33).

> **Обновление 03.12.2026, C-0366 CLOSURE (E-0093, W12 live-numbers).** Принцип 17 marfagenez (doc_numbers) закрыт механически: `bin/live_numbers.py` сверяет счётчики «N <юнит>» в живых доках (README, AGENTS, NOT-CLAIMED, REQUIREMENTS, проза CLAIMS до таблицы) с деревом — словарь юнитов (утверждения/правила/эксперименты/гипотезы/пре-регистрации/печати/отказы/гейты/пробы/suite) + спец-паттерны «N Python + M Rust» и «M слабых из N» (живой пересчёт); fail-closed границы: WHERE-I-STOPPED (этот журнал) и строки-утверждения CLAIMS exempt, «на тот момент» освобождает только в том же предложении, «инструментов» не юнит, --fix только число, MAX_ARTEFACT 5000. Гейт `gate_live_numbers` (контур B, после «документы») и проба «живые числа» (FAST, «999 правил»): проба поймала (0→1); полный probe-прогон 35 проб, 33/33 поймали, 2 N/A. Реальные дрейфы базового дерева исправлены: 10 дрейфов (README «19 правил»→23, «33 гейта»→34, «34 пробы»→35, «356 утверждений»→358, «125 слабых из 357»→«128 из 358»; REQUIREMENTS «30 гейтов»→34) + словоформы руками («шести»→«восьми» инструментов по loopmod.rs: seal, netprobe, net, search, list, read, write, head; таблица инструментов дополнена net и head) + R-0009 переписан честно (35 проб, 33 из 33 оценённых, 2 N/A); claims-audit.txt перегенерирован (stale 305/114 → 358/128). Дрейф ожидания C-0241 пойман существующим гейтом «утверждения-проверка» до правки («набор: 34 проб» не найдено) — строка синхронизирована («набор: 35 проб»). Sealed prereg `lab/prereg/LIVE-NUMBERS-DOCS-R1.json` (sha `ca7ddfe3…`); baseline `4b641a3`; RED сохранён (red-python `5ee98dc9…`, red-posix `bc16022d…`, 10/10 failures на обеих поверхностях); candidate `da058bf` запушен: focused 10/10 Windows/POSIX, verify_claims --fast 326/0, gates auto 32/34 + 2 N/A, coverage 358/358 strict 207/355, audit FAIL «- нет», lab 93/7, prereg 82/82, seals 70/70, manifest 90 Python + 4 Rust, W18 clean-clone 14/14 (первый прогон на грязном дереве честно упал 13/14 — fail-closed подтверждён). Independent review PASS, 0 блокирующих findings — `research/outputs/LIVE-NUMBERS-DOCS-R1-FINAL-REVIEW.txt`; conclusion — `research/outputs/LIVE-NUMBERS-DOCS-R1-CLOSURE.txt` (артефакт содержит секцию «ЧТО ЭТО НЕ ДОКАЗЫВАЕТ (ГРАНИЦА)»). CI run 47002210310 на candidate: пять jobs success, test_live_numbers 10/10 в CI, единственный failed suite — прежний test_bridge_net_namespace.py positive B (503 вместо 200) — тот же residual с C-0358; полный CI-PASS не заявлен, raw failed log `runs/exp-ci-residuals/e0093-candidate-da058bf-ci-failed.log` (`4d8f40b5…`). Граница: совпадение счётчика — не истинность утверждения; числа без юнита («208 из 356 активных», «125 ожиданий») гейтом не защищены — синхронизированы вручную; словоформы руками; N/A не PASS. Дефект инструмента, найденный при closure: candidate-версия fix_numbers писала по всему CLAIMS.md (38 исторических чисел переписано в незакоммиченном прогоне, verify 327/4); исправлено до коммита — _doc_windows, --fix правит только окно check (проза CLAIMS до таблицы), строки-утверждения не пишутся; CLAIMS.md восстановлен из HEAD, focused перегнан 10/10 Win/POSIX (`e0093-live-numbers-green-r2-*.txt`), verify --fast 327/0, gates 32/34 + 2 N/A, audit FAIL «- нет»; негативный контроль «--fix не пишет в строки-утверждения» — кандидат в будущий срез. Sealed history, thresholds, corpora не менялись. Closure-коммит `4d0a1a9` запушен; CI run 47004992605 на нём: пять jobs success, test_live_numbers 10/10 в CI, единственный failed suite — прежний test_bridge_net_namespace positive B (503 вместо 200) — тот же residual с C-0358; полный CI-PASS не заявлен, raw failed log `runs/exp-ci-residuals/e0093-closure-4d0a1a9-ci-failed.log` (`8cfe5f9b…`). Следующий срез — gate recall exam (E-0094, подложенные дефекты известных классов) и полный W12 enforcement matrix (E-0095) по выбору владельца.

> **Обновление 03.12.2026, C-0365 CLOSURE (E-0092, W12 closure-boundary).** Принцип 5 marfagenz закрыт механически: `bin/check_artifacts.py` требует секцию границы для closure-claim'ов — если колонка артефакта содержит CLOSURE, а дата CLAIMS-строки не раньше cutover (03.12.2026), свидетельство обязано содержать строку-маркер «что это не доказывает» или «граница/границы» (регистронезависимо, допускается markdown-заголовок); отказ rc=1 называет границу в диагностике; история не переписывается (claims до cutover валидны без секции, неразборная дата fail-closed), обычные claims не затронуты, expect-проверка и rc=2 на неизвестном id сохранены. Sealed prereg `lab/prereg/CLOSURE-BOUNDARY-REQUIRED-R1.json` (sha `f332c70c…`); baseline `23b98b2`; RED сохранён (red-python `093d9b5b…`, red-posix `f132e89f…`, ровно 2 негативных контроля из 8); candidate `0a4fcf5` запушен: focused 8/8 Windows/POSIX, C-0363/C-0364 rc=0, verify_claims --fast 325/0, gates auto 31/33 + 2 N/A, W18 clean-clone 14/14, seals 69/69, lab 92/7, manifest 89 Python + 4 Rust. Independent review PASS, 0 блокирующих findings — `research/outputs/CLOSURE-BOUNDARY-REQUIRED-R1-FINAL-REVIEW.txt`; conclusion — `research/outputs/CLOSURE-BOUNDARY-REQUIRED-R1-CLOSURE.txt` (C-0365 — первый closure, для которого правило работает вперёд: артефакт содержит секцию «ЧТО ЭТО НЕ ДОКАЗЫВАЕТ (ГРАНИЦА)»). CI run 46988880345 (№515) на candidate: пять jobs success, test_closure_boundary 8/8 в CI, единственный failed suite — прежний test_bridge_net_namespace.py positive B (503 вместо 200; C/D fail-closed прошли) — тот же residual, что у baseline 45640185351 и всех closure с C-0358; полный CI-PASS не заявлен, raw failed log `runs/exp-ci-residuals/e0092-candidate-0a4fcf5-ci-failed.log` (`aa794496…`). Closure-коммит `2a03ec6` запушен; CI №516 (run 46992144659) на нём: attempt 1 — Selftest с прежним residual (test_closure_boundary в CI 8/8) плюс claims-job с единственным провалом C-0147 (OSError 107, инфраструктурный, void: docs-only коммит, на candidate тот же claim зелёный); rerun attempt 2 — claims-job success 326/0, residual только прежний test_bridge_net_namespace positive B; полный CI-PASS не заявлен; raw logs `e0092-closure-2a03ec6-ci-failed.log` (`aad0077f…`) и `e0092-closure-2a03ec6-ci-failed-attempt2.log` (`8351b821…`). Граница: N/A не PASS; правило проверяет наличие маркера, не истинность содержания секции; retro к claims до 03.12.2026 не применяется; полный W12 enforcement matrix, gate recall exam, generator/registry slices, Lean↔Rust equivalence, Windows directory durability не закрыты. Sealed history, thresholds, corpora не менялись. Следующий срез — live-числа в доках (сверка маркеров с деревом) или gate recall exam по выбору владельца.

> **Обновление 03.12.2026, C-0364 CLOSURE (W12 list; общий closure E-0089/E-0090/E-0091).** Шаг 5 handoff §9 выполнен: independent review PASS, 0 блокирующих findings — `research/outputs/LIST-DETERMINISM-LIMIT-REMAINDER-R1-FINAL-REVIEW.txt` (sha `f8008b5d…`): list contract 8/8; registry state 41 чек ok / 0 провалов (append-only prefix seq=0..9 byte-exact, description-only seq=10, `active=[]`); W03 Review3 9/9 (sealed baseline и successor hashes неизменны); W18 dev-scope 14/14 (loopmod CRLF pin `9b1dc65e…`, blob≠checkout); seals 68/68; lab 91/7. Закрыты C-0364, E-0089, E-0090, E-0091: conclusion — `research/outputs/LIST-DETERMINISM-LIMIT-REMAINDER-R1-CLOSURE.txt` (baseline `3630801`, prereg sha `4f244a0a…`); красные baseline сохранены (red-python `96dc13e4…`, red-rust-windows `df7f047b…`, red-rust-posix `04285026…`); post-commit selftest `e0089-e0091-selftest-postcommit.txt` (85 ok + 3 Linux N/A) закоммичен. Regression: WSL полный 211/0; Windows lib-scope 165 passed / 3 platform (детерминизм повтором); gates auto 31/33 + 2 N/A; W18 clean-clone 14/14. Граница: N/A не PASS; полный CI-PASS не заявлен (Linux namespace positive B residual); production activation не выполнялась; authority не выдана, list остаётся quarantined; три Windows platform failures задокументированы как platform, не RED; полный W12 enforcement matrix, generator/registry slices, Lean↔Rust equivalence, Windows directory durability не закрыты. Пуш выполнен 03.12 (Windows git/GCM): e77eb31 + 023487b в origin/main. CI run 46984351030 (№513) на 023487b завершён completed/failure: пять jobs success (плагин HSJ2, допуск/test-only, Rust-тесты ядра, гейты auto, утверждения); единственный failed job — «негативные тесты инструмента», единственный failed step — Selftest; в CI зелёные: test_gates_w11 16/16 (W11-фикс работает в CI), test_list_contract 8/8, test_registry_state 41/0, test_w03_lifecycle_review3 9/9, test_w18_clean_clone 14/14 dev-scope, test_policy_canonical 15/15; единственный failed suite — прежний test_bridge_net_namespace.py positive B (503 вместо 200, net.py не исполнился, PID-namespace positive control отсутствует; C/D fail-closed прошли) — тот же residual, что у baseline 45640185351 и всех closure с C-0358; полный CI-PASS не заявлен, raw failed log — runs/exp-ci-residuals/e0089-e0091-closure-023487b-ci-failed.log, разбор — research/outputs/LIST-DETERMINISM-LIMIT-REMAINDER-R1-CI-REVIEW.txt. Sealed history, thresholds, corpora не менялись.

> **Обновление 03.12.2026, W11-WIN-CLEANUP-RETRY-R1 (instrument fix).** Шаги §9 handoff выполнены на машине владельца. Gates r2 PASS: auto 31/33, 2 N/A (журналы, индекс прогонов), rc=0, артефакт `runs/exp-ci-residuals/e0089-e0091-gates-r2.txt`; блокер WinError 32 в отдельном прогоне не воспроизвёлся. Rust regression: Windows native lib-scope 165 passed / 3 прежних platform failures (loopmod x2, sandbox reach), детерминизм подтверждён повторным идентичным прогоном (`e0089-e0091-rust-win-lib.txt`, `-run2.txt`); полный `--lib --tests` на Windows native невозможен by construction — бинари `head_slice_host`/`main` Linux-only (libc::sync/iopl/reboot/RB_POWER_OFF/utsname без cfg-гейта), E0425, задокументировано в `e0089-e0091-rust-win-r3.txt`; WSL Ubuntu offline полный rc=0, 211 passed / 0 failed (`e0089-e0091-rust-wsl-full.txt`). W18 `W18_REQUIRE_CLEAN=1`: 14/14 ok, mode=clean-clone (`e0089-e0091-w18-clean-clone-win.txt`). Selftest до фикса: 84 ok / 1 провал — `test_gates_w11` падал на недетерминированной очистке Windows Temp: WinError 32 на свежих `hs-gates-copy-*`/`w11-*` (AV/индексатор держит каталог после git/python subprocess), форма провала плавала (TimeoutExpired 240 с <-> WinError 32), standalone x3 — 3/3 rc=1, стабильно 2/17 (`e0089-e0091-gates-w11-determinism.txt`); в эпоху e0087 проходил 16/16. Фикс (одна логика, три файла): `hs.remove_disposable` получил retry/backoff c deadline 10 с (transient WinError 5/32/33/145, EACCES/EPERM/EBUSY; устойчивый lock остаётся RED); `gate_probe.remove_disposable` deadline 3->10 с; фикстуры-«часы» теста обновлены под 10.0 без смены семантики (transient retry затем persistent RED); `w11-bytecode-`/`w11-cleanup-`/`w11-claims-` stdlib TemporaryDirectory заменены на robust_temp_dir с retry-очисткой; таймаут прогона gates full в копии 240->600 с (таймаут прибора, не бюджет гейтов). Верификация фикса: test_gates_w11 x3 — 3/3 rc=0, 16/16 checks, 0 утечек `hs-gates-copy-*` (`e0089-e0091-gates-w11-fix-verify-r2.txt`); полный Windows selftest после фикса, до коммита (dirty worktree): `test_gates_w11` ok, единственный провал — `test_w18_clean_clone` development-scope 13/14 на трёх незакоммиченных файлах фикса (контракт W18: dev worktree ограничен W18 scope; после коммита worktree чист, чек возвращается к 14/14; это ожидаемое поведение контракта, не регресс) (`e0089-e0091-selftest-win-final-r2.txt`). Post-commit selftest фиксируется в closure-артефакте шага 5. Граница: это починка прибора, не шаг исследования; содержательных RED не было; local PASS не эквивалентен clean-clone PASS и CI-PASS; полный CI-PASS не заявлен; шаг 5 (independent review -> closure C-0364) и closure E-0089/E-0090/E-0091 остаются открытыми; sealed history, thresholds, corpora не менялись; пуш не выполнялся.

> **Обновление 25.11.2026, POLICY-CANONICAL-FAILCLOSED-R1.** E-0088/C-0363 закрыт с PASS: `bin/policy.py` читает canonical `lab/tools/policy.json` только из явного root, structural Missing/Malformed/Empty/Duplicate/Unknown cases дают `PolicyDataError`, embedded 17-rule fallback и перезапись через `--build` удалены. Focused 15/15 на Windows/POSIX; baseline RED 15 checks/13 failures сохранён; manifest 87 Python + 4 Rust; parity 23 rules, policy probe 4/4, temporary-root CLI matrix 17/17; canonical policy byte-exact `2f135171…9802`. Первый чистый Windows disposable selftest RED из-за временной WinError 32 сохранён; отдельный чистый повтор r2 дал 87 suites, 84 performed + 3 Linux N/A, 0 failed, W18 14/14, `mode=clean-clone`, пустой status и неизменный source overlay. Независимый review PASS, 0 блокирующих findings. Implementation commit `1076297` и closure commit `98629da` отправлены в `origin/main`; candidate CI run `45698232164` и closure CI run `45699781649` завершены failure: E-0088 suite 15/15, W11 16/16, W18 14/14, пять jobs success; единственный failed suite — прежний Linux namespace positive B (503 вместо 200), тот же residual, что у d4a9f7f/baseline; полный CI-PASS не заявлен, доказательство — `research/outputs/POLICY-CANONICAL-FAILCLOSED-R1-CI-REVIEW.txt` и closure-раздел `...-CLOSURE.txt`. После C-0363: check_artifacts rc=0, verify_claims --fast 324/0, coverage 356/356 anchored и strict 205/353 = 0.58 (`ANCHORED_WEAK`), lab 88/7, seals 65/65, prereg 77/77 sensitivity, gates auto 31/33 с двумя N/A, audit FAIL 0. Evidence — `research/outputs/POLICY-CANONICAL-FAILCLOSED-R1-CLOSURE.txt` и `...-FINAL-REVIEW.txt`. Граница: N/A не PASS; полный CI-PASS, полный W12 enforcement matrix, Tool Contract ↔ Relationship Contract parity, list limit/determinism/remainder, generator/registry slices и production activation не закрыты; production Rust/bridge, canonical rules, thresholds, corpora и sealed history не менялись. Следующий срез — W12 list determinism/limit 100/exact remainder с отдельным prereg и RED.

> **Обновление 25.11.2026, GATES-READONLY-ROOTSAFE-R1.** E-0087/C-0362 закрыт с PASS: обычный `gates` не мутирует worktree, root передаётся явно, validators исполняют только source bytes, FAST claims/probes работают в disposable copies, tracked-ignored исключаются fail-closed, lock/unknown/all-N/A/cleanup semantics сохранены. Focused 16/16 на Windows/POSIX; readonly 9/9; binary version 4/4; capabilities 4/4; manifest 86 Python + 4 Rust; full probes 32/32 оценённых + 2 N/A, FAST 17/17; чистый Windows selftest 83 выполненных suites + 3 Linux N/A, 0 failed, W18 14/14. Реальный ordinary gates сохранил 4729/4729 файлов, bytes/mtime/status и 0 __pycache__. Исторические F1/F2 и новые F3 stale `.pyc` / F4 `MissingData` закрыты; независимый review R2 — PASS, 0 блокирующих findings. Implementation commit `d4a9f7f` отправлен в `origin/main`; CI run `45683121454` завершён failure: W11 suite 16/16, пять jobs success, единственный failed suite — прежний Linux namespace positive B (503 вместо 200), тот же residual, что и baseline `45640185351`; полный CI-PASS не заявлен, доказательство — `research/outputs/GATES-READONLY-ROOTSAFE-R1-CI-REVIEW.txt`. После C-0362: check_artifacts rc=0, verify_claims --fast 323/0, coverage 355/355 anchored и strict 204/352 = 0.58 (`ANCHORED_WEAK`), lab 87/7, seals 64/64, prereg 76/76 sensitivity, gates auto 31/33 с двумя N/A. Evidence — `research/outputs/GATES-READONLY-ROOTSAFE-R1-CLOSURE.txt` и `...-FINAL-REVIEW-R2.txt`. Граница: N/A не PASS; SIGKILL cleanup, hostile ambient env и symlink swap race не заявляются; production Rust/bridge, thresholds, sealed history и activation не менялись. Следующий срез — W12: canonical policy fail-closed, затем enforcement matrix/list/generator/registry.

> **Обновление 25.11.2026, GATES-READONLY-CALLSITE-R1.** E-0086/C-0361 закрыт с RED полного read-only criterion, не PASS: обычный `cmd_gates` больше не вызывает `gate_probe.run` и не перезаписывает probe-report; focused 9/9 на Windows/POSIX, явный secrets probe 1/1, `bin/gate_probe.py` byte-exact, чистый Windows selftest 82 выполненных suites + 3 Linux N/A rc=0, W18 14/14. Реальный disposable `gates` сохранил tracked bytes и git status, но изменил mtime шести файлов: `docs/CONTINUE.md`, `lab/h2/scores.json`, `lab/reviews/index.json`, `research/review-debt.json`, `tests/vectors/journal.json`, `tests/vectors/seal.json`. Поэтому README/комментарий больше не заявляют полный read-only. Independent review не состоялся: два запуска агента завершились ошибками инфраструктуры; это не review PASS. Evidence — `research/outputs/GATES-READONLY-CALLSITE-R1-CLOSURE.txt`. Граница: W11 открыт; следующий отдельный prereg должен покрыть read-only generators, root-correct imported gates/subprocess, disposable-only probes, lock/cleanup, unknown selection и all-N/A. Production Rust, thresholds, sealed history, activation и публикация не менялись/не выполнялись; N/A не PASS.

> **Обновление 25.11.2026, LINUX-NETNS-MAP-ROOT-R1.** E-0085/C-0360 закрыт с runtime RED, не PASS: focused 9/9 на Windows/POSIX, candidate добавляет ровно одну semantic `-r` к exact `-U -p -f --mount-proc`, working требует rc=0 + USER_NS_UID=0 + PID_NS_PID=1; canary, allowlist env и fork-PR trust gate контролируются, независимый review PASS. Trusted CI `45568086310` на uid=1001 дал rc=1 `unshare: write failed /proc/self/uid_map: Operation not permitted`; child markers отсутствуют. WSL root — отдельная surface (uid=euid=0, marker 0/1, rc=0), не замена GitHub CI. Production bridge/namespace test и E-0084 candidate byte-exact; Windows selftest 81 выполненных suites rc=0, три Linux N/A, W18 14/14. CI focused mapping 9/9, diagnostics 10/10, propagation 9/9; общий failure только positive B (503, net.py не исполнился). После C-0360: check_artifacts rc=0, verify_claims --fast 321/0, lab 85/7, seals 62/62, prereg 74/74 sensitivity, coverage 353/353 anchored и strict 202/350 = 0.58 (`ANCHORED_WEAK`), gates auto 31/33 с двумя N/A; manifest 84 Python + 4 Rust. Evidence — `research/outputs/LINUX-NETNS-MAP-ROOT-R1-CLOSURE.txt`. Граница: production correction `-r` не начата, потому что sealed stopping rule требует candidate PASS; новая user/mount гипотеза требует отдельного prereg; полный CI-PASS, Windows directory durability, Lean↔Rust equivalence, полный pilot corpus и строгая claims coverage остаются открытыми; privileged fork PR, activation и публикация не выполнялись. Следующий технический срез — W11: убрать неявные in-place mutation probes из обычного `gates`, сохранив явный probe-runner и не ослабляя сами gates.

> **Обновление 25.11.2026, LINUX-NETNS-PROPAGATION-R1.** E-0084/C-0359 закрыт с runtime RED, не PASS: focused 9/9 на Windows/POSIX, candidate требует rc=0 + USER_NS_UID=0 + PID_NS_PID=1, working без marker/при nonzero rc отвергается; canary, allowlist env и fork-PR trust gate контролируются, независимый review PASS. Trusted CI `45556839178` на uid=1001 дал rc=1 `cannot change /proc filesystem propagation: Permission denied`; `--propagation unchanged` не убрал отказ, child markers отсутствуют. WSL root — отдельная surface (uid=65534, pid=1, assert rc=1). Production bridge/namespace test byte-exact; Windows selftest 81 выполненных suites rc=0, два Linux N/A, W18 14/14. CI focused propagation 9/9 и diagnostics 10/10, остальные jobs success; общий failure только positive B (503). После C-0359: verify_claims --fast 320/0, lab 84/7, seals 61/61, prereg 73/73 sensitivity, coverage 352/352 anchored и strict 201/349 = 0.58 (`ANCHORED_WEAK`), gates auto 31/33 с двумя N/A; manifest 83 Python + 4 Rust. Evidence — `research/outputs/LINUX-NETNS-PROPAGATION-R1-CLOSURE.txt`. Граница: полный CI-PASS и capability correction не достигнуты; новый command semantic требует отдельного prereg, production activation и внешняя публикация не выполнялись; Windows directory durability, Lean↔Rust equivalence, полный pilot corpus и строгая claims coverage остаются открытыми.

> **Обновление 25.11.2026, LINUX-NETNS-CI-R1.** E-0083/C-0358 закрыт как PASS диагностического прибора, не namespace runtime: focused 10/10 на Windows/POSIX, missing/broken/timeout/working разделены, canary редактируется из path/command/output, fork-PR diagnostic закрыт trust gate; production bridge/namespace test byte-exact. Commit `38c5405`, чистый Windows selftest 82 suites rc=0, W18 14/14; независимый review PASS после трёх исправленных findings. CI `45544356192`: Ubuntu 26.04.1, uid/euid=1001, AppArmor enabled=Y, `apparmor_restrict_unprivileged_userns=1`; `unshare` util-linux 2.41.3 дал rc=1 `cannot change root filesystem propagation: Permission denied`. WSL root: AppArmor=N, probe rc=0; это другая surface. CI focused 10/10, остальные jobs success; общий failure только namespace positive B (503, net.py не исполнился). После C-0358: verify_claims --fast 319/0, lab 83/7, seals 60/60, prereg 72/72 sensitivity, coverage 351/351 anchored и strict 200/348 = 0.57 (`ANCHORED_WEAK`), gates auto 31/33 с двумя N/A; manifest 82 Python + 4 Rust. Evidence — `research/outputs/LINUX-NETNS-CI-R1-CLOSURE.txt`. Граница: полный CI-PASS не заявлен; следующий отдельный срез проверяет `--propagation unchanged` на trusted CI без ослабления PID-namespace/fail-closed; production Rust, thresholds, corpus и sealed history не изменены; activation и публикация не выполнялись.

> **Обновление 25.11.2026, MANIFEST-PLATFORM-NA-R1.** E-0082/C-0357 закрыт: необязательное `platforms` валидируется до запуска, несовместимый suite пропускается до subprocess как явный N/A (не PASS), all-N/A остаётся rc=1, suite-level N/A child отвергается, legacy case-level `[N/A] <case>` сохранён. Focused 18/18 на Windows/POSIX; baseline RED 16 failures сохранён; два review finding закрыты, финальный review PASS. Реальный Windows probe 28 checks rc=0, POSIX probe N/A rc=1; чистый Windows selftest 81 suites rc=0, W18 14/14. Commit `21c41f6`; CI `45530925896`: Windows-only suite теперь N/A, focused 18/18, общий failure только `test_bridge_net_namespace.py` positive B (503, net.py не исполнился); C/D проходят. После C-0357: verify_claims --fast 318/0, lab 82/7, seals 59/59, prereg 71/71 sensitivity, coverage 350/350 anchored и strict 199/347 = 0.57 (`ANCHORED_WEAK`), gates auto 31/33 с двумя N/A и links 0; manifest 81 Python + 4 Rust. Evidence — `research/outputs/MANIFEST-PLATFORM-NA-R1-CLOSURE.txt`. Граница: полный CI-PASS не заявлен; unshare идёт отдельным E-0083; production bridge/Rust, thresholds, corpus и sealed history не изменены; Windows directory durability, Lean↔Rust equivalence, activation и публикация не закрыты/не выполнялись. Следующий срез — namespace CI diagnostics, затем W12/W20/W25.

> **Обновление 25.11.2026, PORTABLE-BRIEF-LINKS-R1.** E-0081/C-0356 закрыт: 21 абсолютная Windows-ссылка в пяти Decision brief заменена на repo-relative; source plan/answers сохранены как byte-exact `.txt` с `text=unset`; revision metadata 3/3 обновлена, тела briefs после первого `##` байт-в-байт неизменны. Focused 8/8 на Windows/POSIX; baseline RED сохранён (6/8 failures). Commit `2a70536` прошёл полный Windows selftest 80 suites rc=0 и W18 14/14. CI `45514659872`: gates job success, links 0, portable 8/8, W18 14/14; общий run остаётся failure только из-за Ubuntu `unshare` positive-control и Windows-only N/A. Независимый read-only review — PASS, 0 substantive findings. После C-0356: verify_claims --fast 317/0, lab 81/7, seals 58/58, prereg 70/70 sensitivity, coverage 349/349 anchored и strict 198/346 = 0.57 (ANCHORED_WEAK), gates auto 31/33 с двумя N/A и links 0; manifest 80 Python + 4 Rust. Граница: полный CI-PASS не заявлен; N/A не PASS; production Rust, thresholds, corpus и sealed history не изменены; activation и публикация не выполнялись. Следующий срез — platform N/A/unshare, затем W12/W20/W25.

> **Обновление 25.11.2026, CI-CLAIM-ARTIFACT-R1.** E-0080/C-0355 закрыт: C-0340 больше не повторяет Windows/QEMU `vsock_probe` на Ubuntu, а проверяет точный сохранённый VSOCK-WIN-R1 artifact через `check_artifacts`; историческое наблюдение остаётся RED с `fallback_calls=0`. Focused и manifest selection 5/5 на Windows/POSIX; мутанты `VERDICT: PASS`, `fallback_calls=1` и отсутствующий artifact отвергаются; source prereg/sidecar/probe/artifact неизменны. Commit `88ac237` прошёл полный Windows selftest 79 suites rc=0 и W18 14/14. CI `45507844318`: claims job success, `verify_claims --fast` 315/0, C-0340 принят; общий run остаётся failure только из-за Ubuntu `unshare` positive-control, Windows-only N/A и 21 absolute link. После C-0355 локально 316/0, lab 80/7, seals 57/57, prereg 69/69 sensitivity, coverage 348/348 anchored и strict 197/345 = 0.57 (`ANCHORED_WEAK`). Независимый read-only review E-0080: PASS, substantive findings 0; source hashes, мутанты, registry/coverage/handoff и CI status сверены. Граница: полный CI-PASS не заявлен; artifact-check не доказывает повторяемость device-start; N/A не PASS; activation и публикация не выполнялись. Следующий срез — переносимые ссылки, затем platform N/A/unshare и W12/W20/W25.

> **Обновление 25.11.2026, CI-RUST-OFFLINE-R2.** E-0078 сохранён открытым историческим RED: его sealed критерий требовал на пустом WSL cache именно `ed25519-dalek`, а новая изолированная проба первой дала missing `hex`; post-fetch observation был 14/14 и 7/7, но критерий не подменён. Отдельный E-0079/C-0354 запечатан и закрыт: ровно один `cargo fetch --locked` в core-rs перед Selftest; focused и manifest selection 5/5 на Windows/POSIX; повторный пустой WSL cache дал baseline 13/14 и 5/7 с `hex`, после fetch — 14/14 и 7/7; исторический CI 45499098427 отдельно подтвердил `ed25519-dalek`; Cargo.lock и production Rust неизменны. Commit `a151ca1` прошёл полный Windows selftest: 78 Python suites, rc=0, W18 14/14 при пустом status. Lab 79/7, seals 56/56, prereg 68/68; после C-0354 verify_claims --fast 315/0, coverage 347/347 anchored и strict 196/344 = 0.57, ANCHORED_WEAK. Граница: полный CI-PASS и independent review не заявлены; bridge unshare, Windows-only N/A, C-0340, 21 absolute link, directory durability, strict coverage и Lean↔Rust equivalence остаются открытыми; N/A не PASS; activation и публикация не выполнялись. Следующий срез — фактический CI-run после commit, затем остальные residuals и W12/W20/W25.

> **Обновление 25.11.2026, SELFTEST-DIAGNOSTICS-R1.** E-0077/C-0353 закрыт: failed suite теперь печатает summary, note и последние не более 30 строк уже сохранённого output; successful suite не печатает payload. Исторический RED 6/6 failures сохранён; focused 6/6 на Windows/POSIX. Implementation commit `685df94` прошёл независимые Windows и POSIX clean clone: W18 14/14, diagnostics 6/6, seals 54/54, lab 77/7, prereg 66/66; полный Windows selftest rc=0 при пустом status; после регистрации C-0353 verify_claims --fast 314/0, coverage 346/346 anchored и strict 195/343 (0.569), `ANCHORED_WEAK`. Прибор уже точно назвал development-scope W18 FAIL до commit и не затронул thresholds, N/A, corpus или rc. Граница: сами CI residuals не исправлены; полный POSIX selftest и полный CI-PASS не заявлены; independent review, Windows directory durability, strict claims coverage и Lean↔Rust equivalence остаются открытыми; N/A не PASS; activation и внешняя публикация не выполнялись. Следующий срез — фактический CI-run `685df94`, затем приоритетные residuals и W12/W20/W25.
> **Обновление 25.11.2026, W18-CLEAN-CLONE-R1.** Snapshot gate E-0073/E-0074 закрыт: baseline `f292734` воспроизводимо дал Review3 8/9 и stale pilot rc=1; implementation `7e5a618` прошёл отдельные Windows и POSIX clean clone с W18 controls 14/14, Review3 9/9, V1/V6 и V4 без провалов, pilot/registry rc=0, seals 51/51, `lab validate` 74/7 и пустым worktree. Checkout `loopmod.rs` закреплён как 191435 байт/3647 CRLF/`74c77403…`, Git blob отдельно 187788/0/`b2ffec5d…`; V6 `ChainInstances.lean` закреплён exact LF `2478/0/8cfe7c4d…` после исторического Windows RED `b32843d`. Stale pilot baseline принят только sealed correction `9727c890…` с fail-closed мутантами; registry seq=9 указывает candidate `head` на canonical card, seq=8 сохранён, `active=[]`. Закрыты E-0073/E-0074/C-0351, evidence — `research/outputs/W18-CLEAN-CLONE-R1-CLOSURE.txt`; coverage 344/344 anchored, strict 193/341, `ANCHORED_WEAK`. Граница: независимый review W18 не проводился; полный CI-PASS, absolute Windows links, C-0340 platform behavior, POSIX selftest residuals, Windows directory durability и Lean↔Rust equivalence не закрыты; N/A не PASS; activation и внешняя публикация не выполнялись. Следующий срез — разбор CI residuals и W12/W20/W25, без ослабления gates.

> **Обновление 25.11.2026, PREREG-CORRECTION-OVERLAY-R2.** После snapshot closure общий gate обнаружил C-0082: sealed E-0074 не содержал шесть обязательных методических полей. E-0075 R1 сохранён открытым историческим RED 5/8 и prereg 63/64; scope не расширялся задним числом. Отдельный E-0076/C-0352 реализует hash-verified source-bound inheritance всех отсутствующих обязательных полей с приоритетом явных полей overlay. Focused 8/8 на Windows/POSIX, prereg check 65/65 sensitivity, `check_artifacts C-0352` rc=0, `verify_claims --fast` 313/0, seals 53/53, `lab validate` 76/7; coverage 345/345 anchored, strict 194/342, `ANCHORED_WEAK`. Исходные E-0074/E-0075/source/sidecars не переписаны; missing/wrong-digest/traversal/incomplete-source/unrelated-incomplete остаются fail-closed. Evidence — `research/outputs/PREREG-CORRECTION-OVERLAY-R2-CLOSURE.txt`. Независимый review, полный CI-PASS и activation не заявлены; N/A не PASS.

> **Обновление 25.11.2026, W18 FINAL CLOSURE.** Closure commit `081b3a9` отправлен в `origin/main` вместе с `b32843d` и `7e5a618`. На чистом Windows worktree полный Python manifest — 76 suites/966 checks/0; W18 clean-clone 14/14. Финальные Windows/POSIX clean clone `081b3a9` дали W18 14/14, Review3 9/9, pilot/registry rc=0, seals 53/53, lab validate 76/7, prereg 65/65 и E-0076 focused 8/8 при пустом status; временные клоны удалены. CI run `45494108369` завершился failure: Rust/admission/plugin прошли, но POSIX selftest residuals, C-0147 transport error, C-0340 platform behavior, 21 absolute Windows link и два verify_claims FAIL остаются. Полный CI-PASS не заявлен; следующий срез — эти residuals, без ослабления gates.

> **Обновление 24.11.2026, W03-LIFECYCLE-R1-REVIEW3.** Финальная correction-попытка E-0070 закрыта локально: общий Python↔Rust corpus, строгая terminal-token boundary, structured per-run refusal, unknown-cost/final-overspend fail-closed, полный call→result→step lifecycle, on-disk fresh proof и разделение fresh/resume подтверждены. Review3 9/9 и regression 32/16/11 на Windows/POSIX без W03 N/A; native Windows и WSL Rust 1/1 + 4/4; полный Windows manifest 78 suites/1341 checks/0 провалов; выбранный POSIX W03/Rust aggregate 10/522/0. Независимый review PASS, substantive findings нет; gates 31/33 с двумя прежними N/A, fast probes 17/17, seals 49/49, verify_claims --fast 311/0, coverage ANCHORED_WEAK (strict 192/340 = 0.56). Закрыты E-0070/C-0350 и instrument corrections E-0067/E-0071/E-0072; исторические E-0066/E-0068/E-0069 остаются open как FAIL/NEEDS_CHANGES. Evidence — `research/outputs/W03-LIFECYCLE-R1-REVIEW3-CLOSURE.txt` и `research/outputs/W03-LIFECYCLE-R1-REVIEW3-INDEPENDENT-VERDICT.txt`. Граница: QEMU/provider, resume idempotency/retry, clean-clone/CI, Windows directory durability, production activation и Lean↔Rust equivalence не закрыты; N/A не PASS; внешняя публикация не выполнялась. Следующий технический срез — W18 clean-clone/HEAD-bound после разрешённого commit/push и фактического CI-run.

> **Обновление 23.11.2026, BRIDGE-REDIRECT-AUTH-R1.** Подтверждённая граница секрета закрыта: `urllib` следовал upstream `301/302/303` и переносил `Authorization` провайдера на redirect target (same- и cross-origin, синтетическая канарейка; RED — 32 провала). `Bridge.forward` теперь использует opener с `_NoRedirectHandler`; любой upstream `3xx` даёт фиксированный `502 {"error":"upstream redirect refused"}` без чтения тела и `Location`. GREEN: 10/10 target requests=0 и target Authorization=0, source Authorization=1, обычный upstream 200 сохранён; канарейка/Location/target отсутствуют в ответах, `bridge.log` и stdout/stderr. Регрессия: bridge 8/8, key isolation 7/7, win isolation 28/28, net namespace 16/16, общий selftest rc=0. Закрыты E-0043/C-0335, evidence — `research/outputs/BRIDGE-REDIRECT-AUTH-R1-2026-11-23.txt`. Граница: urllib/loopback, не V5 strict HTTP; TLS/proxy/DNS/конкретный провайдер не покрыты; не approval/activation/K9. Изменение `bin/bridge.py` разрешено владельцем; commit/push не запрошены и не выполнялись.

> **Обновление 23.11.2026, HEAD-CARD-CANONICAL-R1 (V4).** Единственная рабочая карточка `head` — canonical `lab/tools/cards/head.json` (`tool-card-v1`), перемещённая без read-resave: SHA-256 `361ad2ecd421fae57f7ec3ae4c5e7e5bc8befd4d6d21b68573c23a70e699fe97`, 5832 байта, 313 CRLF. Legacy `head_legacy` сохранён байт-в-байт в `lab/tools/archive/` со `status=superseded`; drafts пуст. RED до перемещения — 11 провалов; независимый GREEN — focused 17/27/33/18 без провалов, parity rc=0. Итоговая интеграция: selftest rc=0, `verify_claims --fast` 297/0, `lab validate` 44 эксперимента, gates 31/33 с двумя честными N/A (нет `runs/` и индекса журналов). `tool_card.validate` требует jsonschema Draft202012Validator и смысловые проверки для v1; `validate_activation` отвергает superseded/legacy; `card_atoms` явно запрещает v1→v0. Readers переключены на canonical, required-only fallback удалён и в `new_tool`, jsonschema 4.26.0 закреплён в CI, V4-тесты включены в selftest. Закрыты E-0044/C-0336, evidence — `research/outputs/HEAD-CARD-CANONICAL-R1-2026-11-23.txt`. Граница: карточка не доказывает соответствие Rust-исполнению; IR-перевод остаётся долгом; append-only registry history не переписывалась; не owner approval, production activation или K9_proven. Commit/push не запрошены и не выполнялись. Следующий отдельный срез — V5; K12/K11 и IR не начинать без решений владельца.

> **Обновление 23.11.2026, R9 — опросник «мосты из первых принципов».** Собран `docs/EXTERNAL-QUESTIONS-R9-BRIDGES.md` — вопросы для внешних ИИ-моделей от владельца (ИИ — новая технология, все подходы меняются, смотреть из первых принципов). Код не менялся; ссылки снимка — `ce7c64d`. Ответы сохраняются байт-в-байт в `docs/research/external/`, синтез — R9-SYNTHESIS.

> **Обновление 23.11.2026, R9.1 — первый внешний ответ и дополнение.** Ответ A на R9 сохранён байт-в-байт (`docs/research/external/2026-11-23-R9-answer-A.md`, SHA-256 `cf36482b7b66748d95d002b0060f3b245856b19f266272125a962439f137f275`), его позиции сжаты в развилки; собран `docs/EXTERNAL-QUESTIONS-R9-ADDENDUM.md` (X1–X10 — независимым моделям, S1–S10 — дожим A, V1–V5 — решения владельца). Проверено по коду: (1) `chain.py:101–104` — пустой `allowed_methods` у downstream отключает проверку методов, нужен вердикт владельца V1; (2) `policy_diff.py` сверяет Lean с Python-переносом Rust-функций; дрейф 19/14 закрыт `check_policy_parity.py`, но зазор «транскрипция vs настоящий Rust» остаётся; (3) в `chain.py` шесть кодов K9 (включая `K9_SCHEMA`), в дано R9 было пять. Ждут решений владельца: V1 семантика пустого списка методов, V2 K12 `no_untrusted_control`, V3 юрисдикция K11 внутри комнаты, V4 две карточки head, V5 протокол границы комната↔мост. Код не менялся.
> **Обновление 23.11.2026, R9.1-дожим и замер TCB.** Ответ A на дополнение сохранён байт-в-байт (`docs/research/external/2026-11-23-R9.1-answer-A.md`, SHA-256 `cc9af0617f5b560b751208314781ba76987036bfac91c829e9322d60e887ee8f`): самокоррекции (parity-гейт закрыл 19/14; VM для /v1/net обязательна уже сейчас; три формы законов — только trace-safety, гиперсвойства K7 вне fold), артефакты S1–S10 (IR v1, скелет policy_eval, фикстура V1, семантический конверт, K12, ветка r=0.28). Гейт «ссылки» больше не сканирует docs/research/external/* — сырые ответы байт-в-байт (decision-log, `3e6097f`). Новый FACT-CODE: `chain.py:79` — `proven` самодекларируемый boolean без привязки к proof-артефакту; кандидат V6. Замер рукописной поверхности — `research/outputs/TCB-LOC-R1-2026-11-23.txt`: Lean 444 + Python 974 + Rust 3134 = 4552 строк в трёх представлениях одной семантики (гипотеза «на порядок» не опровергнута). Ждут решений владельца V1–V6. Собран `docs/EXTERNAL-QUESTIONS-R9.2.md` — V1–V6 переформулированы как технические вопросы для моделей (указание владельца).
> **Обновление 23.11.2026, R9-SYNTHESIS.** Ответы независимых моделей B и C на R9.2 сохранены байт-в-байт (SHA-256 `022cbf52…4830`, `e53b0280…87bd`); синтез и план — `docs/R9-SYNTHESIS.md`. Консенсус 3/3: V1 deny-all + обязательное поле (семантика покрытия); V2 K12 — поправка конституции; V3 K11 uniform + scoped-worker — поправка конституции; V6 proven → объект с subject-хешем (сейчас) и proof-package с запуском pinned Lean (при оживлении admission); V4 — код на стороне C: живая карточка — tool-card-v1 в drafts/, cards — legacy tombstone (промоушен сейчас); V5 — B/C: канонический HTTP-subset сейчас, проба VSOCK-WIN-R1 пре-регистрируется (ожидаемо RED). Этап 0 (V1→V6→V4→V5, ~4–6 дней) — без поправок конституции; Этап 1 — по «да» владельца (ADR K12, ADR K11, церемония ключа); Этап 2 — IR-ядро. Решение владельца: реализация, новых брифов не нужно.

> **Обновление 23.11.2026, R9 V6 — proof-binding вместо boolean.** V1 из baseline `31a7b561` уже закрыт; продолжение реализовало V6. `bin/chain.py` больше не принимает `proven:true`: downstream требует закрытый объект `{kind, artifact, sha256, subject_sha256}`, kind — `lean-instance`; subject — канонический JSON всей цепочки без bridge-level `proven`, artifact — безопасный repo-relative путь и exact-byte SHA-256. Отказы разнесены по `K9_PROVEN_BAD_FORMAT`, `K9_PROVEN_MISSING_ARTIFACT`, `K9_PROVEN_HASH_MISMATCH`, `K9_PROVEN_SUBJECT_MISMATCH`; strict CLI отвергает duplicate keys, float/NaN и unsafe integer. 43/43 теста, пять V1-фикстур сохранили вердикты, machine report `research/proofs/k9-chain-instances.json` детерминирован (`--check` rc=0). Lean `Proofs` и новые `ChainInstances` собраны под rc2, аксиомы стандартные, все три negative-control модуля отвергнуты; мутант boolean guard дал 23 провала и восстановлен байт-в-байт. `verify_claims --fast` — 295 исполняемых утверждений, 0 провалов; полный live-прогон не зелёный (17 старых environment-dependent отказов, C-0334 проходит). Selftest rc=0; финальные gates 31/33, два N/A названы (журналы, run-index; Rust уже оценён после сборки бинарника полным прогоном). Закрыты E-0042 и C-0334, evidence — `research/outputs/V6-PROOF-BINDING-R1-2026-11-23.txt`. Граница: привязка не доказывает истинность доказательства, pinned Lean checker'ом не запускается, соответствие downstream-кода модели не проверено; `K9_model_checked`, не `K9_proven`. На момент закрытия V6 изменения были локальными; публикация в main — отдельное действие по явному поручению владельца. Следующий шаг этапа 0 — V4: промоушен `drafts/head-v1.draft.json` в `cards/head.json` с legacy tombstone и обновлением parity reader.

> **Обновление 21.11.2026, K9 — модель композиции (`K9_model_checked`).**
> По прямому выбору владельца («K9: модель композиции») собрана модель
> `proofs/Proofs/Composition.lean`: T1 — замыкания складываются и остаются
> внутри границы; T2 — пошаговой проверки недостаточно (`secretStep` и
> `netStep` по отдельности не утекают, их композиция утекает); T3/T4 —
> утечка даёт отказ, безопасная композиция исполняется; T5/T6 — downstream
> без доказательства делает цепочку недопустимой. Аксиомы только стандартные;
> `CompositionNegative` отвергнут (три ложных утверждения, `decide` их
> опроверг). Checker `bin/chain.py` — policy-only: допустимая цепочка
> `ok=true, rc=0`; отказы `K9_ADJACENT_REQUIRED`, `K9_CHAIN_UNPROVEN`,
> `K9_DOWNSTREAM_MISSING_DEST`, `K9_DOWNSTREAM_MISSING_METHOD`,
> `K9_TAINT_ESCAPE` — `rc=3`; 16/16 проверок, `python tests/test_chain.py`
> `провалов: 0` (C-0332, E-0040,
> `research/outputs/K9-COMPOSITION-R1-2026-11-21.txt`).
> Граница: проверяются объявленные замыкания и адреса мостов, не код
> downstream и его egress; taint только `secret:*` и сеть; скрытые каналы
> и соответствие Rust-кода модели не покрыты. Это `K9_model_checked`, не
> `K9_proven`; active пуст, настоящий owner-ключ не создавался. Коммит
> локальный, наружу ничего не публиковалось — нужен явный «да» владельца.
> Старая копия `C:\111\harness` разошлась с remote (6 локальных коммитов
> new10 WIP + 98 remote): WIP сохранён в ветке `wip/new10-flake-2026-11-15`
> и в stash, `main` приведён к `origin/main` (`774d187`).
> Перед коммитом подняты локальные артефакты старой копии (без ослабления
> проверок): `runs/accept/journal-default-threshold.bin` мигрирован
> HSJ1→HSJ2 (13 событий, seq/kind/payload сохранены, пересчитан только CRC
> по ADR-0056; тот же честный прогон теперь читается приёмкой), rust-артефакт
> пересобран (`141 passed, 0 failed`), `research/claims-coverage.json`
> пересчитан под C-0332 (325 утверждений, 325 закрытых, строгое покрытие 0.56).
> Итог: `python bin/hs.py selftest` зелёный, `python bin/hs.py gates` —
> 33 из 33, без N/A.

> **Обновление 18.11.2026, барьер записи внешнего помощника (Landlock + low-IL).**
> `bin/net.py` больше не может писать в комнату/репозиторий. Перед разбором
> запроса и до сети ставится Landlock (ABI ≥ 3, права записи), единственный
> разрешённый путь — `runs/net`; при ABI < 3 — отказ `fs-sandbox` до сети.
> На `/mnt/c` (9p/drvfs) Landlock не узнаёт существующие inode, поэтому журнал
> и `session.json` открываются до барьера и пишутся через fd; новых путей это
> не открывает. Красный репро: копия HEAD пишет `room/protected.txt`
> (`SANDBOX=absent, PROTECTED_WRITE=1`, текст `PWNED`). После: `PROTECTED_WRITE=0`
> (errno 13), `STATE_WRITE=1, JOURNAL=1, SESSION_RESULTS=1, RC=0`; ABI=0 —
> отказ до fetch, rc=3; плечи D/E на 9p — журнал и сессия через fd, защищённая
> запись отвергнута; Windows low-IL — `PROTECTED_WRITE=0, STATE_WRITE=1`, 28 ok
> (C-0331, E-0039, `research/outputs/NET-FS-WRITE-BARRIER-R1-2026-11-18.txt`).
> Регрессии: `test_bridge.py` 8/8, `test_bridge_key_isolation.py` PASS,
> `test_bridge_net_namespace.py` PASS, гейты локально — 31/33 (N/A 2),
> `verify_claims --fast` — 292/292, `lab validate` — реестр связен.
> Граница: барьер ставится после старта интерпретатора; чтение и сеть не
> ограничены; на 9p через fd пишутся только два файла состояния; прямой запуск
> `net.py` вне моста на Windows не покрыт; `runs/net` остаётся downstream-
> записью; симлинки, жёсткие ссылки и гонки не покрыты; это не K9; настоящий
> ключ не использовался, active пуст, K9_proven нет.
> Следующее — K9 (`composition_preserves`).
> **Проверенный handoff-коммит:** `7edd412`; CI `44350168720` — success, все 6 job'ов.
> docs-правки после него не меняют код и проходят тот же workflow.

> **Обновление 18.11.2026, Windows-изоляция `/v1/net` — low-IL (H-0010).**
> Windows-ветка больше не запускает `net.py` обычным ребёнком: `bin/win_lowil.py`
> создаёт restricted-токен, ставит `TokenIntegrityLevel = S-1-16-4096` (Low),
> запускает `CreateProcessAsUserW` с pipes, NUL на stdin и job object
> kill-on-close; `runs/net` опускается до метки Low, иначе low-процесс не запишет
> журнал (это downstream-данные, не первая комната). Плечо A (medium напрямую)
> видит канарейку в PEB моста — `FOUND=1, FOUND_ANY=1`; плечо B через мост —
> `200, NET_PROBE=1, IL_RID=4096, FOUND=0, FOUND_ANY=0, ERR=OpenProcess err=5`;
> C без лаунчера — 503 «не найден», D с нерабочим — 503 «не работает», `net.py`
> в C/D не исполняется; 24 ok, провалов 0 (C-0330, E-0038,
> `research/outputs/WINDOWS-NET-LOWIL-R1-2026-11-18.txt`).
> Регрессия: `test_bridge_key_isolation.py` PASS на Windows (allowlist; теперь
> через low IL), `test_bridge.py` 8/8, `test_bridge_net_namespace.py` PASS в WSL
> (Linux-ветка не менялась), реальный `net.py links` под low IL — rc=3 no-page,
> журнал пишется. Граница: Windows-only; token-файл, командная строка, файловая
> система, сеть, ptrace-аналог и K9 не покрыты; проба кэшируется; low-состояние
> `runs/net` доступно low-процессам; настоящий ключ не использовался, active пуст,
> K9_proven нет. Коммит кода: `b819546`; гейты локально — 31/33 (N/A 2),
> `verify_claims --fast` — 291/291, `check_autonomy --staged` — ok.
> Следующее — запрет записи внешнего в комнату 1 и K9.

> **Обновление 18.11.2026, гигиена EOL и названная причина 503.**
> Пять JSON переписывались с CRLF при неизменном содержимом: `verify_claims --fast`
> внутри гейтов запускал `score_h2`, `build_reviews_index`, `review_debt` и
> `make_vectors`, а `Path.write_text` без `newline` на Windows даёт CRLF. Добавлен
> `newline="\n"`: после повторного прогона `crlf=0, bytes_equal_head=True` для всех
> пяти, гейты 31/33 N/A 2, пробы 17/17
> (`research/outputs/LF-WRITERS-2026-11-18.txt`). Запинненные CRLF файлы не тронуты.
> Прибор R2 усилен: плечи C и D проверяют причину отказа («unshare не найден» /
> «не работает»), 16/16 вместо 14; amendment в пре-регистрации, критерий не менялся
> (`research/outputs/BRIDGE-NET-NAMESPACE-R2-2026-11-18.txt`, C-0329, E-0037).
> Граница: общего стража переводов строк нет; Windows, файловая система/сеть/token/
> ptrace не покрыты; это не K9 и не активация.
> **Проверенный handoff-коммит:** `08583f8`; docs-правки после него не меняют код
> и проходят тот же workflow.

> **Обновление 18.11.2026, `/v1/net` в PID-namespace: решение A принято и реализовано.**
> Владелец выбрал A («давай а»), поэтому `bin/bridge.py` изменён: на Linux `net.py`
> запускается через `unshare -U -p -f --mount-proc`; без `unshare` — `503` и никакого
> запуска (fail-closed). Красный репро: подставной помощник видел ключ (`FOUND_ANY=1`),
> PATH без unshare давал 200 и исполнял `net.py` (4 провала); после — `NET_PROBE=1,
> FOUND_ANY=0`, без unshare `503` и маркера исполнения нет (11/11), регрессия allowlist
> на Windows PASS (C-0328, E-0036,
> `research/outputs/BRIDGE-NET-NAMESPACE-R1-2026-11-18.txt`). CI этого среза упал:
> после включения namespace C-0324 на Linux-раннере перестал видеть исполнение
> `net.py`. Добавлена одноразовая проба `unshare` (C-0329, E-0037): найденный, но
> нерабочий `unshare` теперь даёт `503` и не запускает `net.py` (до пробы — 200 с
> error, 1 провал; после — 14 ok; затем усиление до 16 ok с проверкой названной
> причины «не найден»/«не работает»); env-тест C-0324 на Linux получил
> shim launcher'а, потому что его предмет — окружение, а не namespace.
> `research/outputs/BRIDGE-NET-NAMESPACE-R2-2026-11-18.txt`. Граница: Windows не
> покрыт (H-0010), файловая система, сеть, token-файл и ptrace не изолированы;
> WSL-прогон под root; проба кэшируется; это не K9.
> Следующее — Windows-механизм изоляции, запрет записи внешнего в комнату 1 и K9.
> **Проверенный handoff-коммит:** `551e179`, CI `44303600442` — success, все 6 job'ов.
> Перед ним: `f1e4106` (реализация A; CI `44301185581` — красный по C-0324 на Linux,
> разобран в C-0329), `551e179` (проба unshare и R2); docs-правки после него не меняют
> код и проходят тот же workflow.

> **Обновление 18.11.2026, метка внешнего в комнате и честная сводка Rust-тестов.**
> Разрыв K9 закрыт со стороны комнаты: `HttpBridge::net_request` теперь возвращает
> `[external_untrusted]` и на успешный `output`, и на отказ; красный репро (старый
> `model.rs` + новый интеграционный тест) дал 2 FAILED, после — 141/141 (C-0325,
> `research/outputs/ROOM-EXTERNAL-TAINT-R1-2026-11-18.txt`). При этом найден дефект
> прибора: `bin/rust_tests.py` печатал «провалов: 0» при красном интеграционном тесте,
> потому что брал первое вхождение; теперь суммирует по всем бинарникам, 4/4 (C-0326).
> Мост `bin/bridge.py` не менялся. Остаётся: метка — текст, а не политика исполнения;
> модель может её проигнорировать; ответ провайдера не помечается; запись внешнего в
> комнату и K9 не доказаны; token-путь в argv и same-uid `/proc` остаются на Windows.
> Изоляция внешнего помощника на Linux сделана в C-0328 (PID-namespace); следующий
> технический шаг — Windows-механизм и запрет записи внешнего в комнату 1, а не
> ослабление реестра.

> **Обновление 18.11.2026, граница комнаты 1 и внешних (после уточнения владельца).**
> Владелец уточнил порядок: харнес — инструмент моделей; владелец только передаёт важное
> (пароли, ключи, личное) в первую комнату; модель сама пишет инструменты, сохраняющие её
> безопасность; внешние мосты подключаются к инструментам, но после внешнего всё
> недоказано и в комнату 1 не возвращается. Поэтому ближайший технический шаг — не новая
> церемония ключа, а K6/K9 на границе: мост не получает ключ, внешний результат помечается
> и не пишется обратно. Один канал уже закрыт: `/v1/net` наследовал `HS_BRIDGE_KEY`;
> после allowlist-окружения канарейка не появляется ни в ответе, ни в журнале (C-0324,
> `research/outputs/BRIDGE-KEY-ISOLATION-R1-2026-11-18.txt`). Остаётся token-путь в argv и
> same-uid доступ через `/proc`; метка `external_untrusted` сделана на границе комнаты
> (C-0325); запрет записи внешнего в комнату 1 остаётся. Текущий реестр строже конституции: `active` требует подписи для
> всех; если модель должна сама активировать инструменты вне комнаты 1, это отдельное
> решение владельца, а не тихое послабление.

> **Обновление 18.11.2026, два разрыва допуска закрыты (без активации).** Promoter теперь
> связывает `--job` с проверенным admission: `root`, fixture-манифест, шесть digest-путей,
> manifest/sig/anchor, запрет per-case override; при расхождении — отказ до store/launch.
> Job передаётся хосту точными байтами через запечатанный memfd и `--job-fd`, а не путём.
> Runtime `head` сверяет и размер, и **sha256 содержимого** фикстуры; `MAX_HASH_BYTES = 8 MiB`
> даёт `K4` вместо неограниченного чтения, хешируются те же байты, которые выдаются.
> Проверки: Rust lib — **133 passed** (2 новых: same-size/different-bytes → `K11`,
> выше предела → `K4`); promoter self-test — **18/18 Windows, 21/21 WSL**; активационная
> репетиция — **34/34 WSL, 22/22 Windows**; owner-церемония — **57/57 WSL, 45/45 Windows**;
> HEAD-SLICE host+QEMU — **PASS**. Evidence:
> `research/outputs/PROMOTER-JOB-BINDING-R1-2026-11-18.txt`,
> `HEAD-EDGE-R1-2026-11-17.txt`, `ACTIVATION-REHEARSAL-R1-2026-11-17.txt`,
> `HEAD-SLICE-R1-2026-11-18.txt`; C-0322/C-0323. Файл `...-17.txt` не менялся: его
> digest заморожен в `PILOT-GENERATOR-R1`; повтор после sha256 — отдельный `...-18.txt`.
> **Известные разрывы (не закрашены):** promoter не реализует полную семантику карточки;
> реестр не проверяет подпись и не имеет allowlist owner-anchor; `run_tool_g` не имеет ветки
> `head`; предел 8 MiB означает отказ для большой фикстуры, а не потоковое чтение.
> Production `head` — `candidate`, `active` пуст; настоящий owner-ключ не создавался,
> admission не подписан, `K9_proven` не выдан, наружу ничего не публиковалось.
> **Следующее действие — владелец:** церемония ключа и подпись admission либо отказ; после
> подписи — событие `admitted`, production `active` и отдельный живой эксперимент `head`.
> **Проверенный handoff-коммит:** `3a055ca` (CI `44282496337` — success, все 6 job'ов).
> До него: `a999037` (реализация), `567254f` (C-0322 в CI без cryptography).
> Docs-правки после него: `5ceeff6`, CI `44282714085` — success, все 6 job'ов.

> **Более ранний снимок (R8/этап 12; 17.11.2026).** **Обновление 17.11.2026, R8 реализован.** Актуальный handoff —
> [`docs/SELF-TOOLING-2026-11-16.md`](SELF-TOOLING-2026-11-16.md), §1.11–1.12.
> **Последняя точка:** `fe143b6` (сухая owner-церемония в песочнице); CI
> `44163715508` — **success**, все 6 job'ов, включая новый шаг `admission`. Перед ним:
> `700d516` (байтовый откат проб и CRLF-пин карточки), `8c30f27` (CI-гейты),
> `c063ded` (test-only репетиция и evidence), `a95fe58` (guard `test_only:false`);
> ранее `edbf085` (CRLF-пиннинг) и `fe27d07` (handoff). Реализация R8 — этапы 0–12:
> `e82dc22` (решения и словарь v3), `d95c533` (репро и policy), `96470e9` (write),
> `318eb9e` (legacy), `729fee8` (KVM_RUN), `f790ef5` (admission/promoter), `8d1f542`
> (head slice), `a6e7292` (реестр), `92963cf` (пилот), `a95fe58` (guard test-only),
> `c063ded` (репетиция), `8c30f27` (CI), `700d516` (байтовый откат проб и CRLF-пин
> карточки), `fe143b6` (сухая owner-церемония).
> Этап 11 — test-only активационная репетиция: **33/33 PASS** в WSL,
> guard явного `test_only:false`, песочный `admitted_inactive`, promoter launch;
> CI job `admission` — **31/31** без `--build` (бинарь собирается отдельным шагом);
> evidence — `research/outputs/ACTIVATION-REHEARSAL-R1-2026-11-17.txt`, C-0317.
> Этап 12 — положительная ветка в песочнице: эфемерный ключ с anchor `test_only:false`,
> promoter без `--allow-test-only`, песочный `active=[head]`; **30/30 PASS** в WSL,
> **28/28** в CI без `--build`, **19/19** на Windows без launch; production `head` —
> `candidate`, `active` пуст; evidence —
> `research/outputs/OWNER-CEREMONY-DRY-RUN-R1-2026-11-17.txt`.
> Runbook — [`docs/OWNER-RUNBOOK-2026-11-17.md`](OWNER-RUNBOOK-2026-11-17.md).
> Первый CI `44155903515` был красным только по представлению: проба гейта откатывала
> `HEAD-SLICE-R1.json` текстом и нормализовала CRLF→LF, а карточка head не была
> запиннена и получала LF. `700d516` вернул байтовый откат и запиннил карточку CRLF,
> не ослабляя exact-byte сверку и не меняя запечатанные digest'ы.
> **Проверенный handoff-коммит:** `d0fb60d`, CI `44165290004` — success; docs-правки
> после него не меняют код и проходят тот же workflow.
> Решения Q11–Q18/F04/A01 — [`docs/DECISIONS-R8-2026-11-17.md`](DECISIONS-R8-2026-11-17.md);
> выбраны агентом по делегированию владельца «делай сам все поочерёдно», не approval и не
> изменение конституции. Q1–Q10 не переоткрывались:
> [`docs/DECISIONS-R5-2026-11-16.md`](DECISIONS-R5-2026-11-16.md).
>
> **Что закрыто измерением:** KVM_RUN в WSL2 (`-M microvm -accel kvm`, QMP
> `present/enabled=true`, tracepoint, отрицательный контроль без `/dev/kvm`);
> HEAD-SLICE-R1 — PASS (8/8 критических контролей, normal 3 строки/144 B/`truncated=true`,
> 3 повтора, host+QEMU); PILOT-GENERATOR-R1 — PASS (20/20 спецификаций, 16/16 + 8/8
> мутантов, 3/3 генерации и прогона). Полные evidence — §1.11 SELF-TOOLING и
> `research/outputs/`, `research/kvm/`.
>
> **Что НЕ сделано:** настоящий owner-ключ не создан и не читался; admission не подписан;
> `head` остаётся candidate и отвечает `S13_TOOL_INACTIVE`; `registry.state.json` —
> `active` пуст; ни один инструмент не активирован; `K9_proven` не выдан; наружу ничего
> не публиковалось. Положительная ветка этапа 12 проверена только эфемерным ключом:
> это не approval и не замена церемонии.
>
> **Следующее действие — владелец:** прочитать evidence и решения, провести церемонию
> ключа и подписать admission (или отказать). После подписи — registry event и отдельный
> эксперимент на живой `head`; это новый порог, не продолжение HEAD-SLICE-R1.
>
> Разделы ниже — предыдущий снимок `ec07951` и блок R8-до-реализации; они сохранены как
> история, а не текущее состояние.

**HEAD предыдущего снимка:** `ec07951` — на входе было `2d556ee` (15.11); за ту смену 6 коммитов.
Дерево было чистое, синхронно с origin, CI зелёный (13 прогонов подряд после 383 падений).

## Снимок состояния

| что | команда | результат |
|---|---|---|
| гейты (клон, CI) | `python bin/hs.py gates` | **exit 0** — профиль `auto`: 30 из 32, N/A 2 с причиной |
| гейты (full) | `python bin/hs.py gates --profile full` | exit 1 ровно по отсутствию `runs/` |
| покрытие | `python bin/coverage.py CLAIMS.md` | 305 утверждений, 305 закрытых, anchored 1.00, strict 0.56 |
| Rust-тесты | `python bin/rust_tests.py` (WSL) | 75 из 75 |
| Lean | `python bin/lean_wsl.py` | агрегат собирается, 11 теорем, оба NC отвергнуты |
| CI | `gh run list -L 1` | success — 13 подряд |
| реализации | v0.1.0, LICENSE MIT | релиз создан |

## Что сделано за смену (по коммитам)

```
ec07951 docs: F-0094 — собственный README не проходит собственную мерку
31f9a3c test: VERIFY-REPO-R3 — поверхность прибора на бенчмарках есть, порог не понижен
92f4498 fix: verify_repo не читает блоки кода и не считает параметр командой
8a7cf8b feat: herness verify — измерение проверяемости чужого README
193ee3d fix: 31 замена путей к чекауту + гейт переносимости (F-0093, C-0305)
8373d07 docs: бриф R2 — 12 вопросов о доказательствах, capability и генерации
01f710a feat: карточка инструмента (валидатор+рендер) и DESIGN-0002
3e0c16e feat: версия формата журнала сверяется с бинарником комнаты (C-0308)
647dd34 feat: проверка достижимости Lean-модулей (C-0310) + разбор marfagenez
4dd3329 feat: карточка сводится в атомы nomos и сверяется с политикой (C-0312)
93a1d55 docs: предложение — харнесс пишет мосты под задачи (PROPOSAL-0001)
a9bec06 docs: анкета владельцу + отдельный бриф для поиска
511d063 docs: RESEARCH NOTE — накопитель (раунды 1-3, два независимых ответа, R2)
0c4f326 docs: раунд 5 — R3 результаты (два независимых ответа, находки)
6c13710 docs: бриф R3 — 8 вопросов о синхронизации представлений
```

Полный список с описанием — `research/RESEARCH-NOTE.md` (единый накопитель).

## Статус фаз

| фаза | статус | где |
|---|---|---|
| **Фаза 0** — прибор честен, CI зелёный | **закрыта** | `lab/prereg/PHASE0-CI-GREEN.json`, 13 CI подряд |
| **VERIFY-REPO-R1** — 5 чужих README | **закрыта PASS** | `research/verify/INDEX.md` |
| **VERIFY-REPO-R2** — таблицы | **закрыта FAIL** (0 табличных чисел), расширение отменено | `lab/prereg/VERIFY-REPO-R2.json` |
| **VERIFY-REPO-R3** — бенчмарки | **закрыта FAIL** (2 из 5, порог 3), поверхность подтверждена | `research/verify-r3/INDEX.md` |
| **DESIGN-0002** — карточка, генератор | **срез сделан** (`bin/tool_card.py`, `C-0311`); генератор `new_tool.py` — следующий шаг | `docs/DESIGN-0002-tool-generation.md` |
| **PROPOSAL-0001** — мосты от задач | **предложение** — не решение, ждаёт пре-регистрации | `docs/PROPOSAL-0001-task-written-bridges.md` |
| **RESEARCH NOTE** — 5 раундов, 4 внешних ответа | **накапливается** | `research/RESEARCH-NOTE.md` |
| **R3 ответы** — синхронизация Lean/Rust, изоляция | **получены, не применены** | `docs/EXTERNAL-QUESTIONS-R3.md`, ответы в RESEARCH-NOTE раунд 5 |
| **Анкета владельцу** | **отправлена, не заполнена** | `docs/OWNER-QUESTIONS-2026-11-16.md` |

## Что проверено (команда → rc → артефакт)

- `python bin/hs.py gates --profile auto` → **0** → 30/32, N/A 2
- `python bin/hs.py gates --profile full` → **1** — ровно 2 причины «нет runs/»
- `python bin/hs.py selftest` → **0**
- `python bin/rust_tests.py` → **0** (75 тестов, WSL)
- `python bin/check_probe_coverage.py` → **0** (ПРИБОР ЧЕСТЕН)
- `python bin/readme_numbers.py` → **0**
- `python bin/seal.py verify-all` → **0** (17 печатей)
- `python bin/check_lean_imports.py` → **0** (8 модулей, 5 корней)
- `python bin/binary_version.py --check` → **0** (HSJ2 совпадает)
- `python tests/test_verify_repo.py` → **0** (14 проверок)
- `python tests/test_tool_card.py` → **0** (9 проверок)
- `python tests/test_card_atoms.py` → **0** (10 проверок)
- `python tests/test_binary_version.py` → **0** (4 проверки)
- `python tests/test_lean_imports.py` → **0** (5 проверок)
- `node plugin/test/journal.test.js` → **0** (9 проверок)

## Что НЕ проверено

- CI на ubuntu: `cargo test --lib` — **первое измерение было на пуше, зелёное** (но не повторялось
  многократно). Lean и QEMU-комната в CI не запускаются.
- `crash-resume` и живая приёмка комнаты — не перемерялись (образ `acc.img` gitignored).
- `H-0180` мост Lean → C → Rust — пре-регистрация есть, прогона нет.
- NC с witness — предложено (R3-4), не реализовано.
- Переписывание 6 инструментов под карточки — задача владельца ответила «все», но работа не начата.

## Открытые находки (живые)

| # | суть | следующий шаг |
|---|---|---|
| F-0027 | crash-resume к раннему крашу | требует QEMU + образ |
| F-0074 | флаки N04 | улики при FAIL есть, 3×N04 не прогонялись |
| F-0084 | QEMU guestfwd на Windows | отложено (альтернатива virtio-serial) |
| F-0093 | 35 из 48 `.lean` не компилировались — **закрыто**, но ~15 скриптов с чужими путями остались | `bin/check_abs_paths.py` ловит, но не все исправлены |
| F-0094 | собственный README не проходит собственную мерку (7 чисел, 0 команд) | записано, исправление требует переписывания README |
| N6 | SSRF: литерал 198.18/15 + rebinding | `SSRF-HARDEN-R1` — не пре-регистрировано |
| H-0180 | мост Lean→C→Rust | пре-регистрация есть, прогона нет |

## Что НЕ решено (владельцу)

| id | суть | следствие |
|---|---|---|
| O1 | цель на две недели: автогенерация / пользователи / ядро | порядок всех очередей |
| O4 | первый тип задачи для моста | вертикаль |
| O5 | `--freeform` в v1: да или нет | дизайн генератора |
| O6 | переписать 6 инструментов под карточки — да, но работа не начата | объём рефакторинга |
| O7 | конституция харнеса: пул правил-законов, исполняемый | новый артефакт |
| O9 | письма авторам — не надо | черновик остаётся как артефакт |
| O10 | публиковать разборы — да, если нет ключей | зона A расширена |
| O11 | части публиковать — да, дорабатывать и там, и там | синхронизация контекстов между машинами |

## Текущее следующее действие (17.11.2026, после R8)

1. `python bin/hs.py gates` — ожидается rc=0, профиль `auto`, N/A с причиной; `N/A` не «зелёный».
2. Q1–Q10 приняты владельцем; запись — [`docs/DECISIONS-R5-2026-11-16.md`](DECISIONS-R5-2026-11-16.md).
   Словарь отказов v2, черновик схемы, scorecard, фикстура и `HEAD-SLICE-R1` созданы.
3. R8: пять сырых ответов и синтез в репозитории. Владелец читает
   [`docs/R8-SYNTHESIS.md`](R8-SYNTHESIS.md) и решает Q11–Q18, F04 и A01; ответы R8 —
   рекомендации, не approval. Перед принятием утверждения проверяются по коду, расхождения —
   failing-репро.
4. До решений не реализовывать `head`, admission, комнату, promoter, миграцию и генератор;
   не менять policy/registry/схему/конституцию. Допустимы документы, failing-репро тесты и
   сохранение улик.
5. Сначала — дешёвые обратимые починки с репро и тестом: parity policy JSON↔Rust, write-scope
   нормализация, `NO_XDEV`, потолок `read`/`head`, молчаливые пропуски `search`/`list`, ложный
   `active` в реестре. Каждая отдельным коммитом, без ослабления гейта.
6. Затем — измеренная комната (один `-accel kvm`, без fallback, `KVM_RUN` как событие); после
   Q11/Q12/Q13 — Rust-срез `file_read_stream` и `HEAD-SLICE-R1` по запечатанному порогу; FAIL
   сохраняется. После Q15/A01 — promoter с проверкой допуска; после Q18 — производный `active`
   и `search` вне допуска; после Q16 — пилот генератора. `K9_proven` не выдавать ни на одной
   ступени.

Актуальный handoff с деталями — [`docs/SELF-TOOLING-2026-11-16.md`](SELF-TOOLING-2026-11-16.md).

## Точное следующее действие предыдущего снимка (ec07951)

1. `python bin/hs.py gates` — убедиться, что rc=0.
2. Ответы на R3 (уже в RESEARCH NOTE раунд 5) — применить:
   a. NC с witness (R3-4) — переписать все 3 негативных контроли.
   b. Синхронизация Lean wildcard (R3-1) — до DRT.
   c. BridgeNegative в агрегат (R3-5) — после witness.
3. Анкета владельцу — когда придёт ответ, перенести в `owner-preferences.json`.
4. Далее по RESEARCH NOTE раунду 5: DRT, provenance, comprehension-тест.

## Читать в порядке

1. `AGENTS.md` — правила.
2. `docs/SELF-TOOLING-2026-11-16.md` — актуальный handoff: что сделано, где остановились.
3. Этот файл — текущая шапка и история предыдущего снимка.
4. `docs/DECISIONS-R5-2026-11-16.md` — принятые Q1–Q10 и что они не доказывают.
5. `docs/EXTERNAL-QUESTIONS-R8.md` — открытые развилки Q11–Q18, F04, A01 и AUDIT.
6. `docs/R8-SYNTHESIS.md` — синтез пяти ответов R8, проверенные факты и рекомендуемый порядок.
7. `docs/R7-SYNTHESIS.md` — синтез пяти ответов R7; исторический слой.
8. `docs/R6-SYNTHESIS.md` — синтез шести ответов R6; исторический слой.
9. `docs/research/external/` — сырые ответы R5–R8 с печатями; не решения.
10. `docs/EXTERNAL-QUESTIONS-R7.md` — 11 вопросов предыдущего круга.
11. `docs/EXTERNAL-QUESTIONS-R6.md` — 22 вопроса круга до него.
12. `docs/EXTERNAL-QUESTIONS-R5.md` — 24 вопроса круга до него.
13. `docs/EXTERNAL-QUESTIONS-R4.md` — 45 вопросов круга до него.
14. `docs/CONSTITUTION-v0-2026-11-16.md` — K1–K11 и юрисдикция.
15. `research/RESEARCH-NOTE.md` — исследования R1–R3.
16. `docs/DESIGN-0002-tool-generation.md` и `docs/PROPOSAL-0001-task-written-bridges.md` — карточка,
    генератор и мосты.

## Стоячие правила

- пре-регистрация с порогом ДО прогона, потом код, потом вердикт
- гейт не ослабляется; смена порога — отдельный ADR
- отрицательный результат остаётся результатом
- число без команды — не результат
- в каждом отчёте — «что это не доказывает»
- секреты не в контекст и не в git
- ничего наружу без явного «да» владельца
- N/A — не «зелёный»: проверка не состоялась


## Обновление 21.12.2026 — K9 (composition_preserves)

- Lean: Proofs.Composition (T1–T6) собирается; CompositionNegative отвергнут.
- Checker: bin/check_chain.py + tests/test_chain.py (7/7 PASS).
- Команда: hs.py chain --input <json>.
- Следующее: доработка room_ui / интерфейс (образ комнаты не собран на Windows).


## Обновление 21.12.2026 — интерфейс

- room_ui_simple.py: веб-интерфейс проверки композиции (порт 8792).
- run_task (room_ui.py) зависит от образа комнаты (не собран на Windows).
- Следующее: сборка образа в WSL или доработка room_ui.py.
