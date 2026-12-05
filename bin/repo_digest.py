"""repo_digest — канон хэширования файлов репо для baseline_sha256 (T-039/T-040).

Канон: CRLF/CR → LF для всех файлов, КРОМЕ CRLF_PINNED — у них eol=crlf в
.gitattributes, checkout на любой платформе даёт CRLF-байты, и baseline обязан
быть снят с этих байт (прецедент T-036: baseline, записанный по worktree-байтам
одной платформы, не сошёлся с checkout другой).

Тесты-потребители baseline_sha256 обязаны хэшировать через repo_file_digest(),
а не hashlib.sha256(path.read_bytes()) — иначе проверка EOL-зависима.
Канон отличается от seal.py digest() (там prefix-to-marker + rstrip): здесь
хэшируется ВЕСЬ файл, без маркера.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# eol=crlf в .gitattributes: checkout-байты CRLF на любой платформе.
# Расширять только по находке (T-040 ограничение); парсинг .gitattributes не нужен.
CRLF_PINNED = frozenset({
    "core-rs/src/loopmod.rs",
    "lab/tools/cards/head.json",
})


def canon(data: bytes, rel: str) -> bytes:
    """Нормализованные байты файла: LF для непиннутых, сырые для CRLF_PINNED."""
    if rel in CRLF_PINNED:
        return data
    return data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def repo_file_digest(path: str | Path) -> str:
    """sha256 канонических байт файла репо (LF-нормализация вне CRLF_PINNED)."""
    p = Path(path)
    try:
        rel = p.resolve().relative_to(ROOT.resolve()).as_posix()
    except (ValueError, OSError):
        rel = p.as_posix().lstrip("/\\")
    return hashlib.sha256(canon(p.read_bytes(), rel)).hexdigest()
