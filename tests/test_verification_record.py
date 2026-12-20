"""E-0102 VERIFICATION-RECORD-R1: машиночитаемый паспорт проверки.

Проверки (зеркало CLAIMS/артефактов в temp, живое дерево не портится):
- build пишет валидный паспорт verification-record-v2;
- self-seal: record_sha256 = sha256 канонического JSON без поля self-seal;
- tamper паспорта (commit) красит check (self-seal не сходится);
- паспорт без обязательного поля красит check (fail-closed);
- check несуществующего паспорта — rc=1;
- check_artifacts: closure-claim c 04.12.2026 без паспорта — rc=1;
- check_artifacts: с валидным паспортом рядом — rc=0;
- non-closure claim не требует паспорта — rc=0;
- closure-claim до cutover (03.12.2026) без паспорта — rc=0;
- живое дерево: check-all находит и валидирует паспорта всех closure-claims.

    python tests/test_verification_record.py
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from bin import check_artifacts as ca  # noqa: E402

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def canonical(obj: object) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def sha256_hex(data: bytes) -> str:
    import hashlib
    return "sha256:" + hashlib.sha256(data).hexdigest()


def make_mirror(claims_rows: list[str]) -> Path:
    tmp = Path(tempfile.mkdtemp(prefix="e0102-mirror-"))
    (tmp / "research" / "outputs").mkdir(parents=True)
    (tmp / "CLAIMS.md").write_text(
        "| id | утверждение | тип | команда | артефакт | дата | ожидание |\n"
        "| --- | --- | --- | --- | --- | --- | --- |\n" + "\n".join(claims_rows) + "\n",
        encoding="utf-8")
    return tmp


def patched_ca(mirror: Path):
    """check_artifacts и verification_record направлены на зеркало."""

    class _Patch:
        def __enter__(self):
            self.saved_ca = (ca.ROOT, ca.CLAIMS)
            ca.ROOT = mirror
            ca.CLAIMS = mirror / "CLAIMS.md"
            self.vr = None
            try:
                from bin import verification_record as vr
                self.vr = vr
                self.saved_vr = (vr.ROOT, vr.CLAIMS)
                vr.ROOT = mirror
                vr.CLAIMS = mirror / "CLAIMS.md"
            except ImportError:
                pass
            return self

        def __exit__(self, *exc):
            ca.ROOT, ca.CLAIMS = self.saved_ca
            if self.vr is not None:
                self.vr.ROOT, self.vr.CLAIMS = self.saved_vr
            return False

    return _Patch()


def run_ca(claim_id: str) -> tuple[int, str]:
    buffer = io.StringIO()
    err = io.StringIO()
    with contextlib.redirect_stdout(buffer), contextlib.redirect_stderr(err):
        code = ca.main([claim_id])
    return code, (buffer.getvalue() + err.getvalue()).strip()


ARTIFACT_TEXT = ("Вердикт: PASS\n"
                 "Focused controls: 10/10 Windows и 10/10 POSIX\n"
                 "Граница: это не доказывает полную корректность инструмента.\n")


def valid_record(artifact: str, claim: str = "C-9001") -> dict:
    record = {
        "schema": "verification-record-v2",
        "artifact": artifact,
        "artifact_sha256": hashlib.sha256(ARTIFACT_TEXT.encode("utf-8")).hexdigest(),
        "control_status": "VERIFIED",
        "claim": claim,
        "experiment": "E-0102",
        "commit": "a" * 40,
        "generated_at": "2026-12-04T12:00:00Z",
        "interpreter": {"implementation": "CPython", "version": "3.13.0",
                        "platform": "test"},
        "toolchain": {"git": "git version 2.0"},
        "controls": {"claims_total": 366, "prereg_total": 91, "seals_total": 79,
                     "manifest_python": 97, "manifest_rust": 4,
                     "experiments_registered": 102},
    }
    record["record_sha256"] = sha256_hex(canonical(
        {k: v for k, v in record.items() if k != "record_sha256"}))
    return record


def main() -> int:
    vr = None
    try:
        from bin import verification_record as vr_mod
        vr = vr_mod
    except ImportError:
        pass

    # 1. build пишет валидный паспорт (реальный closure-артефакт, вывод в temp).
    if vr is not None:
        out = Path(tempfile.mkdtemp(prefix="e0102-build-")) / "rec.json"
        code_build, out_buf = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(code_build):
            code = vr.main(["build", "--artifact", "research/outputs/REGISTRY-CARD-LIST-R1-CLOSURE.txt",
                            "--claim", "C-0372", "--experiment", "E-0102", "--out", str(out)])
        record = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
        check(code == 0 and record.get("schema") == "verification-record-v2"
              and record.get("claim") == "C-0372" and len(record.get("commit", "")) == 40
              and record.get("interpreter", {}).get("version")
              and record.get("toolchain", {}).get("git"),
              f"build пишет валидный паспорт: rc={code}, "
              f"schema={record.get('schema')}, commit={len(record.get('commit', ''))}")
    else:
        check(False, "bin/verification_record.py не найден (baseline)")
        record = {}

    # 2. Self-seal: record_sha256 == sha256 канонического JSON без поля.
    if vr is not None and record:
        recomputed = sha256_hex(canonical(
            {k: v for k, v in record.items() if k != "record_sha256"}))
        check(record.get("record_sha256") == recomputed,
              f"self-seal сходится: {record.get('record_sha256', '')[:15]}… == {recomputed[:15]}…")
    else:
        check(False, "self-seal не проверен (нет паспорта)")

    # 3. Tamper паспорта (commit) красит check.
    if vr is not None and record:
        tampered = dict(record)
        tampered["commit"] = "b" * 40
        path = Path(tempfile.mkdtemp(prefix="e0102-tamper-")) / "t.json"
        path.write_text(json.dumps(tampered, ensure_ascii=False), encoding="utf-8")
        buf, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
            code = vr.check(str(path))
        check(code == 1 and "не сходится" in (buf.getvalue() + err.getvalue()),
              f"tamper паспорта красит check: rc={code}")
    else:
        check(False, "tamper-контроль не выполнен (нет паспорта)")

    # 4. Паспорт без обязательного поля красит check (fail-closed).
    if vr is not None and record:
        broken = {k: v for k, v in record.items() if k != "controls"}
        path = Path(tempfile.mkdtemp(prefix="e0102-broken-")) / "b.json"
        path.write_text(json.dumps(broken, ensure_ascii=False), encoding="utf-8")
        buf, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
            code = vr.check(str(path))
        check(code == 1 and "controls" in (buf.getvalue() + err.getvalue()),
              f"паспорт без поля красит check: rc={code}")
    else:
        check(False, "контроль обязательных полей не выполнен")

    # 5. check несуществующего паспорта — rc=1.
    if vr is not None:
        buf, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
            code = vr.check("research/outputs/no-such-passport.json")
        check(code == 1, f"несуществующий паспорт — rc={code}")
    else:
        check(False, "контроль отсутствия паспорта не выполнен")

    closure_row = ("| C-9001 | синтетическое closure-утверждение | test | `true` | "
                   "research/outputs/X-CLOSURE.txt | 04.12.2026 | `Вердикт: PASS` |")
    nonclosure_row = ("| C-9002 | синтетическое обычное утверждение | test | `true` | "
                      "research/outputs/x-report.txt | 04.12.2026 | `Вердикт: PASS` |")
    old_row = ("| C-9003 | синтетическое старое closure-утверждение | test | `true` | "
               "research/outputs/Y-CLOSURE.txt | 03.12.2026 | `Вердикт: PASS` |")

    # 6. closure-claim c 04.12.2026 без паспорта — rc=1 (требование E-0102).
    mirror = make_mirror([closure_row, nonclosure_row, old_row])
    artifact = mirror / "research" / "outputs" / "X-CLOSURE.txt"
    artifact.write_bytes(ARTIFACT_TEXT.encode("utf-8"))
    (mirror / "research" / "outputs" / "Y-CLOSURE.txt").write_text(
        ARTIFACT_TEXT, encoding="utf-8")
    (mirror / "research" / "outputs" / "x-report.txt").write_text(
        ARTIFACT_TEXT, encoding="utf-8")
    with patched_ca(mirror):
        code, message = run_ca("C-9001")
    check(code == 1 and "паспорт" in message,
          f"closure-claim без паспорта — rc={code}: {message[:80]}")

    # 7. С валидным паспортом рядом — rc=0.
    record_path = artifact.with_name(artifact.stem + ".verification-record.json")
    record_path.write_text(json.dumps(valid_record("research/outputs/X-CLOSURE.txt"),
                                      ensure_ascii=False), encoding="utf-8")
    with patched_ca(mirror):
        code, message = run_ca("C-9001")
    check(code == 0 and "валиден" in message,
          f"closure-claim с паспортом — rc={code}: {message[:80]}")

    # 8. non-closure claim не требует паспорта.
    with patched_ca(mirror):
        code, message = run_ca("C-9002")
    check(code == 0 and "паспорт" not in message,
          f"non-closure без паспорта — rc={code}: {message[:60]}")

    # 9. closure-claim до cutover (03.12.2026) без паспорта — rc=0.
    with patched_ca(mirror):
        code, message = run_ca("C-9003")
    check(code == 0 and "паспорт" not in message,
          f"closure до cutover без паспорта — rc={code}: {message[:60]}")

    # 10. Живое дерево: check-all находит и валидирует паспорта всех closure-claims.
    if vr is not None:
        buf, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
            code = vr.check_all()
        text = buf.getvalue() + err.getvalue()
        check(code == 0 and "провалов: 0" in text,
              f"живое дерево check-all rc={code}: {text.strip()[-120:]}")
    else:
        check(False, "живой check-all не выполнен (baseline)")

    for flag, message in RESULTS:
        print(f"[{'ok' if flag else 'FAIL'}] {message}")
    failed = sum(1 for flag, _ in RESULTS if not flag)
    print(f"проверок: {len(RESULTS)}; провалов: {failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
