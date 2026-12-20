"""verification_record — машиночитаемый паспорт проверки (E-0102, атлас F61/F62).

Паспорт прикрепляется к closure-артефакту и фиксирует условия, в которых проверка
фактически выполнялась: commit, версии интерпретатора и toolchain, живые числа
(claims/prereg/seals/manifest), дату генерации. Сам паспорт запечатан собственным
sha256 по каноническому JSON (self-seal).

    python bin/verification_record.py build --artifact research/outputs/X-CLOSURE.txt \
        --claim C-0373 --experiment E-0102
    python bin/verification_record.py check research/outputs/X-CLOSURE.verification-record.json
    python bin/verification_record.py check-all

check-all: найти паспорта для всех closure-claims CLAIMS.md с датой не раньше
RECORD_CUTOVER и провалидировать их (fail-closed: отсутствие паспорта — провал).

check_artifacts (E-0102): для closure-claims с датой не раньше 04.12.2026 паспорт
обязателен и обязан быть валиден; более старые claims остаются валидны без него.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLAIMS = ROOT / "CLAIMS.md"
RECORD_SUFFIX = ".verification-record.json"
RECORD_CUTOVER = (2026, 12, 4)
REQUIRED_KEYS = ("schema", "artifact", "claim", "experiment", "commit",
                 "generated_at", "interpreter", "toolchain", "controls",
                 "artifact_sha256", "control_status", "record_sha256")


def canonical(obj: object) -> bytes:
    """Канонический JSON: отсортированные ключи, без пробелов, UTF-8."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def sha256_hex(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def git_output(args: list[str]) -> str:
    """git-команда в репозитории; при dubious ownership — повтор с safe.directory."""
    merged = subprocess.run(["git"] + args, cwd=str(ROOT), capture_output=True,
                            text=True, encoding="utf-8", timeout=60)
    if merged.returncode == 0:
        return merged.stdout.strip()
    env = dict(os.environ)
    count = int(env.get("GIT_CONFIG_COUNT", "0"))
    env["GIT_CONFIG_COUNT"] = str(count + 1)
    env[f"GIT_CONFIG_KEY_{count}"] = "safe.directory"
    env[f"GIT_CONFIG_VALUE_{count}"] = str(ROOT)
    retried = subprocess.run(["git"] + args, cwd=str(ROOT), capture_output=True,
                             text=True, encoding="utf-8", timeout=60, env=env)
    if retried.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} не выполнился: {retried.stderr.strip()[:120]}")
    return retried.stdout.strip()


def head_commit() -> str:
    return git_output(["rev-parse", "HEAD"])


def collect_controls() -> dict:
    """Живые числа дерева: counts по CLAIMS/prereg/manifest/seals/registry."""
    claims_total = 0
    for line in CLAIMS.read_text(encoding="utf-8").splitlines():
        if line.startswith("| C-") and not line.startswith("| ---"):
            claims_total += 1
    prereg_total = sum(1 for _ in (ROOT / "lab" / "prereg").glob("*.json"))
    manifest = json.loads((ROOT / "tests" / "test-manifest.json").read_text(encoding="utf-8"))
    manifest_python = len(manifest.get("python", []))
    manifest_rust = len(manifest.get("rust", []))
    seals_total = sum(1 for _ in (ROOT / "lab" / "prereg").glob("*.sha256"))
    registry = json.loads((ROOT / "lab" / "registry.json").read_text(encoding="utf-8"))
    experiments = registry.get("experiments", registry if isinstance(registry, list) else [])
    return {
        "claims_total": claims_total,
        "prereg_total": prereg_total,
        "seals_total": seals_total,
        "manifest_python": manifest_python,
        "manifest_rust": manifest_rust,
        "experiments_registered": len(experiments),
    }


def collect_controls_truth() -> tuple[dict, str]:
    """Collect every control independently; failure is UNKNOWN, never 0."""
    try:
        return collect_controls(), "VERIFIED"
    except Exception:
        return {}, "UNKNOWN"


def build(artifact: str, claim: str, experiment: str) -> dict:
    artifact_path = (ROOT / artifact).resolve()
    if not artifact_path.is_file():
        raise RuntimeError(f"артефакт не найден: {artifact}")
    try:
        git_version = git_output(["--version"])
        commit = head_commit()
    except RuntimeError as exc:
        raise RuntimeError(f"toolchain недоступен (fail-closed): {exc}") from exc
    controls, control_status = collect_controls_truth()
    record = {
        "schema": "verification-record-v2",
        "artifact": artifact.replace("\\", "/"),
        "claim": claim,
        "experiment": experiment,
        "commit": commit,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "interpreter": {
            "implementation": platform.python_implementation(),
            "version": platform.python_version(),
            "platform": platform.platform(),
        },
        "toolchain": {"git": git_version},
        "controls": controls,
        "control_status": control_status,
        "artifact_sha256": hashlib.sha256(artifact_path.read_bytes()).hexdigest(),
    }
    record["record_sha256"] = sha256_hex(canonical(
        {k: v for k, v in record.items() if k != "record_sha256"}))
    return record


def record_path_for(artifact: str) -> Path:
    """Паспорт живёт рядом с артефактом: <stem>.verification-record.json."""
    path = (ROOT / artifact).resolve()
    return path.with_name(path.stem + RECORD_SUFFIX)


