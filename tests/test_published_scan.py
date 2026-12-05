"""E-0109: published-scan — второй проход gate_secrets по git ls-files -c (J-05).

F9: SKIP_DIRS первого прохода содержит runs/ (и parts/), но runs/exp-ci-residuals
добавлен в git принудительно (git add -f) — published-поверхность оставалась вне
сканера секретов. Второй проход сканирует ровно tracked-файлы; parts/ исключён
с причиной; нет .git — проход не состоится (первый работает); git сломан — fail-closed.
"""  # noqa: E501

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bin"))

import hs  # noqa: E402

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def git(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True)


def new_repo(base: Path) -> Path:
    repo = base / "repo"
    repo.mkdir(parents=True)
    assert git(repo, "init", "-q", "-b", "main").returncode == 0
    git(repo, "-c", "user.email=t@example", "-c", "user.name=t", "commit", "-q", "--allow-empty", "-m", "init")
    return repo


def synthetic_key() -> str:
    # только синтетический ключ (решающий опыт A-03); никогда не коммитится в origin
    return "token = " + '"' + "ghp_" + "a" * 36 + '"\n'


def main() -> int:
    base = Path(tempfile.mkdtemp(prefix="published-scan-"))
    repo = new_repo(base)

    # 1. tracked-секрет в runs/ (git add -f) — ловится вторым проходом
    (repo / "runs" / "exp-x").mkdir(parents=True)
    (repo / "runs" / "exp-x" / "log.txt").write_text(synthetic_key(), encoding="utf-8")
    git(repo, "add", "-f", "runs/exp-x/log.txt")
    problems, report = hs.tracked_scan(repo)
    check(len(problems) == 1 and "[tracked]" in problems[0],
          f"tracked-секрет в runs/ ловится 1/1 (найдено {len(problems)})")
    check(report.get("scanned") == 1, f"отчёт: scanned=1 (получено {report.get('scanned')})")

    # 2. untracked-секрет в runs/ — НЕ в published-скане (контракт: скан отслеживаемых)
    (repo / "runs" / "exp-y").mkdir(parents=True)
    (repo / "runs" / "exp-y" / "draft.txt").write_text(synthetic_key(), encoding="utf-8")
    problems2, _ = hs.tracked_scan(repo)
    check(len(problems2) == 1, f"untracked в runs/ не входит в published-скан (найдено {len(problems2)})")

    # 3. нет .git — второй проход не состоится, без проблем и без падения
    plain = base / "plain"
    plain.mkdir()
    (plain / "leak.md").write_text(synthetic_key(), encoding="utf-8")
    problems3, report3 = hs.tracked_scan(plain)
    check(problems3 == [] and "na" in report3,
          f"нет .git: проход не состоялся, na-причина (получено {problems3} {report3.get('na', '')[:20]})")

    # 4. git сломан на дереве с .git — проблема (fail-closed, не вакуумный PASS)
    real_run = subprocess.run
    def broken_run(*args, **kwargs):
        return subprocess.CompletedProcess(args[0], returncode=128, stdout=b"", stderr=b"boom")
    hs.subprocess.run = broken_run
    try:
        problems4, _ = hs.tracked_scan(repo)
    finally:
        hs.subprocess.run = real_run
    check(len(problems4) == 1 and "published-scan" in problems4[0],
          f"git сломан: fail-closed проблема (получено {problems4[:1]})")

    # 5. parts/ tracked — исключён с причиной (счётчик), не красит
    (repo / "parts" / "sub").mkdir(parents=True)
    (repo / "parts" / "sub" / "README.md").write_text(synthetic_key(), encoding="utf-8")
    git(repo, "add", "-f", "parts/sub/README.md")
    problems5, report5 = hs.tracked_scan(repo)
    check(len(problems5) == 1 and report5.get("skipped_parts") == 1,
          f"parts/ исключён с причиной: skipped_parts=1 (получено {report5.get('skipped_parts')}, проблем {len(problems5)})")

    # 6. дедупликация: tracked-секрет в обычном каталоге красится ОДИН раз (два прохода)
    (repo / "docs").mkdir()
    (repo / "docs" / "note.md").write_text(synthetic_key(), encoding="utf-8")
    git(repo, "add", "-f", "docs/note.md")
    total = hs.gate_secrets(repo)
    note_hits = [p for p in total if p.startswith("docs/note.md")]
    check(len(note_hits) == 1, f"дедуп: docs/note.md ровно 1 проблема (получено {len(note_hits)})")

    # 7. пустой tracked-набор (repo без файлов) — 0 проблем, счётчик 0, без падения
    empty = new_repo(base / "e")
    problems7, report7 = hs.tracked_scan(empty)
    check(problems7 == [] and report7.get("tracked") == 0,
          f"пустой tracked-набор: 0 проблем, tracked=0 (получено {report7.get('tracked')})")

    # 8. tracked-файл не-текстового расширения — пропущен со счётчиком
    # (в repo остаётся секрет из п.1 — проверяем только отсутствие находки в blob.bin)
    (repo / "blob.bin").write_bytes(synthetic_key().encode("utf-8"))
    git(repo, "add", "-f", "blob.bin")
    _p8, report8 = hs.tracked_scan(repo)
    check(all(not p.startswith("blob.bin") for p in _p8) and report8.get("skipped_filtered") == 1,
          f"не-текстовый tracked пропущен со счётчиком (получено {report8.get('skipped_filtered')}, {len(_p8)} проблем)")

    # 9. tracked-файл >1МБ — пропущен со счётчиком
    (repo / "big.txt").write_text(synthetic_key() + "x" * 1_100_000, encoding="utf-8")
    git(repo, "add", "-f", "big.txt")
    _p9, report9 = hs.tracked_scan(repo)
    check(report9.get("skipped_filtered") == 2,
          f">1МБ tracked пропущен со счётчиком (получено {report9.get('skipped_filtered')})")

    # 10. решающий опыт через гейт: tracked-секрет в runs/ ловится gate_secrets (1/1)
    total10 = hs.gate_secrets(repo)
    run_hits = [p for p in total10 if p.startswith("runs/exp-x/log.txt")]
    check(len(run_hits) == 1 and "[tracked]" in run_hits[0],
          f"решающий опыт: гейт ловит tracked-секрет в runs/ 1/1 (найдено {len(run_hits)})")

    shutil.rmtree(base, ignore_errors=True)

    failed = [message for ok, message in RESULTS if not ok]
    for ok, message in RESULTS:
        print(f"[{'ok' if ok else 'FAIL'}] {message}")
    print(f"проверок: {len(RESULTS)} | провалов: {len(failed)}")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
