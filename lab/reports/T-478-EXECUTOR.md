# T-478 — ORCA adoption P2: `core/telemetry_opt_in.py` local-only zero-PII opt-in counters (executor-research)

Дата: 2026-12-19. Verdict: **PASS** — pure in-memory счётчики, **9/9** тестов; no network/disk/PostHog; не подключён к runtime.

## Сделано (`core/telemetry_opt_in.py`, schema `herness.telemetry-opt-in.v1`)
- **Disabled by default**: `is_enabled(env)` → `True` только при `HERNESS_TELEMETRY == "1"` (точно; `true/yes/0/пусто/2/" 1"` → False). `TelemetryCounters(enabled=None, env=..., allowed_events=..., max_distinct=200)`; `enabled` явно переопределяет.
- **Zero-PII и no properties**: событие хранится только как **имя из allowlist** с integer counter; значения properties **никогда не хранятся** (нет URL/args/prompt/сообщений/user id). Чувствительные ключи (email, token, password, secret, key, url, uri, path, file, query, args, prompt, message, text, body, user, name, ip, cookie, header, phone, auth, credential…) → ключ имени (только имя, max 60, не значение) в `dropped_sensitive_key_names`; счётчик инкрементируется без значений.
- **Allowlist событий**: `ALWAYS_ALLOWED_EVENTS` = session.start/end, task.claimed/completed/failed, tool.call/error, refusal, hook.denied/error, provider.retry/error, scratch.edit.denied, cache.hit/miss + `allowed_events` конфигурации; имя по regex `^[a-z][a-z0-9_.-]{1,63}$`; неизвестные/мусорные/слишком длинные → `ignored_events`, не хранятся; `max_distinct`-кап.
- **`record(event, properties=None, *, count=1) -> bool`** (True если учтено): при disabled ничего не пишет (records_ignored_disabled++), count только int>0 (bool/float/str/0/-1 → False), properties должен быть Mapping; `snapshot()` → schema, enabled, counters (sorted), ignored_events, records_ignored_disabled, dropped_sensitive_key_names, allowed_events; `reset()`. Thread-safe (`threading.Lock`).
- **Никакого PostHog/SDK/сети**: модуль не импортирует posthog и не содержит ссылок на него (тест проверяет исходник и отсутствие prompt-текста в snapshot). Только stdlib (os, re, threading, typing).

## Evidence

| # | Команда/артефакт | rc | Результат |
|---|---|---|---|
| 1 | `python tests/test_t478_telemetry_opt_in.py` → `lab/tasks/T-478-evidence/unittest-t478.log` | 0 | **9/9 OK**: disabled by default (record False, counters {}, records_ignored_disabled 1); opt-in exact env only (1 True; 0/true/yes/""/2/" 1" False); allowlist unknown/bad events ignored; properties values never stored, sensitive keys dropped by NAME only, benign key not dropped; count increment/invalid (0,-1,"x",None,1.5, non-mapping); thread-safety 10×100 → 1000; max_distinct cap; sanitize_event_name/reset; no PostHog import |
| 2 | sample → `sample-telemetry.json` | — | default disabled counters {}; opt-in tool.call=2 (email/url/token values absent, dropped key names only), unknown.event ignored |

sha256 — `lab/tasks/T-478-evidence/summary.json`.

## Честный ход
- Первый прогон 8/9: `count=1.5` приводился `int()` → 1; исправлено: только `int` (не bool), float/str/String rejected; тест не ослаблен.

## Границы
- Pure in-memory, **не подключён** к runtime; ничего не экспортируется и не отправляется (дизайн полностью local-only; внедрение opt-in счётчиков в код — отдельная задача при желании владельца). Не является аналитикой/телеметрией в смысле отправки: только локальные счётчики. `dropped_sensitive_key_names` содержит имена ключей (например "name"/"path") — это метаданные об отбрасывании, не значения; ключи с латинскими именами из regex. События, добавленные в кастомный allowlist, не проходят дополнительную семантическую проверку; счётчик не персистентный (reset при рестарте); сеть/Диск/PostHog не используются.
