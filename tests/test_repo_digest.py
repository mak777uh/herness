"""T-040: repo_digest — канон хэширования baseline_sha256 (T-039 recon).

Контроли:
(a) CRLF-файл нормализуется — digest совпадает с LF-версией тех же байт;
(b) CRLF_PINNED не нормализуется — digest = sha256 сырых CRLF-байт;
(c) канон ≠ seal.py digest: seal хэширует prefix-to-marker, repo_digest —
    весь файл; на одном файле значения обязаны различаться (документированный
    факт, не совпадение — иначе кто-то «упростил» бы канон до чужого).
"""

from __future__ import annotations

import hashlib
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from bin import repo_digest, seal  # noqa: E402

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)

        # (a) CRLF → LF нормализация для непиннутого файла
        lf = tmp / "plain.txt"
        lf.write_bytes(b"line1\nline2\n")
        crlf = tmp / "crlf.txt"
        crlf.write_bytes(b"line1\r\nline2\r\n")
        # rel вне CRLF_PINNED → канон одинаков
        check(repo_digest.repo_file_digest(lf) == repo_digest.repo_file_digest(crlf),
              "(a) CRLF и LF версии непиннутого файла дают один digest")
        check(repo_digest.repo_file_digest(crlf) == hashlib.sha256(b"line1\nline2\n").hexdigest(),
              "(a) digest CRLF-файла = sha256 LF-байт")

        # lone CR тоже нормализуется
        lone = tmp / "lone.txt"
        lone.write_bytes(b"a\rb\rc\n")
        check(repo_digest.canon(lone.read_bytes(), "x.txt") == b"a\nb\nc\n",
              "(a) lone CR нормализуется в LF")

        # (b) CRLF_PINNED не нормализуется
        pinned_lf = tmp / "pin_lf.rs"
        pinned_crlf = tmp / "pin_crlf.rs"
        pinned_lf.write_bytes(b"fn main() {}\n")
        pinned_crlf.write_bytes(b"fn main() {}\r\n")
        rel = "core-rs/src/loopmod.rs"
        check(repo_digest.canon(pinned_crlf.read_bytes(), rel) == b"fn main() {}\r\n",
              "(b) CRLF_PINNED: канон сохраняет CRLF-байты")
        check(repo_digest.canon(pinned_lf.read_bytes(), rel) == b"fn main() {}\n",
              "(b) CRLF_PINNED: LF-байты не «добавляют» CR")
        # digest через repo_file_digest для pinned-пути: rel определяется
        # от ROOT — временный файл вне ROOT не pinned; проверяем canon() напрямую
        # и дополнительно: реальный pinned-файл репо хэшируется сырыми байтами
        real = ROOT / "core-rs/src/loopmod.rs"
        if real.exists():
            expected = hashlib.sha256(real.read_bytes()).hexdigest()
            check(repo_digest.repo_file_digest(real) == expected,
                  "(b) реальный loopmod.rs: digest = sha256 сырых checkout-байт (CRLF pin)")
        else:
            check(True, "(b) loopmod.rs отсутствует в дереве — пропуск pinned-проверки")

        # (c) канон ≠ seal.py digest: seal хэширует prefix-to-marker «## Seal»,
        # repo_digest — весь файл. На файле с маркером и хвостом значения
        # обязаны различаться — иначе каноны были бы неразличимы.
        marked = tmp / "marked.md"
        marked.write_bytes(b"prefix\n## Seal\nTAIL-AFTER-MARKER\n")
        check(seal.digest(marked) != repo_digest.repo_file_digest(marked),
              "(c) repo_digest ≠ seal.digest на файле с маркером (prefix vs whole-file)")
        # и согласие там, где маркера нет и файл уже каноничен — значения
        # совпадают законно (каноны разные, результат может совпасть)
        plain2 = tmp / "plain2.txt"
        plain2.write_bytes(b"line1\nline2\n")
        check(seal.digest(plain2) == repo_digest.repo_file_digest(plain2),
              "(c) без маркера и на каноничных байтах каноны дают один хэш (законно)")

        # (d) согласие с записанным baseline: W03-R2 записал c5e1b042 для
        # HSJ3-ACCEPT-BASELINE-R1.json — repo_file_digest обязан дать то же
        # значение на любом EOL-worktree (LF здесь)
        prereg_target = ROOT / "lab/prereg/HSJ3-ACCEPT-BASELINE-R1.json"
        check(repo_digest.repo_file_digest(prereg_target)
              == "c5e1b042fe73d082f5b2720e90d0d3a9eaca93c73e0108695824c774a5cd47fc",
              "(d) repo_file_digest(HSJ3-ACCEPT-BASELINE-R1.json) == записанный baseline c5e1b042")

    failed = [m for ok, m in RESULTS if not ok]
    for ok, m in RESULTS:
        print(f"[{'ok' if ok else 'FAIL'}] {m}")
    print(f"проверок: {len(RESULTS)} | провалов: {len(failed)}")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
