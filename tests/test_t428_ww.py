"""T-428 P0 file-write R0: контрактные тесты с негативными контролями.

Запуск: python tests/test_t428_ww.py
Каждый [ok] — реальная проверка. Всё в tempfile, вне репо.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import workspace_write as fw  # noqa: E402

CHECKS = 0


def ok(cond: bool, name: str) -> None:
    global CHECKS
    if not cond:
        raise AssertionError(name)
    CHECKS += 1
    print(f"[ok] {name}")


def sha(b: bytes) -> str:
    return "sha256:" + hashlib.sha256(b).hexdigest()


def expect_refusal(code: str, fn, *, name: str) -> fw.FileWriteError:
    try:
        fn()
    except fw.FileWriteError as exc:
        if exc.code != code:
            raise AssertionError(f"{name}: expected {code}, got {exc.code}: {exc.message}") from None
        d = exc.to_dict()
        assert d["ok"] is False and d["error"]["code"] == code
        return exc
    raise AssertionError(f"{name}: expected refusal {code}, but call succeeded")


def tree_digest(root: Path) -> dict[str, str]:
    out = {}
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root).as_posix()
        if p.is_symlink():
            out[rel] = "SYMLINK:" + os.readlink(str(p))
        elif p.is_file():
            out[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
        else:
            out[rel] = "DIR"
    return out


def fresh():
    td = tempfile.TemporaryDirectory(prefix="t428-")
    base = Path(td.name)
    ws = base / "ws"
    anchor = base / "anchor"
    ws.mkdir()
    anchor.mkdir()
    return ws, anchor, td


def run_cli(args: list[str]) -> tuple[int, str, str]:
    proc = subprocess.run([sys.executable, str(ROOT / "bin" / "workspace_write.py"), *args], capture_output=True, text=True, encoding="utf-8", cwd=str(ROOT))
    return proc.returncode, proc.stdout, proc.stderr


def make_symlink(target: Path, link: Path, *, dir: bool) -> bool:
    try:
        if os.name == "nt":
            os.symlink(str(target), str(link), target_is_directory=dir)
        else:
            os.symlink(str(target), str(link), target_is_directory=dir)
        return True
    except OSError as exc:
        print(f"[info] symlink not created (needs privilege): {exc}")
        return False


def main() -> int:
    ws, anchor, td = fresh()
    try:
        # ---------- 1. create / dry-run ----------
        r = fw.create_file(ws, "notes/a.md", "hello\n", dry_run=True)
        ok(r.applied is False and r.base_hash is None and r.new_hash == sha(b"hello\n"), "create dry_run: plan with expected hash, applied=False")
        ok(tree_digest(ws) == {}, "create dry_run: workspace untouched (no dirs/files)")
        ok("+hello" in r.diff, "create dry_run: unified diff shows added line")
        r = fw.create_file(ws, "notes/a.md", "hello\n", base_hash="absent")
        ok(r.applied is True and (ws / "notes/a.md").read_text(encoding="utf-8") == "hello\n", "create writes file in isolated workspace")
        ok(r.base_hash is None and r.new_hash == sha(b"hello\n"), "create record: base absent (null), new_hash matches")
        expect_refusal("CONFLICT", lambda: fw.create_file(ws, "notes/a.md", "x\n"), name="create over existing")
        expect_refusal("BASE_HASH_INVALID", lambda: fw.create_file(ws, "notes/b.md", "x\n", base_hash="sha256:" + "0" * 64), name="create with non-absent hash")
        ok(not (ws / "notes/b.md").exists(), "refused create left no file")

        # ---------- 2. write: anchored ----------
        h1 = sha(b"hello\n")
        r = fw.write_file(ws, "notes/a.md", "hello\nworld\n", base_hash=h1, dry_run=True)
        ok(r.applied is False and "+world" in r.diff and r.bytes_before == 6 and r.bytes_after == 12, "write dry_run: diff shown, byte counts")
        ok((ws / "notes/a.md").read_text(encoding="utf-8") == "hello\n", "write dry_run: file not changed")
        r = fw.write_file(ws, "notes/a.md", "hello\nworld\n", base_hash=h1)
        ok(r.applied and r.base_hash == h1 and (ws / "notes/a.md").read_text(encoding="utf-8") == "hello\nworld\n", "write applies with correct base_hash")
        before = tree_digest(ws)
        e = expect_refusal("CONFLICT", lambda: fw.write_file(ws, "notes/a.md", "stale\n", base_hash=h1), name="write with stale base_hash")
        ok(e.base_hash == r.new_hash and tree_digest(ws) == before, "CONFLICT: report current hash, workspace byte-identical")
        expect_refusal("BASE_HASH_INVALID", lambda: fw.write_file(ws, "notes/a.md", "x", base_hash="deadbeef"), name="malformed base_hash")
        expect_refusal("BASE_HASH_INVALID", lambda: fw.write_file(ws, "notes/a.md", "x", base_hash="sha256:" + "A" * 64), name="uppercase hex refused")
        ok(tree_digest(ws) == before, "invalid base_hash: no side effects")

        # ---------- 3. patch ----------
        cur = (ws / "notes/a.md").read_bytes()
        h2 = sha(cur)
        hunks = [{"find": "world\n", "replace": "there\n"}, {"find": "hello\n", "replace": "hi\n"}]
        r = fw.patch_file(ws, "notes/a.md", h2, hunks, dry_run=True)
        ok(not r.applied and "-world" in r.diff and "-hello" in r.diff and "+there" in r.diff and "+hi" in r.diff and (ws / "notes/a.md").read_bytes() == cur, "patch dry_run: diff for all hunks, file untouched")
        r = fw.patch_file(ws, "notes/a.md", h2, hunks)
        ok((ws / "notes/a.md").read_text(encoding="utf-8") == "hi\nthere\n", "patch applies anchored hunks sequentially (open-old)")
        h3 = sha(b"hi\nthere\n")
        expect_refusal("PATCH_REJECTED", lambda: fw.patch_file(ws, "notes/a.md", h3, [{"find": "world\n", "replace": "x\n"}]), name="patch hunk with no match")
        expect_refusal("PATCH_REJECTED", lambda: fw.patch_file(ws, "notes/a.md", h3, [{"find": "hier\n", "replace": "x\n"}]), name="patch partial-word find refused")
        # ambiguous: создаём файл с двумя вхождениями и проверяем отказ
        fw.create_file(ws, "amb.md", "aa\naa\n")
        h_amb = sha(b"aa\naa\n")
        expect_refusal("PATCH_REJECTED", lambda: fw.patch_file(ws, "amb.md", h_amb, [{"find": "aa\n", "replace": "bb\n"}]), name="patch ambiguous match refused")
        ok((ws / "amb.md").read_bytes() == b"aa\naa\n", "ambiguous patch left file intact")
        expect_refusal("CONFLICT", lambda: fw.patch_file(ws, "notes/a.md", h1, hunks), name="stale patch")
        expect_refusal("INVALID_REQUEST", lambda: fw.patch_file(ws, "notes/a.md", h3, []), name="empty hunks")
        expect_refusal("INVALID_REQUEST", lambda: fw.patch_file(ws, "notes/a.md", h3, [{"find": "", "replace": "x"}]), name="empty find")
        expect_refusal("INVALID_REQUEST", lambda: fw.patch_file(ws, "notes/a.md", h3, [{"find": "hi\n", "replace": "x", "extra": 1}]), name="hunk with extra key")
        expect_refusal("BASE_HASH_INVALID", lambda: fw.patch_file(ws, "notes/a.md", "absent", hunks), name="patch with absent base")
        expect_refusal("BASE_HASH_INVALID", lambda: fw.patch_file(ws, "notes/a.md", None, hunks), name="patch with null base")
        expect_refusal("NOT_FOUND", lambda: fw.patch_file(ws, "notes/none.md", h3, hunks), name="patch nonexistent")
        ok((ws / "notes/a.md").read_text(encoding="utf-8") == "hi\nthere\n", "after all refused patches content unchanged")
        r = fw.write_file(ws, "sub/new.txt", "new\n", base_hash="absent")
        ok(r.applied and (ws / "sub/new.txt").read_text(encoding="utf-8") == "new\n" and (ws / "sub/new.txt").exists(), "write base=absent creates missing file and parent")
        expect_refusal("NOT_A_FILE", lambda: fw.write_file(ws, "sub", "x", base_hash="absent"), name="write onto directory")
        (ws / "bin.dat").write_bytes(b"\xff\xfe\x00")
        expect_refusal("ENCODING", lambda: fw.write_file(ws, "bin.dat", "x", base_hash=sha(b"\xff\xfe\x00")), name="non-UTF8 old file refused")
        expect_refusal("ENCODING", lambda: fw.write_file(ws, "enc.txt", b"\xff\x00", base_hash="absent"), name="non-UTF8 content refused")
        expect_refusal("TOO_LARGE", lambda: fw.write_file(ws, "big.txt", "a" * (fw.MAX_CONTENT_BYTES + 1), base_hash="absent"), name="content over limit")
        ok(not (ws / "big.txt").exists() and not (ws / "enc.txt").exists(), "refused encoding/size left no new files")

        # ---------- 4. path traversal / outside root ----------
        before = tree_digest(ws)
        for bad, code in [
            ("../outside.txt", "PATH_TRAVERSAL"),
            ("a/../../outside.txt", "PATH_TRAVERSAL"),
            ("notes/./../x", "PATH_TRAVERSAL"),
            ("notes/..", "PATH_TRAVERSAL"),
            ("a\x00b", "PATH_TRAVERSAL"),
            ("a\nb", "PATH_TRAVERSAL"),
            ("dir/x.", "PATH_TRAVERSAL"),
            ("dir /x", "PATH_TRAVERSAL"),
            ((ws.parent / "outside.txt").as_posix(), "OUTSIDE_ROOT"),
            (str(ws.parent / "outside.txt"), "INVALID_REQUEST"),
            ("//server/share/x", "OUTSIDE_ROOT"),
            ("C:/Windows/Temp/x.txt", "OUTSIDE_ROOT"),
            ("C:notes/x.txt", "OUTSIDE_ROOT"),
            ("/etc/passwd", "OUTSIDE_ROOT"),
            ("~/x", "OUTSIDE_ROOT"),
            ("notes/x.md:ads", "OUTSIDE_ROOT"),
            ("", "INVALID_REQUEST"),
            ("/", "OUTSIDE_ROOT"),
            ("..", "PATH_TRAVERSAL"),
        ]:
            expect_refusal(code, lambda bad=bad: fw.create_file(ws, bad, "pwn\n"), name=f"bad path {bad!r}")
        ok(tree_digest(ws) == before and not (ws.parent / "outside.txt").exists(), "path escapes: nothing created inside or outside ws")

        # ---------- 5. symlink / junction escape ----------
        ext = ws.parent / "external"
        ext.mkdir()
        (ext / "secret.txt").write_text("outside-data\n", encoding="utf-8")
        if make_symlink(ext / "secret.txt", ws / "link-file.md", dir=False):
            expect_refusal("SYMLINK_ESCAPE", lambda: fw.create_file(ws, "link-file.md", "x"), name="create through symlinked file")
            expect_refusal("SYMLINK_ESCAPE", lambda: fw.write_file(ws, "link-file.md", "x", base_hash="absent"), name="write via symlink target refused")
        if make_symlink(ext, ws / "linkdir", dir=True):
            expect_refusal("SYMLINK_ESCAPE", lambda: fw.create_file(ws, "linkdir/new.txt", "pwn"), name="create via symlinked directory")
            expect_refusal("SYMLINK_ESCAPE", lambda: fw.write_file(ws, "linkdir/secret.txt", "pwn", base_hash=sha(b"outside-data\n")), name="write existing file via symlinked directory")
            ok(not (ext / "new.txt").exists() and (ext / "secret.txt").read_text(encoding="utf-8") == "outside-data\n", "symlinked dir: external tree untouched")
        ok((ext / "secret.txt").read_text(encoding="utf-8") == "outside-data\n", "external file never modified")
    finally:
        td.cleanup()

    # ---------- 6. snapshot / rollback ----------
    ws, anchor, td = fresh()
    try:
        fw.create_file(ws, "doc.md", "v0\n")
        s0 = fw.snapshot(ws, anchor, "doc.md", op_id="s0")
        ok(s0["ok"] and s0["base_hash"] == sha(b"v0\n") and (anchor / "snapshots/s0/manifest.json").exists(), "snapshot stores manifest outside ws")
        h0 = sha(b"v0\n")
        r = fw.write_file(ws, "doc.md", "v1\n", base_hash=h0)
        h1 = r.new_hash
        rb = fw.rollback_file(ws, anchor, "s0", expect_hash=h1, dry_run=True)
        ok(rb.applied is False and "-v1" in rb.diff and "+v0" in rb.diff and (ws / "doc.md").read_text(encoding="utf-8") == "v1\n", "rollback dry_run: diff only (v1→v0)")
        rb = fw.rollback_file(ws, anchor, "s0", expect_hash=h1)
        ok(rb.applied and (ws / "doc.md").read_text(encoding="utf-8") == "v0\n" and rb.new_hash == h0, "rollback restores original bytes/hash")
        expect_refusal("CONFLICT", lambda: fw.rollback_file(ws, anchor, "s0", expect_hash=h1), name="rollback when already at snapshot")
        r = fw.write_file(ws, "doc.md", "v1\n", base_hash=h0)
        fw.write_file(ws, "doc.md", "foreign\n", base_hash=r.new_hash)
        expect_refusal("CONFLICT", lambda: fw.rollback_file(ws, anchor, "s0", expect_hash=r.new_hash), name="rollback refuses to clobber foreign edit")
        ok((ws / "doc.md").read_text(encoding="utf-8") == "foreign\n", "foreign edit preserved after refused rollback")
        rb = fw.rollback_file(ws, anchor, "s0")
        ok((ws / "doc.md").read_text(encoding="utf-8") == "v0\n", "rollback without expect restores snapshot")
        sn = fw.snapshot(ws, anchor, "never.md", op_id="never0")
        ok(sn["base_hash"] == "absent" and sn["blob"] is None, "snapshot of absent path recorded as absent")
        fw.create_file(ws, "never.md", "later\n")
        rb = fw.rollback_file(ws, anchor, "never0")
        ok(rb.applied and not (ws / "never.md").exists(), "rollback of absent snapshot removes created file")
        r = fw.write_file(ws, "doc.md", "v2\n", base_hash=h0)
        expect_refusal("CONFLICT", lambda: fw.write_file(ws, "doc.md", "v3\n", base_hash=h0), name="stale write after rollback cycle")
        expect_refusal("OUTSIDE_ROOT", lambda: fw.snapshot(ws, ws / "anch", "doc.md"), name="anchor inside workspace refused")
        expect_refusal("OUTSIDE_ROOT", lambda: fw.rollback_file(ws, ws / "anch", "s0"), name="rollback anchor inside workspace refused")
        expect_refusal("SNAPSHOT_EXISTS", lambda: fw.snapshot(ws, anchor, "doc.md", op_id="s0"), name="snapshot id immutable")
        expect_refusal("NOT_FOUND", lambda: fw.rollback_file(ws, anchor, "nope"), name="unknown snapshot")
        sf = fw.snapshot(ws, anchor, "no-such-dir/missing.md", op_id="z")
        ok(sf["base_hash"] == "absent" and not (ws / "no-such-dir").exists(), "snapshot of not-yet-existing target (absent plan) does not create ws dirs")
        bpath = anchor / "blobs" / (h0[7:] + ".blob")
        bpath.write_bytes(b"tampered\n")
        expect_refusal("SNAPSHOT_INVALID", lambda: fw.rollback_file(ws, anchor, "s0"), name="tampered blob refused")
        expect_refusal("SNAPSHOT_INVALID", lambda: fw.rollback_file(ws, anchor, "s0", dry_run=True), name="tampered blob refused even in dry_run")
        bpath.write_bytes(b"v0\n")
        r = fw.write_file(ws, "doc.md", "v3\n", base_hash=r.new_hash)
        ok(r.applied and (ws / "doc.md").read_text(encoding="utf-8") == "v3\n", "write after anchor recovered")
    finally:
        td.cleanup()

    # ---------- 7. no temp leftovers ----------
    ws, anchor, td = fresh()
    try:
        fw.create_file(ws, "d/x.txt", "1\n")
        fw.write_file(ws, "d/x.txt", "2\n", base_hash=sha(b"1\n"))
        ok(not list(ws.rglob("*.tmp")) and not list(ws.rglob(".herness-fw-*")), "no temp files left after create/write")
        if os.name == "nt":
            import stat as _st
            os.chmod(ws / "d/x.txt", _st.S_IREAD)
            try:
                fw.write_file(ws, "d/x.txt", "3\n", base_hash=sha(b"2\n"))
                ok((ws / "d/x.txt").read_text(encoding="utf-8") == "3\n", "read-only target: os.replace succeeded on this FS")
            except fw.FileWriteError as exc:
                ok(exc.code == "IO_ERROR" and (ws / "d/x.txt").read_text(encoding="utf-8") == "2\n", "read-only target: IO_ERROR, content intact")
            finally:
                os.chmod(ws / "d/x.txt", _st.S_IWRITE | _st.S_IREAD)
            ok(not list(ws.rglob(".herness-fw-*")) and not list(ws.rglob("*.tmp")), "no temp file survives a failed write")
    finally:
        td.cleanup()

    # ---------- 8. CLI ----------
    ws, anchor, td = fresh()
    try:
        rc, out, err = run_cli(["--workspace", str(ws), "--anchor", str(anchor), "create", "--path", "cli/a.md", "--content", "one\n", "--dry-run", "--json"])
        data = json.loads(out)
        ok(rc == 0 and data["ok"] and data["applied"] is False and not (ws / "cli").exists(), "CLI create --dry-run: JSON plan, no writes")
        rc, out, err = run_cli(["--workspace", str(ws), "--anchor", str(anchor), "create", "--path", "cli/a.md", "--content", "one\n", "--json"])
        data = json.loads(out)
        ok(rc == 0 and data["applied"] and data["new_hash"] == sha(b"one\n") and (ws / "cli/a.md").read_text(encoding="utf-8") == "one\n", "CLI create applies and prints new_hash")
        h1 = data["new_hash"]
        rc, out, err = run_cli(["--workspace", str(ws), "--anchor", str(anchor), "write", "--path", "cli/a.md", "--content", "two\n", "--base-hash", "bad", "--json"])
        ok(rc == 1 and json.loads(out)["error"]["code"] == "BASE_HASH_INVALID", "CLI write bad base: rc=1, typed refusal in JSON")
        rc, out, err = run_cli(["--workspace", str(ws), "--anchor", str(anchor), "write", "--path", "cli/a.md", "--content", "two\n", "--base-hash", h1, "--json"])
        d = json.loads(out)
        ok(rc == 0 and d["applied"] and d["new_hash"] == sha(b"two\n"), "CLI write with base_hash")
        h2 = d["new_hash"]
        rc, out, err = run_cli(["--workspace", str(ws), "--anchor", str(anchor), "patch", "--path", "cli/a.md", "--base-hash", h2, "--hunks", json.dumps([{"find": "two\n", "replace": "three\n"}]), "--json"])
        d = json.loads(out)
        ok(rc == 0 and (ws / "cli/a.md").read_text(encoding="utf-8") == "three\n", "CLI patch applies")
        rc, out, err = run_cli(["--workspace", str(ws), "--anchor", str(anchor), "create", "--path", "../escape.md", "--content", "x", "--json"])
        ok(rc == 1 and json.loads(out)["error"]["code"] == "PATH_TRAVERSAL", "CLI traversal: rc=1 PATH_TRAVERSAL")
        rc, out, err = run_cli(["--workspace", str(ws), "--anchor", str(anchor), "snapshot", "--path", "cli/a.md", "--op-id", "c1"])
        ok(rc == 0 and json.loads(out)["base_hash"] == sha(b"three\n"), "CLI snapshot")
        rc, out, err = run_cli(["--workspace", str(ws), "--anchor", str(anchor), "rollback", "--snap-id", "c1"])
        try:
            parsed = json.loads(out)
        except Exception:
            parsed = {"raw": out, "err": err}
        ok(rc == 1 and parsed.get("error", {}).get("code") == "CONFLICT", "CLI rollback with nothing to undo: CONFLICT")
        fw.write_file(ws, "cli/a.md", "four\n", base_hash=sha(b"three\n"))
        rc, out, err = run_cli(["--workspace", str(ws), "--anchor", str(anchor), "rollback", "--snap-id", "c1"])
        ok(rc == 0 and (ws / "cli/a.md").read_text(encoding="utf-8") == "three\n", "CLI rollback restores snapshot")
        rc, out, err = run_cli(["refusals"])
        ok(rc == 0 and "CONFLICT" in json.loads(out)["refusal_codes"], "CLI refusals lists typed codes")
        ext = ws.parent / "ext-cli"
        ext.mkdir()
        (ext / "t.txt").write_text("zz", encoding="utf-8")
        if make_symlink(ext, ws / "ld", dir=True):
            rc, out, err = run_cli(["--workspace", str(ws), "--anchor", str(anchor), "create", "--path", "ld/new.txt", "--content", "x", "--json"])
            ok(rc == 1 and json.loads(out)["error"]["code"] == "SYMLINK_ESCAPE" and not (ext / "new.txt").exists(), "CLI symlink escape: rc=1 SYMLINK_ESCAPE, external untouched")
    finally:
        td.cleanup()

    ok(len(set(fw.REFUSAL_CODES)) == len(fw.REFUSAL_CODES) and {"CONFLICT", "PATH_TRAVERSAL", "OUTSIDE_ROOT", "SYMLINK_ESCAPE", "BASE_HASH_INVALID"} <= set(fw.REFUSAL_CODES), "typed refusal codes present and unique")
    print(f"T-428 file-write R0: {CHECKS} checks ok")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # noqa: BLE001
        print(f"[FAIL] {type(exc).__name__}: {exc}")
        raise
