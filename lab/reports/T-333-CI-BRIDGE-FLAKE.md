# T-333 — CI-флейк test_bridge: ENOTCONN в shutdown(SHUT_WR), тестовый harness

**Когда:** 2026-12-18 ~05:45–05:55 MSK. **Статус:** PASS локально; CI после фикса — см. ниже.

## Факт

- CI run 50210743147, head e822f12b (T-332 docs), attempt 1: job «негативные тесты инструмента» упал в `tests/test_bridge.py`:
  `OSError: [Errno 107] Transport endpoint is not connected` в `exchange()` на `connection.sock.shutdown(socket.SHUT_WR)` (line 82), вызов из admin 404 теста (line 134).
- Попытка 2 (rerun того же run) — **success**. Значит, это гонка/флейк, не функциональный регресс и не связано с T-332.
- Локально test_bridge 11/11 ok и до, и после.

## Причина и фикс

`exchange()` отправляет запрос с `Connection: close` и сразу вызывает `shutdown(SHUT_WR)`; сервер может уже закрыть сокет до клиентского FIN, тогда shutdown бросает ENOTCONN. Тестовый harness должен это допускать: `if connection.sock is not None: try shutdown ... except OSError: pass`. Это не меняет поведение bridge и проверяемые ожидания; только устойчивость тестового клиента.

- Изменён `tests/test_bridge.py` (1 файл, без runtime/политики/прав).
- `python -m py_compile tests/test_bridge.py` → rc 0.
- `python tests/test_bridge.py` → **11/11 ok, провалов 0**.

## Ограничение

Флейк воспроизводился только на CI (OSError 107); локальный прогон его не воспроизводит. Защита написана как допуск уже закрытого сокета, не как подавление ожидаемых ошибок запроса: getresponse()/assert'ы остаются.

## CI

См. финальный коммит T-333 и GitHub Actions. QF-hold/T-318 blocked без изменений; новых полномочий/сети нет.
