#!/usr/bin/env python3
"""claims_replay — опора как цитата: тройка (путь, строка, подстрока), сверяемая по журналу (E-0126 CLAIM-REPLAY-R1).

Код-ревью ядра 04.12 подтвердило F10: claim_anchor = пересечение токенов
(loopmod.rs:1822) — любой специфичный токен ответа, встретившийся в любом
результате, делает DONE «опёршимся»; путь:строка — лишь третий канал
(referenced_anchor :1897), точная подстрока не проверяется нигде. Модель
может назвать верный источник и переврать содержание строки — вердикт
будет anchored. Прибор превращает слепоту в число: replay_verified_fraction
= (случаи корпуса, чья цитата сверяется по журналу) / (случаи с заявленной
цитатой). На токен-семантике baseline дробь < 1 обязательна: misquoted-
случаи принимаются токенами и отвергаются цитатой — лесть опоры снята
числом, а не обещанием.

Прибор судит СТАТИЧЕСКУЮ поверхность механизма и корпус (fail-closed):
  - core-rs/src/loopmod.rs: fn claim_citation (парсер тройки из DONE),
    вердикты claim/misquoted и claim/unanchored в DONE-контуре и
    derive_status, sha256-хвост read («sha256:{}» в обеих ветках хвоста),
    промпт DONE требует точную подстроку из строки;
  - tests/test-manifest.json: suite test_claims_replay.py зарегистрирован;
  - lab/oracle/cases.json: citation-случаи трёх классов (citation-verified /
    citation-misquoted / citation-no-citation) + citation-unread; модель
    bin/oracle_anchor.py (parse_citations/citation_verdict) синхронна
    рантайму: каждый случай обязан дать предписанный вердикт;
  - рядом с replay-дробью печатаются anchored и strict claims-coverage
    (research/claims-coverage.json, знаменатели явные): anchored о форме
    полей, strict об «нельзя придумать», replay — о значении цитаты.

Область прибора (J-01/ADR-0063): domain: claims; quantifier: ∀; empty: FAIL
(нет loopmod.rs, нет манифеста, нет корпуса, нет citation-случаев какого-то
класса, нет claims-coverage — провал, не вакуумный PASS; знаменатели
печатаются явно; replay_verified_fraction = 1 на корпусе с misquoted-
случаями — провал: дробь обязана отличать вердикты).

    python bin/claims_replay.py                # живое дерево
    python bin/claims_replay.py --root TMP     # мутанты на копиях
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

LOOPMOD_REL = "core-rs/src/loopmod.rs"
MANIFEST_REL = "tests/test-manifest.json"
CASES_REL = "lab/oracle/cases.json"
COVERAGE_REL = "research/claims-coverage.json"

# Статическая поверхность механизма в loopmod.rs: маркер → почему обязателен.
MARKERS: tuple[tuple[str, str], ...] = (
    ("fn claim_citation(", "парсер тройки (путь, строка, подстрока) из DONE"),
    ("claim/misquoted", "вердикт «перевранная строка» в журнале и статусах"),
    ("claim/unanchored", "вердикт «нет сверяемой цитаты» в журнале и статусах"),
    ("sha256:{}", "хеш содержания в хвосте read: цитата связана с файлом"),
    ("точную подстроку", "промпт DONE требует цитату, а не только путь:строку"),
)

# Классы корпуса и предписанные вердикты модели (синхронной рантайму).
EXPECTED_VERDICTS: dict[str, str | None] = {
    "citation-verified": "anchored",
    "citation-misquoted": "misquoted",
    "citation-no-citation": None,
    "citation-unread": None,
}


def main(root: Path) -> int:
    problems: list[str] = []

    # 1. Механизм в loopmod.rs: каждый маркер обязателен (fail-closed).
    loopmod_path = root / LOOPMOD_REL
    if not loopmod_path.exists():
        print(f"FAIL: {LOOPMOD_REL} отсутствует — прибор не может судить (fail-closed)")
        return 1
    source = loopmod_path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    for marker, why in MARKERS:
        if marker not in source:
            problems.append(f"механизма нет: «{marker}» не найден ({why})")

    # 2. Манифест знает suite: без записи контур не един.
    manifest_path = root / MANIFEST_REL
    if not manifest_path.exists():
        print(f"FAIL: {MANIFEST_REL} отсутствует — прибор не может судить (fail-closed)")
        return 1
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"FAIL: {MANIFEST_REL} не прочитан: {exc}")
        return 1
    entry = next((e for e in manifest.get("python", []) if e.get("id") == "test_claims_replay.py"),
                 None)
    if entry is None or entry.get("runner") != "custom-main" or entry.get("minimum_checks") != 6:
        problems.append("манифест не знает suite test_claims_replay.py "
                        "(runner custom-main, minimum_checks 6)")

    # 3. Модель, синхронная рантайму: импорт ленивый, отсутствие — провал.
    try:
        from bin.oracle_anchor import citation_verdict, parse_citations
    except Exception as exc:  # noqa: BLE001 — модель обязана существовать
        print(f"FAIL: модель цитаты в bin/oracle_anchor.py недоступна: {type(exc).__name__}: {exc}")
        return 1

    # 4. Корпус: citation-случаи всех классов, каждый даёт предписанный вердикт.
    cases_path = root / CASES_REL
    if not cases_path.exists():
        print(f"FAIL: {CASES_REL} отсутствует — прибор не может судить (fail-closed)")
        return 1
    try:
        cases = json.loads(cases_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"FAIL: {CASES_REL} не прочитан: {exc}")
        return 1
    citation = [c for c in cases if str(c.get("kind", "")).startswith("citation-")]
    by_class: dict[str, list[dict]] = {}
    for case in citation:
        by_class.setdefault(str(case["kind"]), []).append(case)
    for kind in EXPECTED_VERDICTS:
        if not by_class.get(kind):
            problems.append(f"корпус слеп: случаев класса {kind} нет")
    claimed = 0
    verified = 0
    for kind, group in sorted(by_class.items()):
        expected = EXPECTED_VERDICTS.get(kind)
        for case in group:
            pairs = [(str(case.get("call", "")), str(case.get("result", "")))]
            has_citation = bool(parse_citations(str(case["answer"])))
            verdict = citation_verdict(str(case["answer"]), pairs)
            if expected is not None and verdict != expected:
                problems.append(f"случай {case['id']}: предписан {expected!r}, модель дала "
                                f"{verdict!r} — модель разошлась с рантаймом")
            if expected is None and verdict is not None:
                problems.append(f"случай {case['id']}: предписано «нет вердикта», модель дала "
                                f"{verdict!r}")
            if has_citation:
                claimed += 1
                if verdict == "anchored":
                    verified += 1

    # 5. replay_verified_fraction: знаменатель явный; misquoted без сверки — число < 1.
    if claimed == 0:
        problems.append("заявленных цитат нет: дробь не определена (fail-closed, не 0/0)")
        replay = 0.0
    else:
        replay = verified / claimed
    if by_class.get("citation-misquoted") and replay >= 1.0:
        problems.append("replay_verified_fraction = 1 при живых misquoted-случаях: "
                        "дробь обязана отличать вердикты (лесть снята числом)")

    # 6. Рядом с дробью — anchored и strict claims-coverage (знаменатели явные).
    coverage_path = root / COVERAGE_REL
    if not coverage_path.exists():
        print(f"FAIL: {COVERAGE_REL} отсутствует — прибор не может судить (fail-closed)")
        return 1
    try:
        coverage = json.loads(coverage_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"FAIL: {COVERAGE_REL} не прочитан: {exc}")
        return 1
    total = int(coverage.get("total", 0))
    closed = int(coverage.get("closed", 0))
    strict_closed = int(coverage.get("strict_closed", 0))
    anchored_value = float(coverage.get("coverage", 0.0))
    strict_value = float(coverage.get("strict_coverage", 0.0))
    if total <= 0:
        problems.append("claims-coverage пуст: знаменатель 0 (fail-closed)")

    print(f"claims_replay: anchored={anchored_value:.3f} ({closed}/{total}) "
          f"strict={strict_value:.3f} ({strict_closed}/{total}) "
          f"replay_verified_fraction={replay:.3f} ({verified}/{claimed})")
    print("классы корпуса: " + ", ".join(f"{kind}={len(group)}"
                                         for kind, group in sorted(by_class.items())))
    if problems:
        for problem in problems:
            print(f"FAIL: {problem}")
        return 1
    print("Вердикт: PASS")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="опора как цитата (E-0126 CLAIM-REPLAY-R1)")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    sys.exit(main(parser.parse_args().root))
