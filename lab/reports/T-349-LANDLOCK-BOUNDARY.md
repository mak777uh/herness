# T-349 / F-AUD-2 — Landlock в core-rs: только ABI-проба, не enforcement

**Статус: honest boundary зафиксирована; lead review. Board T-349 оставлен `claimed`.** Выбран минимальный корректный срез: **не** добавлять Landlock ruleset в этом S-срезе, а честно записать фактическую границу. Никакой новой активации/прав/сети/LLM; active room/GUI/data не тронуты.

## Что проверено (RED / факт)

- `core-rs/src/main.rs:25-38`: `fn landlock_abi()` делает только `syscall(SYS_LANDLOCK_CREATE_RULESET=444, NULL, 0, VERSION_FLAG)` — запрос ABI, без создания ruleset. `main.rs:849` печатает `landlock ABI: {value}`.
- В `core-rs/src/*.rs` (13 файлов) **0** вхождений кода `landlock_add_rule`, `landlock_restrict_self`, `SYS_LANDLOCK_ADD_RULE`, `SYS_LANDLOCK_RESTRICT_SELF`, `LANDLOCK_RULE_*`, `LANDLOCK_ACCESS_*` в коде (в комментариях/константах ABI-пробы Landlock упоминается). `core-rs/landlock-probe.c` — тоже только ABI probe, не ruleset.
- Фактические слои, которые реально есть в `core-rs`: `openat2` + `RESOLVE_*` (admit.rs/head.rs/loopmod.rs) для файловых путей и seccomp-BPF socket-фильтр в `sandbox.rs` (`PR_SET_NO_NEW_PRIVS`, `PR_SET_SECCOMP`, `SYS_socket`). Это не полнота песочницы и не K9; Landlock LSM в ядре включён и ABI виден, но процесс его не активирует.
- Текущий runtime-лог: `research/outputs/kernel-net-cost.txt` — `ядро: 6.18.60`, `landlock ABI: 7`. Это подтверждает доступность LSM/ABI, но **не** применение ruleset.
- Старый комментарий в `core-rs/src/sandbox.rs` («то, чего Landlock ABI 7 не умеет») без оговорки вводит в заблуждение. Файлы `core-rs/src/main.rs` и `core-rs/src/sandbox.rs` в этот момент содержат незакоммиченные изменения T-348 (другой owner), поэтому я их не трогал и не staged. Явная граница добавлена рядом с модулем в `core-rs/src/lib.rs` и в NOT-CLAIMED.

## Почему не реализовывали ruleset в этом срезе

1. Landlock не закрывает UDP (ABI 7); сетевую дыру всё равно закрывает seccomp. Для path-границы нужен отдельный дизайн прав/allowlist и **гостевые** негативные контроли; в текущем S-срезе их нет, а активировать новый LSM-слой в рабочем процессе без prereg/owner approval — новые полномочия.
2. `landlock_create_ruleset`/`add_rule`/`restrict_self` — необратимое ужесточение для процесса; хостовый Windows-прогон невозможен, нужен Linux/гость. Безопасный минимальный корректный результат — не выдавать ABI-пробу за enforcement.
3. Существующая фактическая граница (`openat2` + seccomp-BPF) остаётся; этим срезом она не ослаблена и не расширена.

## Изменения

- `NOT-CLAIMED.md`: новая запись **NC-030** — Landlock в core-rs НЕ применяется; `landlock_create_ruleset(NULL, 0, VERSION_FLAG)` — только ABI-проба; нет `landlock_add_rule`/`landlock_restrict_self`/`LANDLOCK_RULE_*`; фактическая граница — `openat2` + RESOLVE_* и seccomp-BPF socket filter (+ `PR_SET_NO_NEW_PRIVS`); Landlock LSM включён в ядре (ABI 7), но процесс его не активирует; `net.py`/NC-018 — отдельный Python-барьер, не core-rs Landlock. Явно сказано, что это не утверждение о полноте seccomp/путей и не K9.
- `core-rs/src/lib.rs`: комментарий прямо перед `pub mod sandbox` — ABI probe only, no ruleset, no `add_rule`/`restrict_self`; enforcement = openat2 + seccomp-BPF, not Landlock.
- `core-rs/tests/t349_landlock_boundary.rs`: 3 статических теста: (1) main/sandbox/lib действительно probe-only и NE имеют application tokens, есть seccomp/openat2-слой и lib comment; (2) **negative control** — подложенные `landlock_restrict_self`/`landlock_add_rule` ловятся; комментарий с этими словами — нет; (3) NC-030 содержит границу и фактические слои.
- `core-rs/src/loopmod.rs`: обновлён независимый golden теста `t262_read_digest_scope_not_claimed_golden` под новый NOT-CLAIMED: 44→45 строк, новый полный sha16 `aee6d6ddca96bcbe` (LF blob; на Windows checkout с CRLF локальный raw hash отличался — golden должен быть LF/CI-каноном), `shown_range` (`from43` теперь `[43,45]`); это необходимо, потому что golden жёстко пинит байты NOT-CLAIMED и без обновления падал после законного NC-030.
- `docs/AUDIT-TRIAGE-20261218.md`: к F-AUD-2 добавлена короткая строка о результате T-349 (repeat confirmed, NC-030, comment, test, lead review pending); исходный факт не переписан.

