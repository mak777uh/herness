# T-458 — P1 web_search Q13: privacy scrubbing helper (executor-research)

Дата: 2026-12-19. Verdict: **PASS** — pure `core/web_privacy.py` (`scrub_query` → `ScrubbedQuery(text, redactions, flags)`), детерминированные ru/en тесты 10/10 OK; без сети.

## Сделано (`core/web_privacy.py`)
- **`ScrubbedQuery(text, redactions, flags, schema=herness.web-privacy.v1)`**: `redactions` = список `{kind, placeholder, start, end}` (смещения в оригинале), `flags` = отсортированные kind'ы; `as_dict()`.
- **Скрываемые классы** (порядок: секреты → email → пути → телефоны → IPv6 → IPv4 → приватные хосты → labelled hex/b64 → имена файлов):
  - токены: `sk-…` (пр./live/test) → `<SECRET:sk>`, `gh[pousr]_…` → `<SECRET:ghp>`, `AKIA…` → `<SECRET:aws>`, `xox[baprs]-…` → `<SECRET:slack>`, JWT `eyJ….….…` → `<SECRET:jwt>`;
  - email (латиница) → `<EMAIL>`; телефоны `+7 999 123-45-67`/`+44 20 7946 0958` → `<PHONE>` (intl 10-15 цифр), `8 (495) 123-45-67` → `<PHONE>` (ru);
  - пути: `C:\Users\…` → `<LOCAL_PATH>`, `/home/…`, `/Users/…`, `/root/…`, `/var/…`, `/etc/…`, `/tmp/…`, `/opt/…`, `/mnt/…`, `/srv/…`, `/private/…`, `/secret/…` → `<LOCAL_PATH>`;
  - приватные адреса/хосты: private/loopback/link-local/reserved/multicast/unspecified IPv4 (`192.168.1.10`, `10.0.0.1`, `127.0.0.1`…) → `<PRIVATE_IP>`; валидные IPv6 (`fe80::1`, `::1`, `2001:db8::1`…) → `<PRIVATE_IP>`; `intranet.corp.local`, `printer.lan`, `x.internal`, `localhost` → `<PRIVATE_HOST>`; публичные домены/URL/публичные IP и version-like `1.2.3.4` не трогаются;
  - labelled только: `token|secret|key|password|pwd|пасс(ворд)?|пароль|ключ|токен` + `[:=]` + 16+ hex → `<SECRET:hex>`, 20+ base64 → `<SECRET:b64>` (нелейблированные хэши/hex сохраняются);
  - имена файлов с расширением (pdf/docx/xlsx/…/zip/…) → `<FILE_NAME>`.
- **Benign сохраняется**: обычные ru/en запросы, годы, цены (`1500 рублей`), версии `3.13`, время `12:30:45`, математика `3 + 4 = 7`, публичные домены/urls (`site:example.com`, `docs.python.org`), слово `local` в обычном тексте — без изменений, `flags=[]`, `redactions=[]`.
- Пересечения интервалов: earliest start, при равенстве — длинный матч; пустые/None — пустой результат.

## Evidence

| # | Команда/артефакт | rc | Результат |
|---|---|---|---|
| 1 | `python tests/test_t458_web_privacy.py` → `lab/tasks/T-458-evidence/unittest-t458.log` | 0 | **10/10 OK**: email ru/en; телефоны ru/intl и benign числа/версии/время; Windows/Unix пути; все токены (sk/ghp/AWS/slack/jwt/hex/b64); generic hex только с меткой, нелейблированный sha256 не тронут; приватные IPv4/IPv6/хосты и публичные benign (site:, docs, google URL, слово local); filenames; benign ru/en preserved; empty/None/multi-order; детерминизм+dict |
| 2 | sample → `sample-scrub.json` | — | примеры: email+phone → `<EMAIL>`/`<PHONE>`, русский pdf → `<FILE_NAME>`, путь → `<LOCAL_PATH>`, token=hex → `<SECRET:hex>`, private IP+host → `<PRIVATE_IP>`/`<PRIVATE_HOST>`, benign ru/en без флагов |

sha256 — `lab/tasks/T-458-evidence/summary.json`.

## Честный ход
- Первый прогон: SyntaxError в регексирах `windows_path` (лишний), затем 4/10: кириллические метки (`пароль=…`) не матчились (добавлен `пароль` в список), `8 (495) …` не ловился (переписан regex), IPv6-детектор не находил `fe80::1` (переведён на кандидаты + `ipaddress.IPv6Address`); `file_name` требовал action-слово — упрощено до расширений; over-redaction: version-like `1.2.3.4` и слово `local` ловились как IP/хост → IPv4 только приватные, private_host требует dot-suffix у local-слов/lan или `localhost`. Тесты не ослаблялись, покрытие сохранено (10).

## Границы
- Pure in-memory helper, НЕ подключён к `wsr0/Broker/web_search_r0` (интеграция — отдельный срез); без network/LLM.
- Регекс-эвристики (не ML-PII): возможны false negatives (другие форматы телефонов/имён/паспортов/карт, нелатинские email, произвольные приватные имена без local/lan суффикса), и false positives на прозоподобных токенах; имена файлов скрываются всегда при известном расширении (может быть избыточно для запросов «pdf format» — но там нет имени с расширением); фраза «приватные имена» реализована частично: скрываются имена файлов и токены, но не произвольные ФИО/логины без email/пути/метки — честно отмечено.