def validate(record: dict) -> list[str]:
    """Структурная валидация паспорта; список проблем (пуст = валиден)."""
    problems: list[str] = []
    for key in REQUIRED_KEYS:
        if key not in record:
            problems.append(f"нет обязательного поля {key}")
    if record.get("schema") != "verification-record-v2":
        problems.append(f"schema не verification-record-v2 (исторические v1 не переписаны): {record.get('schema')!r}")
    digest = record.get("record_sha256")
    if isinstance(digest, str):
        recomputed = sha256_hex(canonical(
            {k: v for k, v in record.items() if k != "record_sha256"}))
        if digest != recomputed:
            problems.append("record_sha256 не сходится (паспорт изменён после запечатывания)")
    artifact = record.get("artifact")
    if isinstance(artifact, str) and not (ROOT / artifact).is_file():
        problems.append(f"артефакт паспорта не найден: {artifact}")
    if isinstance(artifact, str) and Path(artifact).is_absolute():
        problems.append("путь артефакта не переносимый")
    if not isinstance(record.get("artifact_sha256"), str) or not re.fullmatch(r"[0-9a-f]{64}", record["artifact_sha256"]):
        problems.append("artifact_sha256 отсутствует или не sha256")
    elif isinstance(artifact, str) and (ROOT / artifact).is_file():
        try:
            actual = hashlib.sha256((ROOT / artifact).read_bytes()).hexdigest()
            if actual != record["artifact_sha256"]:
                problems.append("artifact_sha256 не совпадает с содержимым")
        except OSError:
            problems.append("артефакт не читается")
    if record.get("control_status") not in ("VERIFIED", "UNKNOWN"):
        problems.append("control_status не VERIFIED/UNKNOWN")
    elif record.get("control_status") != "VERIFIED":
        problems.append("controls UNKNOWN: не считаются наблюдёнными")
    if not re.fullmatch(r"[0-9a-f]{40}", str(record.get("commit", ""))):
        problems.append("commit не выглядит как полный sha")
    for group, fields in (("interpreter", ("implementation", "version", "platform")),
                          ("toolchain", ("git",))):
        value = record.get(group)
        if not isinstance(value, dict):
            problems.append(f"{group} не объект")
        else:
            for field in fields:
                if not value.get(field):
                    problems.append(f"{group}.{field} пуст")
    controls = record.get("controls")
    if not isinstance(controls, dict) or not controls:
        problems.append("controls пуст или не объект")
    elif not all(isinstance(v, int) and v >= 0 for v in controls.values()):
        problems.append("controls содержит нецелые/отрицательные значения")
    return problems


def check(path: str) -> int:
    record_file = Path(path)
    if not record_file.is_absolute():
        record_file = ROOT / record_file
    if not record_file.is_file():
        print(f"[FAIL] паспорт не найден: {path}")
        return 1
    try:
        record = json.loads(record_file.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"[FAIL] паспорт не читается: {exc}")
        return 1
    problems = validate(record)
    if problems:
        for problem in problems:
            print(f"[FAIL] {record_file.name}: {problem}")
        return 1
    print(f"[ok] паспорт {record_file.name}: schema/commit/interpreter/controls, "
          f"self-seal {record.get('record_sha256', '')[:15]}…")
    return 0


def closure_claims_after_cutover() -> list[dict]:
    """Closure-claims CLAIMS.md с датой не раньше RECORD_CUTOVER."""
    rows: list[dict] = []
    for line in CLAIMS.read_text(encoding="utf-8").splitlines():
        if not line.startswith("| C-"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 6:
            continue
        claim_id, artifact, date = cells[0], cells[4], cells[5]
        if "CLOSURE" not in artifact:
            continue
        parts = date.split(".")
        if len(parts) != 3:
            continue
        try:
            parsed = (int(parts[2]), int(parts[1]), int(parts[0]))
        except ValueError:
            continue
        if parsed >= RECORD_CUTOVER:
            rows.append({"id": claim_id, "artifact": artifact})
    return rows


def check_all() -> int:
    rows = closure_claims_after_cutover()
    if not rows:
        print("[FAIL] нет closure-claims после cutover — нечему проверять паспорта")
        return 1
    failed = 0
    for row in rows:
        path = record_path_for(row["artifact"])
        if not path.is_file():
            print(f"[FAIL] {row['id']}: нет паспорта {path.name}")
            failed += 1
            continue
        if check(str(path.relative_to(ROOT))) != 0:
            failed += 1
    print(f"паспортов: {len(rows)}; провалов: {failed}")
    return 0 if failed == 0 else 1


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    if argv[0] == "check-all":
        return check_all()
    if argv[0] == "check" and len(argv) == 2:
        return check(argv[1])
    if argv[0] == "build":
        artifact = claim = experiment = None
        out = None
        rest = argv[1:]
        i = 0
        while i < len(rest):
            if rest[i] == "--artifact" and i + 1 < len(rest):
                artifact = rest[i + 1]
                i += 2
            elif rest[i] == "--claim" and i + 1 < len(rest):
                claim = rest[i + 1]
                i += 2
            elif rest[i] == "--experiment" and i + 1 < len(rest):
                experiment = rest[i + 1]
                i += 2
            elif rest[i] == "--out" and i + 1 < len(rest):
                out = rest[i + 1]
                i += 2
            else:
                print(f"неизвестный аргумент {rest[i]}", file=sys.stderr)
                return 2
        if not (artifact and claim and experiment):
            print("build требует --artifact, --claim, --experiment", file=sys.stderr)
            return 2
        try:
            record = build(artifact, claim, experiment)
        except RuntimeError as exc:
            print(f"[FAIL] {exc}")
            return 1
        target = Path(out) if out else record_path_for(artifact)
        if not target.is_absolute():
            target = ROOT / target
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n",
                          encoding="utf-8")
        try:
            shown = target.relative_to(ROOT).as_posix()
        except ValueError:
            shown = str(target)
        print(f"[ok] паспорт записан: {shown} "
              f"({record['record_sha256'][:15]}…)")
        return 0
    print("неизвестная команда", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
