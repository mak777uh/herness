# KERNEL-SWAP — переносимость стен на seL4-native (генерируется прибором)

Файл генерируется: `python3 bin/kernel_profile_probe.py --docs`.
Ручная правка красит `--check` (дрейф RED). Профиль `lab/kernel_profile.json` —
данные среза №80; обновляется в том же срезе, что и алфавит/стены.

## Формулировка заменяемости (уточнение четвёртого аудита 08.12, P-K3)

Ядро заменяемо В КЛАССЕ ядер, сохраняющих объявленный профиль интерфейса
(`lab/kernel_profile.json`); вне класса замена требует нового доказательства
совместимости (№74), не сборки. Заменяемость = существование доказательства
совместимости, не «можно вынуть и заменить».

## Граница (честная)

- профиль извлечён из СУЩЕСТВУЮЩИХ артефактов (код core-rs + конфиги ядра +
  bin/kernel_audit.py), БЕЗ загрузки VM; соответствие ЖИВОГО гостя профилю —
  допущение A-0002 реестра E-0153, этот срез его НЕ закрывает;
- ступень «ядро» = assumed (A-0004): вывод ядра не заявляется;
- вердикты матрицы — авторское решение по дайджесту B19
  (docs/PLAN-KERNEL-PROFILE-2026-12-08.md): seL4-native без
  POSIX/openat2/Landlock/seccomp; binary verification seL4 — Armv7-32 и
  RISC-V-64, БЕЗ x86; механизм без вердикта = RED (проверяет прибор);
- N/A не PASS: нет исходников/конфигов — rc=2 «N/A, не зелёный» с причиной.

## Матрица переносимости: механизм → seL4-native / Linux-гость / чем заменяется

| механизм | seL4-native | Linux-гость | чем заменяется |
|---|---|---|---|
| openat2 + RESOLVE_-контур пути (admit.rs/head.rs) | нет | да | капабилити-модель seL4 — другой механизм, вне класса профиля; перенос правил требует нового доказательства (№74), не сборки |
| Landlock (landlock_create_ruleset, ABI-проба main.rs) | нет | да | capability-правила seL4; семантика правил Landlock автоматически не переносится |
| seccomp-BPF (фильтр socket AF_INET/AF_INET6 DGRAM/RAW) | нет | да | в seL4 нет syscall-интерфейса — фильтровать нечего; изоляция ячеек вместо фильтра |
| namespaces: CLONE_NEWNS, CLONE_NEWUSER (unshare) | нет | да | адресные пространства seL4 (VAS/ASID) — другая модель |
| cgroups (лимиты памяти и CPU) | нет | да | бюджеты SchedulingContext/VCPU seL4 — другой интерфейс |
| POSIX-файловый интерфейс (open/write/fstat/uname) | нет | да | капабилити-IPC seL4; userland переписывается |
| очередь готовности: epoll/eventfd/pipe/memfd_create | нет | да | асинхронный IPC seL4 |
| initramfs-цикл: mount/umount/umount2/sync | нет | да | загрузка образа ячейки ядром seL4 — другая механика |
| энтропия getrandom (GRND_NONBLOCK) | нет | да | платформенный источник энтропии через драйвер seL4 |
| prctl: NO_NEW_PRIVS + SECCOMP | нет | да | в seL4 нет UNIX-привилегированной модели — другое понятие прав |
| часы CLOCK_MONOTONIC (clock_gettime) | нет | да | таймер-драйвер seL4 + пользовательский сервис часов |
| аппаратные стены: SMEP/SMAP/IBT/retpoline/PTI/CPU-митигации | да | да | не требуется: аппаратура x86, seL4 опирается на те же механизмы |
| KASLR (RANDOMIZE_BASE) | нет | да | seL4 — фиксированная карта памяти: изоляция доказательством, не скрытием адресов |
| обнуление памяти INIT_ON_ALLOC/INIT_ON_FREE | нет | да | модель памяти seL4 (Retype/Untype) с доказанным отсутствием утечек между ячейками — proof вместо обнуления |
| MODULES=n (нет загружаемых модулей ядра) | да | да | не требуется: ядро seL4 — фиксированный образ, модулей тоже нет |

13 из 15 стен непереносимы нативно: путь seL4-native означает переписывание userland и потерю стен, проверяемых уровнями B/C;
путь B (seL4/Muen как гипервизор ПОД Linux-гостем) — отложенный лейн
(lab/deferred.jsonl), внутри комнаты остаётся наш Linux с объявленным
профилем.

## Профиль (кратко)

- syscall-алфавит: 20 имён, 38 вызова file:line (lab/kernel_profile.json);
- флаги openat2: RESOLVE_BENEATH, RESOLVE_NO_MAGICLINKS, RESOLVE_NO_SYMLINKS, RESOLVE_NO_XDEV;
- namespaces: CLONE_NEWNS, CLONE_NEWUSER; сокет-фильтр seccomp-BPF (sandbox.rs: allowlist
  AF_UNIX любой тип; AF_INET/AF_INET6 только SOCK_STREAM; иначе EACCES);
- стены: 29 (kernel_audit.py WALLS; эталонный конфиг
  config-6.18.60-hardened2; MODULES, PAGE_TABLE_ISOLATION, SECURITY_PERF_EVENTS_RESTRICT, X86_SMAP, X86_SMEP — не применимы по NOT_OPTIONS);
- модули: MODULES отсутствует в конфигах (= n) — поверхность не растит.
