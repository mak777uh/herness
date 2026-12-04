"""E-0108: vacuous-zero — пустая область долга это N/A, а не «0 долгов» с успехом.

Мини-дерево с копиями bin/prereg.py и bin/review_debt.py (штатный ROOT от __file__ указывает
на мини-дерево); состояние области мутируется между проверками. Коды: 0 ok, 1 проблемы,
3 N/A (EMPTY_AREA с причиной).
"""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def build_mini(base: Path) -> Path:
    mini = base / "mini"
    (mini / "bin").mkdir(parents=True)
    (mini / "lab" / "prereg").mkdir(parents=True)
    (mini / "research").mkdir(parents=True)
    shutil.copy2(ROOT / "bin" / "prereg.py", mini / "bin" / "prereg.py")
    shutil.copy2(ROOT / "bin" / "review_debt.py", mini / "bin" / "review_debt.py")
    return mini


def write_prereg(mini: Path, data: dict, name: str = "P-1.json") -> None:
    (mini / "lab" / "prereg" / name).write_text(
        json.dumps(data, ensure_ascii=False) + "\n", encoding="utf-8")


def sample_prereg(run: str | None) -> dict:
    data = {
        "id": "P-1",
        "title": "sample",
        "date": "2026-12-04",
        "question": "q",
        "hypothesis": "h",
        "criterion": "c",
        "arms": ["a"],
        "sensitivity": "s",
        "unit_of_analysis": "u",
        "primary_metric": "m",
        "test": "t",
        "stopping_rule": "r",
        "status": "open",
    }
    if run:
        data["runs"] = [run]
    return data


def write_review(mini: Path, claim_id: str, verdict: str) -> None:
    (mini / "lab" / "reviews").mkdir(parents=True, exist_ok=True)
    (mini / "lab" / "reviews" / f"{claim_id}.md").write_text(
        f"id: {claim_id}\nverdict: {verdict}\ndate: 2026-12-04\nclaim: что-то\n",
        encoding="utf-8")


def write_claims(mini: Path, claim_ids: list[str]) -> None:
    rows = "\n".join(f"| {cid} | утверждение {cid} | test | ok |" for cid in claim_ids)
    (mini / "CLAIMS.md").write_text(
        "| id | утверждение | тип | статус |\n|---|---|---|---|\n" + rows + "\n",
        encoding="utf-8")


def main() -> int:
    base = Path(tempfile.mkdtemp(prefix="vacuous-zero-"))
    mini = build_mini(base)
    # Импорт из мини-дерева: модульный ROOT (от __file__) указывает на мини-дерево
    sys.path.insert(0, str(mini / "bin"))
    import prereg as prereg_mod
    import review_debt as review_mod

    # 1. debt: runs/ отсутствует (клон) → N/A, rc=3
    write_prereg(mini, sample_prereg("runs/exp-a"))
    rc, out = run_capture(lambda: prereg_mod.main(["debt"], root=mini))
    check(rc == 3, f"debt без runs/: rc=3 (получено {rc})")
    check("N/A: область пуста" in out, "debt без runs/: строка «N/A: область пуста»")
    check("EMPTY_AREA" in out, "debt без runs/: отдельный код EMPTY_AREA")

    # 2. debt без runs/: НЕ печатает «экспериментов без регистрации: 0» как успех
    check("экспериментов без регистрации: 0" not in out,
          "debt без runs/: нет вакуумного «экспериментов без регистрации: 0»")

    # 3. debt: runs/ есть, каталогов exp*/batch* нет → N/A, rc=3
    (mini / "runs").mkdir()
    (mini / "runs" / "notes").mkdir()
    rc, out = run_capture(lambda: prereg_mod.main(["debt"], root=mini))
    check(rc == 3 and "N/A: область пуста" in out,
          f"debt с пустым runs/: rc=3 N/A (получено rc={rc})")

    # 4. debt: lab/prereg пуст → MissingData, rc=1 (не N/A, не PASS)
    for path in (mini / "lab" / "prereg").glob("*.json"):
        path.unlink()
    rc, out = run_capture(lambda: prereg_mod.main(["debt"], root=mini))
    check(rc == 1 and "MissingData" in out,
          f"debt с пустым lab/prereg: rc=1 MissingData (получено rc={rc})")

    # 5. debt: область непуста, все зарегистрированы → rc=0, честный ноль
    write_prereg(mini, sample_prereg("runs/exp-a"))
    (mini / "runs" / "exp-a").mkdir()
    rc, out = run_capture(lambda: prereg_mod.main(["debt"], root=mini))
    check(rc == 0 and "экспериментов без регистрации: 0" in out,
          f"debt полный registered: rc=0 честный ноль (получено rc={rc})")

    # 6. debt: область непуста, есть незарегистрированный → долг виден в списке
    (mini / "runs" / "exp-b").mkdir()
    rc, out = run_capture(lambda: prereg_mod.main(["debt"], root=mini))
    check(rc == 0 and "runs/exp-b" in out and "экспериментов без регистрации: 1" in out,
          "debt с незарегистрированным: долг виден, не ноль")

    # 7. prereg check: lab/prereg пуст → MissingData rc=1 (vacuous-защита и в check)
    for path in (mini / "lab" / "prereg").glob("*.json"):
        path.unlink()
    rc, out = run_capture(lambda: prereg_mod.main(["check"], root=mini))
    check(rc == 1 and "MissingData" in out,
          f"check с пустым lab/prereg: rc=1 MissingData (получено rc={rc})")

    # 8. review_debt: CLAIMS.md без строк-утверждений → N/A rc=3
    write_claims(mini, [])
    rc, out = run_capture(review_mod.main)
    check(rc == 3 and "N/A: область пуста" in out and "EMPTY_AREA" in out,
          f"review_debt без утверждений: rc=3 N/A (получено rc={rc})")

    # 9. review_debt: утверждения есть, рецензий нет → честный ненулевой долг
    write_claims(mini, ["C-0001", "C-0002"])
    rc, out = run_capture(review_mod.main)
    check(rc == 0 and "не проходили: 2" in out,
          f"review_debt без рецензий: «не проходили: 2», не ноль (получено rc={rc})")

    # 10. review_debt: все upheld → честный 0 при непустой области
    write_review(mini, "C-0001", "upheld")
    write_review(mini, "C-0002", "upheld")
    rc, out = run_capture(review_mod.main)
    check(rc == 0 and "не проходили: 0" in out and "с вердиктом не upheld: 0" in out,
          f"review_debt всё upheld: честный ноль при 2 утверждениях (получено rc={rc})")

    shutil.rmtree(base, ignore_errors=True)
    # не оставлять мини-модули в sys.modules другим suite'ам
    sys.path.remove(str(mini / "bin"))
    sys.modules.pop("prereg", None)
    sys.modules.pop("review_debt", None)

    failed = [message for ok, message in RESULTS if not ok]
    for ok, message in RESULTS:
        print(f"[{'ok' if ok else 'FAIL'}] {message}")
    print(f"проверок: {len(RESULTS)} | провалов: {len(failed)}")
    return 0 if not failed else 1


def run_capture(fn) -> tuple[int, str]:
    import io
    from contextlib import redirect_stdout

    buffer = io.StringIO()
    code = 0
    with redirect_stdout(buffer):
        try:
            code = int(fn() or 0)
        except SystemExit as exc:  # на всякий случай
            code = int(exc.code or 0)
    return code, buffer.getvalue()


if __name__ == "__main__":
    sys.exit(main())
