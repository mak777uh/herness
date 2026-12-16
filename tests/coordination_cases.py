"""D-92/T-150: coordination inbox sync — read-only registration, no execution."""
from __future__ import annotations

import tempfile
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.coordination import sync


def _case(name: str, fn) -> bool:
    try:
        fn()
    except Exception as error:  # noqa: BLE001
        print(f"[FAIL] {name}: {error}")
        return False
    print(f"[ok] {name}")
    return True


def _write(path: Path, text: str = "hello") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_empty_and_new() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "root"; lab = Path(td) / "lab"
        _write(root / "coordination" / "inbox" / "2026-12-17-hello.md", "---\nsubject: hello\n---\n# hi\n")
        r = sync(root=root, lab=lab)
        assert r["total"] == 1 and len(r["new"]) == 1 and r["new"][0]["subject"] == "hello", r
        assert (lab / "ops" / "COORDINATION.md").is_file()
        assert (lab / "coordination" / "state.json").is_file()
        r2 = sync(root=root, lab=lab)
        assert r2["total"] == 1 and not r2["new"] and not r2["changed"], r2


def test_changed_file() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "root"; lab = Path(td) / "lab"
        p = root / "coordination" / "inbox" / "2026-12-17-change.md"
        _write(p, "one")
        assert len(sync(root=root, lab=lab)["new"]) == 1
        _write(p, "two")
        r = sync(root=root, lab=lab)
        assert len(r["changed"]) == 1 and not r["new"], r
        assert (lab / "coordination" / "events.jsonl").is_file()


def test_ignores_readme_and_dotfiles() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "root"; lab = Path(td) / "lab"
        inbox = root / "coordination" / "inbox"
        _write(inbox / "README.md", "instructions")
        _write(inbox / ".gitkeep", "")
        _write(inbox / "2026-12-17-ok.md", "ok")
        r = sync(root=root, lab=lab)
        assert r["total"] == 1 and len(r["new"]) == 1, r


def test_invalid_names_and_extensions() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "root"; lab = Path(td) / "lab"
        inbox = root / "coordination" / "inbox"
        _write(inbox / "notes.md", "no date")
        _write(inbox / "2026-12-17-script.exe", "x")
        _write(inbox / "2026-12-17-ok.md", "ok")
        r = sync(root=root, lab=lab)
        assert r["total"] == 1 and len(r["new"]) == 1, r
        assert len(r["warnings"]) == 2, r["warnings"]


def test_size_limit_and_utf8() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "root"; lab = Path(td) / "lab"
        inbox = root / "coordination" / "inbox"
        (inbox).mkdir(parents=True, exist_ok=True)
        (inbox / "2026-12-17-big.md").write_bytes(b"x" * (256 * 1024 + 1))
        (inbox / "2026-12-17-bad.md").write_bytes(b"\xff\xfe")
        r = sync(root=root, lab=lab)
        assert r["total"] == 0 and len(r["warnings"]) == 2, r


def test_no_write() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "root"; lab = Path(td) / "lab"
        _write(root / "coordination" / "inbox" / "2026-12-17-ro.md", "ro")
        r = sync(root=root, lab=lab, write=False)
        assert len(r["new"]) == 1
        assert not (lab / "coordination" / "state.json").exists()
        assert not (lab / "ops" / "COORDINATION.md").exists()


if __name__ == "__main__":
    cases = [
        ("empty/new+idempotent", test_empty_and_new),
        ("changed", test_changed_file),
        ("ignore README/dotfiles", test_ignores_readme_and_dotfiles),
        ("invalid names/ext", test_invalid_names_and_extensions),
        ("size/utf8", test_size_limit_and_utf8),
        ("no-write", test_no_write),
    ]
    ok = 0
    for name, fn in cases:
        ok += int(_case(name, fn))
    print(f"coordination: {ok}/{len(cases)} ok")
    raise SystemExit(0 if ok == len(cases) else 1)
