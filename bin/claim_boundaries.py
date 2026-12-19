"""claim_boundaries — T-401 / F-05: boundary claims must carry verified-on.

Каждое граничное утверждение в lab/boundary-claims.json обязано:
  * иметь непустой список verified-on из WSL-root | Windows-uid | CI-Linux;
  * ссылаться на существующие evidence-файлы;
  * не быть пустым набором (empty: FAIL, N/A не зелёный).

    python bin/claim_boundaries.py --check
    python bin/claim_boundaries.py --check --file path.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / "lab" / "boundary-claims.json"
ALLOWED = ("WSL-root", "Windows-uid", "CI-Linux")
SCHEMA = "herness.boundary-claims.r1"


def validate(path: Path = DEFAULT, root: Path = ROOT) -> tuple[list[str], int]:
    errors: list[str] = []
    count = 0
    if not path.is_file():
        return ["boundary claims: файла нет"], 0
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"boundary claims: не читается ({type(exc).__name__}: {exc})"], 0
    if data.get("schema") != SCHEMA:
        errors.append(f"boundary claims: неизвестная schema {data.get('schema')!r}")
    claims = data.get("claims")
    if not isinstance(claims, list) or not claims:
        errors.append("boundary claims: пустой список (empty: FAIL, не N/A)")
        return errors, 0
    seen: set[str] = set()
    for index, claim in enumerate(claims, 1):
        if not isinstance(claim, dict):
            errors.append(f"boundary claims[{index}]: не объект")
            continue
        cid = str(claim.get("id") or f"#{index}")
        if cid in seen:
            errors.append(f"{cid}: повтор id")
        seen.add(cid)
        values = claim.get("verified-on")
        if not isinstance(values, list) or not values:
            errors.append(f"{cid}: нет verified-on (WSL-root | Windows-uid | CI-Linux)")
        else:
            for value in values:
                if value not in ALLOWED:
                    errors.append(f"{cid}: неизвестный verified-on {value!r}; допустимо {ALLOWED}")
        evidence = claim.get("evidence")
        if not isinstance(evidence, list) or not evidence:
            errors.append(f"{cid}: нет evidence")
        else:
            for ref in evidence:
                candidate = (root / str(ref))
                if not candidate.is_file():
                    errors.append(f"{cid}: evidence не найден — {ref}")
        count += 1
    return errors, count


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="T-401 boundary claims / verified-on check")
    parser.add_argument("--check", action="store_true", help="проверить реестр (по умолчанию)")
    parser.add_argument("--file", default=str(DEFAULT))
    args = parser.parse_args(argv if argv is not None else sys.argv[1:])
    path = Path(args.file)
    if not path.is_absolute():
        path = ROOT / path
    errors, count = validate(path)
    if errors:
        for error in errors:
            print(f"[FAIL] {error}")
        print(f"boundary claims: {count} проверено; провалов: {len(errors)}")
        return 1
    if count == 0:
        print("[FAIL] boundary claims: пусто")
        return 1
    print(f"[ok] boundary claims: {count}; verified-on обязателен и валиден (WSL-root | Windows-uid | CI-Linux)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
