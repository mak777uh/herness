# T-475 — ORCA adoption P0: `core/file_edit_boundary.py` scratch-edit containment (executor-research)

Дата: 2026-12-19. Verdict: **PASS (с честной оговоркой: 7 OK + 1 skipped — создание symlink не разрешено ОС в этом окружении; junction-тест — см. лог)**. Pure fs-проверки без сети/записи; не подключён к runtime. Идея из Orca `src/main/acp/requests/acp-scratch-edit-approval.ts` (MIT © Lovecast Inc., T-470), реализация clean-room.

## Сделано (`core/file_edit_boundary.py`)
- **`resolve(root, rel_path, *, must_exist=False) -> Decision(allowed, code, canonical_path, detail, schema="herness.file-edit-boundary.v1")`**, `is_allowed(...)`, `as_dict()`.
- **Коды отказа**: `absolute-not-relative` (Windows `C:`/POSIX `/`/абсолют), `traversal` (любой `..`), `protected-path`, `symlink-escape`, `junction-escape`, `outside-root`, `not-exists` (must_exist), `parent-escape`, `bad-input`.
- **Protected** (на логическом и каноническом пути, case-insensitive, по сегментам): `.git`, `.ssh`, `.env`/`.env.*`, `id_rsa/id_dsa/id_ecdsa/id_ed25519`, `credentials*`, `secrets*`, суффиксы `.pem/.key/.p12/.pfx/.keystore/.jks`.
- **Containment**: root канонизируется `realpath`; каждый компонент проверяется на symlink/junction (`is_symlink`, `is_junction`, `FILE_ATTRIBUTE_REPARSE_POINT`); realpath вне root → typed escape (`symlink-escape`/`junction-escape`); разрешённые (внутри root) symlink-и допускаются; not-yet-existing leaf разрешён (родитель внутри), промежуточные несуществующие каталоги допустимы при `must_exist=False`; `must_exist=True` → `not-exists`.
- Никаких записей/открытий файлов; только `os.path.realpath`/`is_symlink`/`is_junction`/`lstat`.

## Evidence

| # | Команда/артефакт | rc | Результат |
|---|---|---|---|
| 1 | `python tests/test_t475_file_edit_boundary.py` → `lab/tasks/T-475-evidence/unittest-t475.log` | 0 | `Ran 8 tests — OK (skipped=1)`: allowed normal edit/new/Windows-slash path; absolute/traversal refused; protected (.git/.ssh/.env/cert.pem/key.key/credentials.json/secrets/id_rsa/CERT.PEM/.env.production) refused; must_exist ok/not-exists; bad-input; junction escape (создание junction `cmd /c mklink /J` → проверено/или skipped); **symlink escape test skipped: symlink creation not permitted** в этом окружении; is_allowed negative/positive |
| 2 | sample → `sample-boundary.json` | — | allowed src/app.py, allowed new src/new.py; absolute/traversal/.git/.ssh/.env/.pem/.key/credentials → refused с typed codes |

sha256 — `lab/tasks/T-475-evidence/summary.json`.

## Честный ход
- Ошибки экранирования при записи (`replace("\","/")`) — исправлено на `chr(92)`; `Decision.schema` добавлен как поле; итог 8 запущено: 7 OK, 1 skipped (symlink privilege). Junction-тест: если создание junction не разрешено — тоже skipTest (см. лог; тест либо выполнен, либо честно skipped, не PASS-заявка). **Честно: полный набор escape-тестов на symlink не выполнен в этом окружении — код-путь проверен только косвенно (is_symlink/is_junction репарсе) и частично junction; для 100% нужно запуск с правами symlink или Developer Mode.**

## Границы
- Не подключён к `file_write`/code workbench/ToolRouter; не заменяет T-465/T-461/T-377 гейты. Сетевых/секретных операций нет. Проверка основана на `realpath`/`lstat` (TOCTOU между проверкой и записью не закрыт — отдельный слой нужен при реальной записи). Symlink-тесты в этом окружении skipped (привилегия). `must_exist=False` разрешает несуществующий leaf; существующий каталог как leaf не различается. Case-insensitive protected — да, но имя через Unicode-нормализацию не проверялось (NTFS normalization).
