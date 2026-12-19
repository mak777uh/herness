# T-482 — ORCA adoption follow-up to T-475: `core/process_containment.py` TOCTOU-aware contained open (executor-research)

Дата: 2026-12-19. Verdict: **PASS с оговоркой**: 10 тестов запущено, **9 OK + 1 skipped** (создание symlink не разрешено ОС в этом окружении; junction-тест выполнен). Pure fs, без сети/реального runtime. Идея Orca `acp-scratch-edit-approval.ts` (T-470) + follow-up к T-475.

## Сделано (`core/process_containment.py`, schema `herness.process-containment.v1`)
- **`safe_open_under_root(root, rel, mode='rb', *, flags=0, must_exist=True, create=False, deny_hardlinks=True, max_file_bytes=None) -> ContainedFile(fd, path, mode, stat)`** (контекстный менеджер, `close()`; вызывающий обязан закрыть).
- **Проверки**: root → realpath; rel только относительный (absolute-not-relative); никаких `..` (traversal); protected на логическом и каноническом пути (`.git`, `.ssh`, `.env*`, `credentials*`, `secrets*`, `*.pem/*.key/*.p12/*.pfx/*.keystore/*.jks/*.ppk`, id_rsa/id_ed25519…); **каждый существующий компонент lstat**: symlink → `symlink-refused`, junction/reparse (FILE_ATTRIBUTE_REPARSE_POINT / os.path.isjunction) → `junction-refused`; вне root → `outside-root`; pre-lstat существования (`not-exists`), родитель-каталог для нового файла.
- **Open flags**: `rb` O_RDONLY, `xb` O_WRONLY|O_CREAT|O_EXCL, `wb` O_TRUNC, `ab` O_APPEND, `r+b` O_RDWR; +O_NOFOLLOW/O_CLOEXEC/O_BINARY где есть; `create=True` → O_CREAT|O_EXCL (только write/x mode); неподдерживаемый mode → `unsupported-mode`.
- **TOCTOU**: после open `os.fstat(fd)` сверяется с pre-open `lstat` по `(st_dev, st_ino)`; несовпадение → `toctou-mismatch` и fd закрывается (тест: подмена пути между проверкой и open через монкипатч `os.open` → ошибка; нормальный файл читается). Дубликат существующего при `xb` → `already-exists`.
- **Hard links**: nlink>1 → `hardlink-refused` (и write, и read при deny_hardlinks=True); предел размера → `too-large`.
- **`read_contained_text(root, rel, max_bytes=1_000_000)`**, **`write_contained_text(root, rel, text, create=True)`** (create → `xb` без clobber-race; existing → `wb`).
- Все ошибки — `ContainmentError(OSError)` с `.code`/`.message`/`.as_dict()`.

## Evidence

| # | Команда/артефакт | rc | Результат |
|---|---|---|---|
| 1 | `python tests/test_t482_process_containment.py` → `lab/tasks/T-482-evidence/unittest-t482.log` | 0 | **10 ran, 9 OK, 1 skipped**: read+context close fd=-1; read_contained_text max_bytes (ок / too-large); absolute/traversal/protected refused typed; missing not-exists; create=True parent missing → not-exists; xb new file created; xb existing → already-exists; create on read → unsupported-mode; write/read text (ASCII/кириллица) + create xb existing refused + protected target refused; unsupported modes; bad input (empty, no root, dir); **symlink component → symlink-refused test skipped (symlink creation not permitted)**; **junction component → junction-refused test ok (mklink /J)**, hardlink refused test ok/skip; **TOCTOU swapped open → toctou-mismatch**; rb does not modify, ab append works |
| 2 | sample → `sample-containment.json` | — | read ok path/bytes; traversal/protected/missing → typed codes |

sha256 — `lab/tasks/T-482-evidence/summary.json`.

## Честный ход
- Первые прогоны: `safe_open_under_root` строковое экранирование/флаги create; тест `test_readonly_write_denied_and_append` ожидал ошибку для rb — ошибочное ожидание (rb легально открывает файл), заменён на проверку «rb не меняет файл + ab дописывает». Symlink-тест skipped (права ОС), junction/hardlink выполнены. Итог 9 OK + 1 skip.

## Границы
- Pure fs helper, **не подключён** к runtime/file_write/ToolRouter; `O_NOFOLLOW` на Windows отсутствует для os.open (защита на lstat+fstat dev/ino); hardlink внутри root на файл внутри root не отличим от обычного (nlink>1 → отказ консервативно); чтение/запись sink-ом не управляется (os.read/os.write по fd — вызывающий); symlink-тест в этом окружении skipped; TOCTOU между fstat и последующим read/write вызывающим не закрыт (для полной защиты нужен fd-only I/O — он и используется: read/write идут по fd); Unicode-нормализация/8.3 имена Windows не проверялись; сеть/секреты не использовались.