## Тесты / гейты

- `wsl cargo test --release --test t349_landlock_boundary` → **3 passed; 0 failed**.
- `python bin/rust_tests.py` (полный `core-rs` release suite в WSL) → **272 passed; 0 failed** (включая новые 3; счёт включает незакоммиченные тесты T-348 в общем рабочем дереве; наш срез их не staged). До обновления golden было 258 passed + 1 failed (t262 из-за изменившегося NOT-CLAIMED); после refresh — 272/0.
- `python bin/gate_docs.py` → 0 проблем; `python bin/pointers.py --check` → 0 проблем.

## CI pin-fix addendum (19.12.2026)

- После T-349 CI 50397840579 был красный из-за двух классов: (1) Rust `t262` golden ожидал LF-канонический NOT-CLAIMED (наш первый sha16 был снят с Windows CRLF), (2) `core-rs/src/loopmod.rs` изменил golden-строку → его checkout CRLF/blob LF и seals R19/T157/W18/T-157 docs нужно согласовать.
- Исправлено: NOT-CLAIMED нормализован в LF (18043 B, sha256 `aee6d6ddca96bcbe…`), golden `t262` теперь `aee6d6ddca96bcbe`; loopmod checkout CRLF **304939 B / 5646 CRLF**, sha256 `e189bed61ea4b5080b2fcf7fb92c775169699ea027e7f2a57974733e4bf11028`; LF blob **299293 B**, sha256 `6c490b7b34aa1ea3bfcebc5237c7c3ffe6a1aa04fe3e492c29b6733fbdf2a35a`.
- Согласованы пины: `core-rs/src/loopmod.rs` golden, `tests/t157_big_task_cases.py`, `tests/test_w18_clean_clone.py`, `docs/BIG-TASKS-T157.md`; обновлены и пере-запечатаны carrier `lab/prereg/OPT-024-STRICT-COUNT-R1-BASELINE.json` (+sidecar) и `lab/prereg/W03-REVIEW3-SUCCESSOR-BASELINE-R19.json` (+sidecar) с новым loopmod/новыми hash carrier/sidecar; старые R1..R18 не менялись. Тесты не ослаблялись — только точные значения/ссылки.
- Проверки после фикса: `t157_big_task_cases.py` **8/8**; `test_w03_lifecycle_review3.py` **9/9**; `rust_tests.py` **272 passed / 0 failed** (включая t262); W18 первые 3 пина зелёные; W18 полный clean-clone ожидает чистый CI checkout (в рабочем дереве — T-347 WIP). Дополнительно обновлён T-263 projection (строгая проекция количества строк NOT-CLAIMED: 44→45 и последняя строка NC-030); синтетические 7/7 проверок зелёные; локальная проверка старых C:\111\herness-lab resultados вне CI всё ещё видит сохранённый ответ 44 — это исторический внешний артефакт, не репозиторный тест.
- Evidence: `lab/tasks/T-349-evidence/boundary-probe.txt` (source scan + negative control), `boundary-probe.json`, `runtime-evidence.txt`, `rust-tests.txt`, `landlock_boundary_probe.py`.

## Граница / NOT CLAIMED

- Не заявляем, что Landlock применён, что песочница путей/сети полная или что это K9. ABI 7 доступен ядром, но ruleset не создавался и не применялся.
- Не заявляем, что seccomp-фильтр закрывает все семейства/типы (F-AUD-1/T-348 — отдельная задача; в нашем срезе не менялся).
- Live-активация/гостевой прогон Landlock не выполнялись; active процесс/данные/ключи не затронуты.

**Commits:** см. сообщение lead (herness commit после stage; UI-репо не менялось).
