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

    # --- J-05b (T-030): новые паттерны, TEXT_EXT, allowlist ---

    # 11. RED: github_pat_ в temp-файле → проблема с pattern_id
    (repo / "docs" / "pat.md").write_text("token = github_pat_" + "A1b2" * 8 + "\n", encoding="utf-8")
    git(repo, "add", "-f", "docs/pat.md")
    total11 = hs.gate_secrets(repo)
    pat_hits = [p for p in total11 if p.startswith("docs/pat.md")]
    check(len(pat_hits) == 1 and "github_pat_fine" in pat_hits[0],
          f"J-05b RED github_pat_: пойман с id (найдено {len(pat_hits)}: {pat_hits[:1]})")

    # 12. RED: .jsonl с AKIA — новое расширение TEXT_EXT ловится первым проходом
    (repo / "docs" / "events.jsonl").write_text('AKIA' + 'IOSFODNN7EXAMPLE' + '\n', encoding="utf-8")
    git(repo, "add", "-f", "docs/events.jsonl")
    total12 = hs.gate_secrets(repo)
    j_hits = [p for p in total12 if p.startswith("docs/events.jsonl")]
    check(len(j_hits) == 1 and "aws_key" in j_hits[0],
          f"J-05b RED .jsonl+AKIA: пойман (найдено {len(j_hits)}: {j_hits[:1]})")

    # 13. RED: .log в runs/ с PRIVATE KEY — ловится tracked-проходом (SKIP_DIRS первого)
    (repo / "runs" / "exp-z").mkdir(parents=True, exist_ok=True)
    (repo / "runs" / "exp-z" / "trace.log").write_text(
        "-----BEGIN RSA PRIVATE KEY-----\nMIIBOg==\n", encoding="utf-8")
    git(repo, "add", "-f", "runs/exp-z/trace.log")
    total13 = hs.gate_secrets(repo)
    log_hits = [p for p in total13 if p.startswith("runs/exp-z/trace.log")]
    check(len(log_hits) == 1 and "[tracked]" in log_hits[0] and "private_key" in log_hits[0],
          f"J-05b RED runs/*.log PRIVATE KEY: пойман tracked-проходом (найдено {len(log_hits)}: {log_hits[:1]})")

    # 14. GREEN: slug вида sk-… в research/hn-reports/ — allowlist provider_key, чисто
    (repo / "research" / "hn-reports").mkdir(parents=True, exist_ok=True)
    slug = "sk-" + "article" * 4 + "title"  # имитация slug из внешнего корпуса
    (repo / "research" / "hn-reports" / "idx.json").write_text(
        f'"{slug}-' + "a" * 20 + '"\n', encoding="utf-8")
    git(repo, "add", "-f", "research/hn-reports/idx.json")
    total14 = hs.gate_secrets(repo)
    slug_hits = [p for p in total14 if "hn-reports" in p]
    check(slug_hits == [],
          f"J-05b GREEN slug в research/hn-reports/: чисто (проблем {slug_hits[:2]})")

    # 15. GREEN: секрет-подобная строка в tests/ — allowlist "*", чисто
    (repo / "tests").mkdir(exist_ok=True)
    (repo / "tests" / "fixture.py").write_text(synthetic_key(), encoding="utf-8")
    git(repo, "add", "-f", "tests/fixture.py")
    total15 = hs.gate_secrets(repo)
    fix_hits = [p for p in total15 if p.startswith("tests/fixture.py")]
    check(fix_hits == [],
          f"J-05b GREEN файл в tests/: чисто (проблем {fix_hits[:2]})")

    # 16. RED-контроль к GREEN: тот же slug ВНЕ allowlist-зоны — ловится
    (repo / "docs" / "slug.md").write_text(f"{slug}-" + "a" * 20 + "\n", encoding="utf-8")
    git(repo, "add", "-f", "docs/slug.md")
    total16 = hs.gate_secrets(repo)
    out_hits = [p for p in total16 if p.startswith("docs/slug.md")]
    check(len(out_hits) == 1 and "provider_key" in out_hits[0],
          f"J-05b RED-контроль slug вне allowlist: пойман (найдено {len(out_hits)}: {out_hits[:1]})")

    # --- T-037: покрытие pattern_id (10 новых + generic_secret + evm_key) ---
    # Инъекции в docs/ (вне allowlist); токены голые, без keyword-контекста —
    # иначе generic_secret (раньше в dict) перехватит id.

    j05b_cases = [
        ("gh.txt", "gho_" + "a1" * 18, "gh_token"),          # gho_ + 36
        ("gl.txt", "glpat-" + "B2c3" * 6, "gitlab_pat"),       # glpat- + 24
        ("gapi.txt", "AIza" + "Xy9_" * 8 + "Xy9", "google_api"),  # AIza + 35
        ("xapp.txt", "xapp-1-" + "Ab3" * 5, "slack_app"),      # xapp- + 19
        ("shp.txt", "shpat_" + "Zz9" * 7, "shopify_token"),    # shpat_ + 21
        ("do.txt", "dop_v1_" + "ab" * 32, "do_token"),         # dop_v1_ + 64 hex
        ("sg.txt", "SG." + "aB3" * 6 + "." + "xY9" * 6, "sendgrid"),
        ("npm.txt", "npm_" + "Qw7" * 11, "npm_token"),         # npm_ + 33
        ("pypi.txt", "pypi-" + "Ag8" * 7, "pypi_token"),       # pypi- + 21
        ("age.txt", "age1" + "qpzry9x8" * 7, "age_key"),       # age1 + 56 bech32
        ("evm.txt", "0x" + "f" * 64, "evm_key"),
        ("gen.txt", 'api_key = "' + "s3cr3t-" * 3 + '"', "generic_secret"),
    ]
    for fname, payload, pid in j05b_cases:
        (repo / "docs" / fname).write_text("leak: " + payload + "\n", encoding="utf-8")
        git(repo, "add", "-f", f"docs/{fname}")
        hits = [p for p in hs.gate_secrets(repo) if p.startswith(f"docs/{fname}")]
        check(len(hits) == 1 and f"({pid})" in hits[0],
              f"T-037 RED {pid}: пойман (найдено {len(hits)}: {hits[:1]})")

    # --- T-037: граничные кейсы длины (квант±1) ---
    boundary = [
        # (fname, payload, expected_id or None)
        ("b1.txt", "github_pat_" + "A" * 22, "github_pat_fine"),   # ровно 22 → RED
        ("b2.txt", "github_pat_" + "A" * 21, None),                  # 21 → GREEN
        ("b3.txt", "ghp_" + "a" * 20, "github_pat_legacy"),          # ровно 20 → RED
        ("b4.txt", "ghp_" + "a" * 19, None),                         # 19 → GREEN
        ("b5.txt", "sk-" + "short", None),                           # provider_key короткий → GREEN
        ("b6.txt", "glpat-" + "x" * 19, None),                       # glpat- 19 < 20 → GREEN
        ("b7.txt", "glpat-" + "x" * 20, "gitlab_pat"),               # ровно 20 → RED
        ("b8.txt", "age1" + "q" * 49, None),                          # bech32 49 < 50 → GREEN
        ("b9.txt", "age1" + "q" * 50, "age_key"),                     # ровно 50 → RED
    ]
    for fname, payload, pid in boundary:
        (repo / "docs" / fname).write_text("note " + payload + " end\n", encoding="utf-8")
        git(repo, "add", "-f", f"docs/{fname}")
        hits = [p for p in hs.gate_secrets(repo) if p.startswith(f"docs/{fname}")]
        if pid is None:
            check(hits == [], f"T-037 GREEN {fname} ({payload[:20]}…): чисто (получено {hits[:1]})")
        else:
            check(len(hits) == 1 and f"({pid})" in hits[0],
                  f"T-037 RED {pid} {fname}: пойман (найдено {len(hits)}: {hits[:1]})")

    shutil.rmtree(base, ignore_errors=True)

    failed = [message for ok, message in RESULTS if not ok]
    for ok, message in RESULTS:
        print(f"[{'ok' if ok else 'FAIL'}] {message}")
    print(f"проверок: {len(RESULTS)} | провалов: {len(failed)}")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
