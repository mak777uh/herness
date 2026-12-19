# T-459 — P1 web_search Q14: provenance record + verification (executor-research)

Дата: 2026-12-19. Verdict: **PASS** — pure `core/web_provenance.py`: `ProvenanceRecord` (schema `herness.web-provenance.v1`) с self_digest, `record_fetch`, append-only JSONL writer/reader, `verify()` (sha256/size/quote-normalized), `verify_record_integrity()`; детерминированные temp-тесты 10/10 OK; без сети.

## Сделано (`core/web_provenance.py`)
- **`ProvenanceRecord`**: url, final_url, fetched_at, sha256 (raw bytes), size, peer, redirect_chain, query_hash (sha256 нормализованного lower/whitespace query), engine, raw_path (локальная ссылка без содержимого), `self_digest` = sha256 канонического JSON всех полей; `.as_dict()/from_dict()` с проверкой schema/size.
- **`record_fetch(url, final_url, fetched_at, raw, peer=…, redirect_chain=…, query=…, engine=…, raw_path=…)`** — без I/O; формы `compute_self_digest()`; raw-содержимое в записи НЕ хранится (только дайджест/размер).
- **Append-only JSONL**: `append_record(path, rec)` отказывает `ProvenanceError` при несовпадении self_digest (без создания файла); `read_records(path)` → список или typed `ProvenanceError` на битой строке; отсутствующий файл → [].
- **`verify(record, raw_bytes, quote=None)` → `VerificationResult(ok, mismatches, detail)`**: проверяет integrity (self-digest), `size-mismatch`, `sha256-mismatch`; для quote — `quote-empty` на пустую строку, `quote-not-found`, нормализация: html.unescape, удаление `<`/`>`-разметки (как пробел), collapse whitespace, casefold/lower. `check_integrity=False` — только байты/цитата. `verify_record_integrity` → `self-digest-mismatch`, `bad-sha256-format`, `bad-size`, `missing-self-digest`, `missing-fetched-at`.
- **Tamper-detection**: изменение любого поля записи (peer/engine/url/final_url/fetched_at/redirect_chain/query_hash/sha/size) → `self-digest-mismatch`; подмена/обрезка/дописывание байтов → `sha256-mismatch` и/или `size-mismatch`; цитата из подменённого контента не проходит.

## Evidence

| # | Команда/артефакт | rc | Результат |
|---|---|---|---|
| 1 | `python tests/test_t459_web_provenance.py` → `lab/tasks/T-459-evidence/unittest-t459.log` | 0 | **10/10 OK**: record+verify ok; quote normalized whitespace/entities/case; empty quote; tampered raw bytes (same-length edit, truncation, append); tampered record fields все → self-digest-mismatch; missing self_digest; JSONL append-only/roundtrip/broken-line typed error/absent file; refuse append tampered; query_hash & schema validation; raw content not stored |
| 2 | sample → `sample-verify.json`, `sample-provenance.jsonl` | — | verify ok=true; tampered → `["sha256-mismatch"]`?/размер + sha; JSONL 1 line |

sha256 — `lab/tasks/T-459-evidence/summary.json`.

## Честный ход
- Первый прогон 10/10 без итераций правок (после предварительной сверки ожиданий). Пример `sample-verify.json` показывает реальные значения mismatches.

## Границы / что НЕ доказано
- `self_digest` — самозаверенная проверка (не HMAC/подпись ключом): злоумышленник, переписавший поле, может пересчитать digest вручную; детекция ловит случайную/неаккуратную правку, не активного фальсификатора с записью. Для криптостойкости нужен host-anchor/подпись (T-309/HSJ3/хост-ключ) — вне scope.
- Разметка `<`→пробел при нормализации цитаты: цитата, содержащая текст тега (например `<b>`), не будет найдена по буквам — намеренно (контент страницы как текст); HTML-сущности декодируются.
- `verify` сравнивает байты только с sha256/size записи; подлинность происхождения байтов (TLS peer, redirect chain) — поля записи, проверяются только целостностью self_digest, не криптографически.
- Pure helper, НЕ подключён к `wsr0/Broker/web_search_r0`; сети/LLM нет.
