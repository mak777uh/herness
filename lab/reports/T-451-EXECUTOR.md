# T-451 — P1 web_search Q5/Q7: robust content extraction (executor-research)

Дата: 2026-12-19. Verdict: **PASS** — pure helper `core/web_content_extract.py` реализован и покрыт детерминированными fixture-тестами; сеть/PDF-парсеры/архивы не используются.

## Сделано
- **extract(raw, content_type, max_bytes=2MiB, max_chars=200k, charset=None) -> ExtractedText | ExtractionRefusal** (typed code/message/stage).
- **Charsets**: приоритет header/аргумент → `<meta charset>` → utf-8 → явный cp1251-fallback для необъявленного русского текста; unknown charset → warning `unknown-charset:<x>` и fallback; aliases windows-1251/cp1251, windows-1252/cp1252/latin1/iso-8859-1, utf8, koi8-r; ошибки декодирования → replace + warning.
- **HTML**: title и `<link rel=canonical>` извлекаются; комментарии, script/style/noscript/template/svg/iframe/object/head/nav/footer/aside блоки удаляются, block-tags → пробел, теги удаляются, сущности html.unescape, `<`/`>` → `‹`/`›` (markup не эмитится, encoded `<script>` остаётся нейтрализованным текстом), NUL/control чистятся, whitespace схлопывается.
- **Text/plain**: html.unescape + control/null cleanup + whitespace, без HTML-стадии.
- **Typed refusal**: `too-large` (>max_bytes), `unsupported-binary` (PDF `%PDF-`, gzip/zip/tar/7z/rar magic или MIME, PNG/JPEG/GIF, image/audio/video, NUL-байты в head HTML), `unsupported-content` (прочие не-text/* MIME вроде application/json), `empty-body`, `bad-input`. Никогда не возвращает частичный бинарный текст.
- **Caps**: max_bytes (вход) и max_chars (вход → `truncated` + `chars_out`), `bytes_in`.

## Evidence

| # | Команда/артефакт | rc | Результат |
|---|---|---|---|
| 1 | `python tests/test_t451_web_content_extract.py` → `lab/tasks/T-451-evidence/unittest-t451.log` | 0 | **16/16 OK**: basic HTML title/canonical/text; script/style/iframe/object/svg/template/noscript/footer removal; meta cp1251; header charset wins; utf-8/cp1252; undeclared cp1251 fallback; unknown charset warning; malicious markup/entities neutralized (no markup emitted, onerror attr не эмитится, encoded script — текстовые `‹›`); plain text; max_chars truncated flag; max_bytes refusal; PDF/gzip/zip/PNG/GIF/octet/json typed refusals; NUL-head refusal; JSON dict shapes |
| 2 | sample → `sample-extract.json` | — | cp1251 HTML извлечён с title, canonical_url, чистым русским текстом (без script/nav); PDF/gzip → typed error `unsupported-binary` |

sha256 — `lab/tasks/T-451-evidence/summary.json`.

## Честный ход
- Первый прогон: 15/16 — `unknown-charset` warning не срабатывал когда charset объявлен в заголовке (объявление затиралось `_charset_from`); исправлено: объявленный header/аргумент проверяется до fallback → warning `unknown-charset:x-bogus-999` выдаётся. Тест не ослаблен.

## Границы
- Pure in-memory helper; НЕ подключён к `herness_search/wsr0.py`/`web_search_r0.py` (интеграция — отдельный срез); без network, без OCR/PDF/архив-парсинга (сознательно typed refusal), без JS-рендеринга.
- Удаление nav/footer/aside — эвристика по тегам; кривой HTML без закрывающих тегов может протечь текст (санитайзер всё равно нейтрализует `<`/`>`), это не полноценный HTML5-парсер.
- cp1251-fallback — эвристика для русскоязычных страниц; для других кодировок без объявления возможны replacement-символы + warning.
