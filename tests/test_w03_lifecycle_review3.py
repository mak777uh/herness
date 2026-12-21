"""E-0070: balanced W03 lifecycle oracle and acceptance-bypass metakontrol.

Production is unchanged. Each invalid stream is otherwise a valid call→result→step
lifecycle, so removing its guard must produce both an empty helper and acceptance PASS.
"""

from __future__ import annotations

import inspect
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from bin import accept, repo_digest, seal as method_seal  # noqa: E402
from test_accept import journal_bytes  # noqa: E402

CASES: list[tuple[str, callable]] = []

WRONG_FIRST = [
    "note перед", "run/start task: x", "tool/call read a",
    "tool/result ok a", "step 1, потрачено 0", "run/end готово",
]
DUPLICATE_END = [
    "run/start task: x", "tool/call read a", "tool/result ok a",
    "step 1, потрачено 0", "run/end готово", "run/end снова",
]
AFTER_END = [
    "run/start task: x", "tool/call read a", "tool/result ok a",
    "step 1, потрачено 0", "run/end готово", "note после",
]
NO_END = [
    "run/start task: x", "tool/call read a", "tool/result ok a",
    "step 1, потрачено 0",
]
VALID = [
    "run/start task: x", "tool/call read a", "tool/result ok a",
    "step 1, потрачено 0", "tool/call read b", "tool/result ok b",
    "step 2, потрачено 0", "run/end готово",
]

FIRST_GUARD = (
    'if evs[0][0] != "run/start":\n'
    '        problems.append(f"первое событие {evs[0][0]}, а не run/start")'
)
END_GUARDS = (
    '        if ended:\n'
    '            problems.append(f"событие {kind} после run/end")\n'
    '        if kind == "run/end":\n'
    '            if ended:\n'
    '                problems.append("повторный run/end")\n'
    '            ended = True'
)
AFTER_END_GUARD = (
    '        if ended:\n'
    '            problems.append(f"событие {kind} после run/end")'
)


def case(name: str):
    def wrap(fn):
        CASES.append((name, fn))
        return fn
    return wrap


def event_pairs(lines: list[str]) -> list[tuple[str, str]]:
    return [tuple(line.partition(" ")[::2]) for line in lines]


def records(lines: list[str]):
    return accept.parse_journal(journal_bytes(lines))[0]


def lifecycle_problems(lines: list[str]) -> list[str]:
    return accept.tool_pairing_problems(accept.events(records(lines)))


def done_criteria() -> dict:
    return {
        "task": "x", "require_status": "done-без-опоры", "max_steps": 8,
        "max_allowance": 0.001, "require_commit": True,
    }


def assert_exact(lines: list[str], diagnostic: str) -> None:
    problems = lifecycle_problems(lines)
    assert diagnostic in problems, (diagnostic, problems)
    ok, rows = accept.check(done_criteria(), records(lines))
    assert not ok, rows


def mutated_pairing(old: str, new: str):
    source = inspect.getsource(accept.tool_pairing_problems)
    assert old in source, "metakontrol не нашёл production-ветку"
    namespace: dict = {}
    exec(source.replace(old, new, 1), namespace)  # noqa: S102 - in-memory mutation
    return namespace["tool_pairing_problems"]


def acceptance_with_pairing(lines: list[str], pairing) -> bool:
    original = accept.tool_pairing_problems
    try:
        accept.tool_pairing_problems = pairing
        ok, rows = accept.check(done_criteria(), records(lines))
        assert ok, rows
        return True
    finally:
        accept.tool_pairing_problems = original


@case("review3 balanced wrong-first is rejected")
def _():
    assert_exact(WRONG_FIRST, "первое событие note, а не run/start")


@case("review3 wrong-first guard removal reproduces acceptance bypass")
def _():
    fn = mutated_pairing(FIRST_GUARD, FIRST_GUARD.replace('if evs[0][0] != "run/start":', "if False:"))
    assert fn(event_pairs(WRONG_FIRST)) == []
    assert acceptance_with_pairing(WRONG_FIRST, fn)


@case("review3 balanced duplicate-end is rejected")
def _():
    assert_exact(DUPLICATE_END, "повторный run/end")


@case("review3 post-end guards removal reproduces duplicate acceptance bypass")
def _():
    fn = mutated_pairing(END_GUARDS, '        if kind == "run/end":\n            ended = True')
    assert fn(event_pairs(DUPLICATE_END)) == []
    assert acceptance_with_pairing(DUPLICATE_END, fn)


@case("review3 balanced after-end event is rejected")
def _():
    assert_exact(AFTER_END, "событие note после run/end")


@case("review3 after-end guard removal reproduces acceptance bypass")
def _():
    fn = mutated_pairing(AFTER_END_GUARD, AFTER_END_GUARD.replace("if ended:", "if False:"))
    assert fn(event_pairs(AFTER_END)) == []
    assert acceptance_with_pairing(AFTER_END, fn)


@case("review3 balanced missing-end remains no-done")
def _():
    assert lifecycle_problems(NO_END) == []
    ok, rows = accept.check({"task": "x", "require_status": "no-done"}, records(NO_END))
    assert ok, rows
    done_ok, done_rows = accept.check({"task": "x", "require_status": "done"}, records(NO_END))
    assert not done_ok, done_rows


@case("review3 valid lifecycle remains accepted")
def _():
    assert lifecycle_problems(VALID) == []
    ok, rows = accept.check(done_criteria(), records(VALID))
    assert ok, rows


@case("review3 sealed baseline and authorized successor hashes are unchanged")
def _():
    prereg_path = ROOT / "lab/prereg/W03-LIFECYCLE-R1-REVIEW3.json"
    correction_path = ROOT / "lab/prereg/W03-LIFECYCLE-R1-REVIEW3-BASELINE-CORRECTION.json"
    successor_correction_path = ROOT / "lab/prereg/W03-REVIEW3-SUCCESSOR-BASELINE-R1.json"
    prereg = json.loads(prereg_path.read_text(encoding="utf-8"))
    correction = json.loads(correction_path.read_text(encoding="utf-8"))
    successor_correction = json.loads(successor_correction_path.read_text(encoding="utf-8"))

    # E-0091 разрешает successor только для loopmod.rs и только из sealed E-0090.
    # Исторические E-0070/E-0072 не перепечатываются и остаются исходным baseline.
    successor_path = ROOT / successor_correction["authorized_successor"]["prereg"]
    sealed, message = method_seal.verify(successor_path)
    assert sealed, message
    successor = json.loads(successor_path.read_text(encoding="utf-8"))
    successor_hash = successor["baseline_sha256"]["core-rs/src/loopmod.rs"]
    assert successor_hash == successor_correction["authorized_successor"]["sha256"]
    for path in (prereg_path, correction_path, successor_path):
        sealed, message = method_seal.verify(path)
        assert sealed, message
    for name, expected in successor_correction["baseline_sha256"].items():
        if name == "tests/test_w03_lifecycle_review3.py":
            continue  # этот instrument меняется по E-0091; его baseline запечатан в prereg
        if name == "core-rs/src/loopmod.rs":
            continue  # loopmod.rs авторизован новым successor R3 (E-0122) ниже
        actual = repo_digest.repo_file_digest(ROOT / name)
        assert actual == expected, (name, expected, actual)

    # E-0112 разрешает successor только для bin/accept.py и только из sealed E-0111.
    # Loopmod successor E-0091 выше продолжает действовать без изменений.
    successor2_correction_path = ROOT / "lab/prereg/W03-REVIEW3-SUCCESSOR-BASELINE-R2.json"
    successor2_correction = json.loads(successor2_correction_path.read_text(encoding="utf-8"))
    successor2_path = ROOT / successor2_correction["authorized_successor"]["prereg"]
    sealed, message = method_seal.verify(successor2_path)
    assert sealed, message
    sealed, message = method_seal.verify(successor2_correction_path)
    assert sealed, message
    successor2 = json.loads(successor2_path.read_text(encoding="utf-8"))
    accept_hash = successor2["baseline_sha256"]["bin/accept.py"]
    assert accept_hash == successor2_correction["authorized_successor"]["sha256"]
    for name, expected in successor2_correction["baseline_sha256"].items():
        if name == "core-rs/src/loopmod.rs":
            continue  # loopmod.rs авторизован новым successor R3 (E-0122) ниже
        if name == "bin/accept.py":
            continue  # accept.py авторизован новым successor R5 (E-0128) ниже
        actual = repo_digest.repo_file_digest(ROOT / name)
        assert actual == expected, (name, expected, actual)

    # E-0122 разрешает successor только для core-rs/src/loopmod.rs и только из
    # sealed E-0121. Исторический loopmod successor E-0091 заменён; accept.py
    # successor E-0112 выше продолжает действовать без изменений.
    successor3_correction_path = ROOT / "lab/prereg/W03-REVIEW3-SUCCESSOR-BASELINE-R3.json"
    successor3_correction = json.loads(successor3_correction_path.read_text(encoding="utf-8"))
    successor3_path = ROOT / successor3_correction["authorized_successor"]["prereg"]
    sealed, message = method_seal.verify(successor3_path)
    assert sealed, message
    sealed, message = method_seal.verify(successor3_correction_path)
    assert sealed, message
    successor3 = json.loads(successor3_path.read_text(encoding="utf-8"))
    loopmod_hash = successor3["baseline_sha256"]["core-rs/src/loopmod.rs"]
    assert loopmod_hash == successor3_correction["authorized_successor"]["sha256"]
    for name, expected in successor3_correction["baseline_sha256"].items():
        if name == "core-rs/src/loopmod.rs":
            continue  # loopmod.rs авторизован новым successor R4 (E-0125) ниже
        if name == "bin/accept.py":
            continue  # accept.py авторизован новым successor R5 (E-0128) ниже
        actual = repo_digest.repo_file_digest(ROOT / name)
        assert actual == expected, (name, expected, actual)

    # E-0125 разрешает successor только для core-rs/src/loopmod.rs и только из
    # sealed E-0124. Исторический loopmod successor R3 (E-0122) заменён; accept.py
    # successor E-0112 выше продолжает действовать без изменений.
    successor4_correction_path = ROOT / "lab/prereg/W03-REVIEW3-SUCCESSOR-BASELINE-R4.json"
    successor4_correction = json.loads(successor4_correction_path.read_text(encoding="utf-8"))
    successor4_path = ROOT / successor4_correction["authorized_successor"]["prereg"]
    sealed, message = method_seal.verify(successor4_path)
    assert sealed, message
    sealed, message = method_seal.verify(successor4_correction_path)
    assert sealed, message
    successor4 = json.loads(successor4_path.read_text(encoding="utf-8"))
    loopmod_hash = successor4["baseline_sha256"]["core-rs/src/loopmod.rs"]
    assert loopmod_hash == successor4_correction["authorized_successor"]["sha256"]
    for name, expected in successor4_correction["baseline_sha256"].items():
        if name == "core-rs/src/loopmod.rs":
            continue  # loopmod.rs авторизован новым successor R5 (E-0128) ниже
        if name == "bin/accept.py":
            continue  # accept.py авторизован новым successor R5 (E-0128) ниже
        actual = repo_digest.repo_file_digest(ROOT / name)
        assert actual == expected, (name, expected, actual)

    # E-0128 разрешает successor для core-rs/src/loopmod.rs и bin/accept.py и
    # только из sealed E-0127. Исторические loopmod successor R4 (E-0125) и
    # accept.py successor E-0112 заменены; прежние цепочки продолжают
    # действовать для своих protected artifacts.
    successor5_correction_path = ROOT / "lab/prereg/W03-REVIEW3-SUCCESSOR-BASELINE-R5.json"
    successor5_correction = json.loads(successor5_correction_path.read_text(encoding="utf-8"))
    successor5_path = ROOT / successor5_correction["authorized_successor"]["prereg"]
    sealed, message = method_seal.verify(successor5_path)
    assert sealed, message
    sealed, message = method_seal.verify(successor5_correction_path)
    assert sealed, message
    successor5 = json.loads(successor5_path.read_text(encoding="utf-8"))
    loopmod_hash = successor5["baseline_sha256"]["core-rs/src/loopmod.rs"]
    assert loopmod_hash == successor5_correction["authorized_successor"]["sha256"]
    accept_hash = successor5["baseline_sha256"]["bin/accept.py"]
    for name, expected in successor5_correction["baseline_sha256"].items():
        if name == "core-rs/src/loopmod.rs":
            continue  # loopmod.rs авторизован новым successor R6 (E-0131) ниже
        if name == "bin/accept.py":
            continue  # accept.py авторизован новым successor R8 (E-0177) ниже
        actual = repo_digest.repo_file_digest(ROOT / name)
        assert actual == expected, (name, expected, actual)

    # E-0131 разрешает successor только для core-rs/src/loopmod.rs и только из
    # sealed E-0130. Исторический loopmod successor R5 (E-0128) заменён;
    # accept.py successor R5 продолжает действовать без изменений (hash R5
    # перепринят в baseline_sha256 R6 и проверяется ниже).
    successor6_correction_path = ROOT / "lab/prereg/W03-REVIEW3-SUCCESSOR-BASELINE-R6.json"
    successor6_correction = json.loads(successor6_correction_path.read_text(encoding="utf-8"))
    successor6_path = ROOT / successor6_correction["authorized_successor"]["prereg"]
    sealed, message = method_seal.verify(successor6_path)
    assert sealed, message
    sealed, message = method_seal.verify(successor6_correction_path)
    assert sealed, message
    successor6 = json.loads(successor6_path.read_text(encoding="utf-8"))
    loopmod_hash = successor6["baseline_sha256"]["core-rs/src/loopmod.rs"]
    assert loopmod_hash == successor6_correction["authorized_successor"]["sha256"]
    # accept.py не менялся с R5: accept_hash остаётся из successor5 выше;
    # неизменность accept.py проверяет baseline_sha256 этого correction ниже.
    for name, expected in successor6_correction["baseline_sha256"].items():
        if name == "core-rs/src/loopmod.rs":
            continue  # loopmod.rs авторизован новым successor R7 (E-0157) ниже
        if name == "bin/accept.py":
            continue  # accept.py авторизован новым successor R8 (E-0177) ниже
        actual = repo_digest.repo_file_digest(ROOT / name)
        assert actual == expected, (name, expected, actual)

    # E-0157 разрешает successor только для core-rs/src/loopmod.rs и только из
    # sealed E-0156 (JOURNAL-USAGE-R1-BASELINE). Исторический loopmod successor
    # R6 (E-0131) заменён; accept.py successor R5 (E-0128) продолжает действовать
    # без изменений (hash R5 перепринят в baseline_sha256 R7 и проверяется ниже).
    successor7_correction_path = ROOT / "lab/prereg/W03-REVIEW3-SUCCESSOR-BASELINE-R7.json"
    successor7_correction = json.loads(successor7_correction_path.read_text(encoding="utf-8"))
    successor7_path = ROOT / successor7_correction["authorized_successor"]["prereg"]
    sealed, message = method_seal.verify(successor7_path)
    assert sealed, message
    sealed, message = method_seal.verify(successor7_correction_path)
    assert sealed, message
    successor7 = json.loads(successor7_path.read_text(encoding="utf-8"))
    loopmod_hash = successor7["baseline_sha256"]["core-rs/src/loopmod.rs"]
    assert loopmod_hash == successor7_correction["authorized_successor"]["sha256"]
    # loopmod.rs и accept.py авторизованы новым successor R8 (E-0177) ниже;
    # carrier E-0156 и остальные protected files проверяются здесь.
    for name, expected in successor7_correction["baseline_sha256"].items():
        if name == "core-rs/src/loopmod.rs":
            continue  # loopmod.rs авторизован новым successor R8 (E-0177) ниже
        if name == "bin/accept.py":
            continue  # accept.py авторизован новым successor R8 (E-0177) ниже
        actual = repo_digest.repo_file_digest(ROOT / name)
        assert actual == expected, (name, expected, actual)

    # D-54/D-42 (E-0177, carrier E-0176 S13-ACTIVATE-READ-R1-BASELINE): R8 разрешает
    # successor для core-rs/src/loopmod.rs (S13-отказ с причиной D-49 + D-42 Rust-тест)
    # и bin/accept.py (D-54: unknown-cost при завершённом DONE — не FAIL задачи).
    # Исторический loopmod/accept successor R7 (E-0157) заменён; carrier E-0156 цел.
    successor8_correction_path = ROOT / "lab/prereg/W03-REVIEW3-SUCCESSOR-BASELINE-R8.json"
    successor8_correction = json.loads(successor8_correction_path.read_text(encoding="utf-8"))
    successor8_path = ROOT / successor8_correction["authorized_successor"]["prereg"]
    sealed, message = method_seal.verify(successor8_path)
    assert sealed, message
    sealed, message = method_seal.verify(successor8_correction_path)
    assert sealed, message
    successor8 = json.loads(successor8_path.read_text(encoding="utf-8"))
    loopmod_hash = successor8["baseline_sha256"]["core-rs/src/loopmod.rs"]
    assert loopmod_hash == successor8_correction["authorized_successor"]["sha256"]
    accept_hash = successor8["baseline_sha256"]["bin/accept.py"]
    for name, expected in successor8_correction["baseline_sha256"].items():
        if name == "core-rs/src/loopmod.rs":
            continue  # loopmod.rs авторизован новым successor R10 (E-0181) ниже
        if name == "bin/accept.py":
            continue  # accept.py авторизован новым successor R11 (E-0183) ниже
        actual = repo_digest.repo_file_digest(ROOT / name)
        assert actual == expected, (name, expected, actual)

    # D-54 (E-0179, carrier E-0178 W03-LIFECYCLE-R1-INSTRUMENT-BASELINE): R9 разрешает
    # обновление ожиданий тест-инструмента tests/test_w03_lifecycle_review1.py
    # (unknown-cost при завершённом DONE — PASS с пометкой «НЕ 0»; без run/end — FAIL).
    # Исторические sealed W03-LIFECYCLE-R1-REVIEW1/2/3 не переписаны; loopmod.rs и
    # bin/accept.py остаются авторизованы R8; прочие protected files — исходным baseline.
    successor9_correction_path = ROOT / "lab/prereg/W03-REVIEW3-SUCCESSOR-BASELINE-R9.json"
    successor9_correction = json.loads(successor9_correction_path.read_text(encoding="utf-8"))
    successor9_path = ROOT / successor9_correction["authorized_successor"]["prereg"]
    sealed, message = method_seal.verify(successor9_path)
    assert sealed, message
    sealed, message = method_seal.verify(successor9_correction_path)
    assert sealed, message
    successor9 = json.loads(successor9_path.read_text(encoding="utf-8"))
    review1_hash = successor9["baseline_sha256"]["tests/test_w03_lifecycle_review1.py"]
    assert review1_hash == successor9_correction["authorized_successor"]["sha256"]
    for name, expected in successor9_correction["baseline_sha256"].items():
        actual = repo_digest.repo_file_digest(ROOT / name)
        assert actual == expected, (name, expected, actual)

    # D-47/task-25 (E-0181, carrier E-0180 E-033-meters-LOOPMOD-BASELINE): R10 разрешает
    # successor core-rs/src/loopmod.rs (canonical metrics в usage-событии; step/spent
    # сохранены). Исторические sealed E-0070..E-0179 не переписаны; accept.py — R8,
    # tests/test_w03_lifecycle_review1.py — R9; прочие protected files — исходным baseline.
    successor10_correction_path = ROOT / "lab/prereg/W03-REVIEW3-SUCCESSOR-BASELINE-R10.json"
    successor10_correction = json.loads(successor10_correction_path.read_text(encoding="utf-8"))
    successor10_path = ROOT / successor10_correction["authorized_successor"]["prereg"]
    sealed, message = method_seal.verify(successor10_path)
    assert sealed, message
    sealed, message = method_seal.verify(successor10_correction_path)
    assert sealed, message
    successor10 = json.loads(successor10_path.read_text(encoding="utf-8"))
    loopmod_hash = successor10["baseline_sha256"]["core-rs/src/loopmod.rs"]
    assert loopmod_hash == successor10_correction["authorized_successor"]["sha256"]
    for name, expected in successor10_correction["baseline_sha256"].items():
        if name == "core-rs/src/loopmod.rs":
            continue  # loopmod.rs авторизован новым successor R11 (E-0183) ниже
        actual = repo_digest.repo_file_digest(ROOT / name)
        assert actual == expected, (name, expected, actual)

    # T37.1 (E-0183, carrier E-0182 T37.1-CHAT-BASELINE): R11 разрешает successor
    # core-rs/src/loopmod.rs и bin/accept.py — 1-call короткий путь простого чата
    # (run/chat, chat-критерий, chat-done; TOOL/BLOCKED/пустой/ошибка → FAIL; D-54 сохранён).
    # Исторические sealed E-0070..E-0181 не переписаны; review1 — R9; прочие protected
    # files — исходным baseline.
    successor11_correction_path = ROOT / "lab/prereg/W03-REVIEW3-SUCCESSOR-BASELINE-R11.json"
    successor11_correction = json.loads(successor11_correction_path.read_text(encoding="utf-8"))
    successor11_path = ROOT / successor11_correction["authorized_successor"]["prereg"]
    sealed, message = method_seal.verify(successor11_path)
    assert sealed, message
    sealed, message = method_seal.verify(successor11_correction_path)
    assert sealed, message
    successor11 = json.loads(successor11_path.read_text(encoding="utf-8"))
    accept_hash = successor11["baseline_sha256"]["bin/accept.py"]
    assert accept_hash == successor11_correction["baseline_sha256"]["bin/accept.py"]
    for name, expected in successor11_correction["baseline_sha256"].items():
        if name == "core-rs/src/loopmod.rs":
            continue  # loopmod авторизован corrected successor R12 (E-0185) ниже
        if name == "bin/accept.py":
            continue  # accept авторизован direct-successor R14 (E-0189) ниже
        actual = repo_digest.repo_file_digest(ROOT / name)
        assert actual == expected, (name, expected, actual)

    # T37.1 representation correction (E-0185, carrier E-0184 T37.1-CHAT-BASELINE-R2):
    # R12 исправляет EOL-пин loopmod (смешанные EOL локальной сборки 3bff786d… давали
    # в чистом checkout all-CRLF a99a57e5…; CI 49541301614: review3 8/9, W18 12/14).
    # Поведение T37.1 не меняется; accept.py остаётся R11; исторические sealed не переписаны.
    successor12_correction_path = ROOT / "lab/prereg/W03-REVIEW3-SUCCESSOR-BASELINE-R12.json"
    successor12_correction = json.loads(successor12_correction_path.read_text(encoding="utf-8"))
    successor12_path = ROOT / successor12_correction["authorized_successor"]["prereg"]
    sealed, message = method_seal.verify(successor12_path)
    assert sealed, message
    sealed, message = method_seal.verify(successor12_correction_path)
    assert sealed, message
    successor12 = json.loads(successor12_path.read_text(encoding="utf-8"))
    for name, expected in successor12_correction["baseline_sha256"].items():
        if name == "core-rs/src/loopmod.rs":
            continue  # loopmod авторизован direct-successor R14 (E-0189) ниже
        if name == "bin/accept.py":
            continue  # accept авторизован direct-successor R14 (E-0189) ниже
        actual = repo_digest.repo_file_digest(ROOT / name)
        assert actual == expected, (name, expected, actual)

    # D-67/D-68/D-69 (E-0189, carrier E-0188 T37.1c-DIRECT-BASELINE): R14 разрешает
    # один путь агента без классификатора-ворот: прямой ответ без tool/call (run/direct),
    # allow_direct/direct в accept.py; после tool/call — claim/anchored как раньше;
    # D-54/unknown-cost сохраняется; исторические sealed R1..R12 не переписаны.
    successor14_correction_path = ROOT / "lab/prereg/W03-REVIEW3-SUCCESSOR-BASELINE-R14.json"
    successor14_correction = json.loads(successor14_correction_path.read_text(encoding="utf-8"))
    successor14_path = ROOT / successor14_correction["authorized_successor"]["prereg"]
    sealed, message = method_seal.verify(successor14_path)
    assert sealed, message
    sealed, message = method_seal.verify(successor14_correction_path)
    assert sealed, message
    successor14 = json.loads(successor14_path.read_text(encoding="utf-8"))
    loopmod_hash = successor14["baseline_sha256"]["core-rs/src/loopmod.rs"]
    assert loopmod_hash == successor14_correction["authorized_successor"]["sha256"]
    assert loopmod_hash.startswith("3b623816")
    accept_hash = successor14["baseline_sha256"]["bin/accept.py"]
    for name, expected in successor14_correction["baseline_sha256"].items():
        if name == "core-rs/src/loopmod.rs":
            continue  # loopmod авторизован plain-after-tools successor R15 (E-0191) ниже
        actual = repo_digest.repo_file_digest(ROOT / name)
        assert actual == expected, (name, expected, actual)

    # D-74 (E-0191, carrier E-0190 T37.1d-DIRECT-AFTER-TOOLS-BASELINE): R15 разрешает
    # plain-text ответ после tool/call как финальный run/end (останов bad-step-цикла);
    # run/direct+usage только без tool/call; claim/anchored после инструментов и D-54
    # не меняются; accept остаётся b5a7c2f0; исторические sealed R1..R14 не переписаны.
    successor15_correction_path = ROOT / "lab/prereg/W03-REVIEW3-SUCCESSOR-BASELINE-R15.json"
    successor15_correction = json.loads(successor15_correction_path.read_text(encoding="utf-8"))
    successor15_path = ROOT / successor15_correction["authorized_successor"]["prereg"]
    sealed, message = method_seal.verify(successor15_path)
    assert sealed, message
    sealed, message = method_seal.verify(successor15_correction_path)
    assert sealed, message
    successor15 = json.loads(successor15_path.read_text(encoding="utf-8"))
    loopmod_hash = successor15["baseline_sha256"]["core-rs/src/loopmod.rs"]
    assert loopmod_hash == successor15_correction["authorized_successor"]["sha256"]
    accept_hash = successor15["baseline_sha256"]["bin/accept.py"]
    for name, expected in successor15_correction["baseline_sha256"].items():
        if name == "core-rs/src/loopmod.rs":
            continue  # loopmod авторизован T-157 successor R16 (E-0193) ниже
        actual = repo_digest.repo_file_digest(ROOT / name)
        assert actual == expected, (name, expected, actual)

    # T-157 (E-0193, carrier E-0192 T157-BIG-TASKS-BASELINE): R16 разрешает successor
    # core-rs/src/loopmod.rs — content-новизна (новый текст результата = прогресс; тот же
    # текст копит stall) и честная причина Reply::End/Error/Truncated вместо «шаги кончились»;
    # реальный budget=2 всё ещё «шаги кончились»; claim/anchored после tool/call не ослаблены;
    # accept.py — R15; исторические R1..R15 не переписаны; main.rs default/prompt — вне sealed loopmod.
    successor16_correction_path = ROOT / "lab/prereg/W03-REVIEW3-SUCCESSOR-BASELINE-R16.json"
    successor16_correction = json.loads(successor16_correction_path.read_text(encoding="utf-8"))
    successor16_path = ROOT / successor16_correction["authorized_successor"]["prereg"]
    sealed, message = method_seal.verify(successor16_path)
    assert sealed, message
    sealed, message = method_seal.verify(successor16_correction_path)
    assert sealed, message
    successor16 = json.loads(successor16_path.read_text(encoding="utf-8"))
    loopmod_hash = successor16["baseline_sha256"]["core-rs/src/loopmod.rs"]
    assert loopmod_hash == successor16_correction["authorized_successor"]["sha256"]
    accept_hash = successor16["baseline_sha256"]["bin/accept.py"]
    for name, expected in successor16_correction["baseline_sha256"].items():
        if name == "core-rs/src/loopmod.rs":
            continue  # loopmod авторизован successor R17 (E-0201) ниже
        actual = repo_digest.repo_file_digest(ROOT / name)
        assert actual == expected, (name, expected, actual)

    # T-257/T-258 (E-0201, carrier E-0200 CLAIM-CITATION-PATH-R1-BASELINE): R17
    # разрешает successor только для core-rs/src/loopmod.rs — canonical path citation
    # verification по E-0198/E-0199 (wrong extension/dir/ambiguous/search отклоняются,
    # per-citation outcomes, all-required done; partial S15 сохраняется). accept.py — R15;
    # исторические R1..R16 не переписаны.
    successor17_correction_path = ROOT / "lab/prereg/W03-REVIEW3-SUCCESSOR-BASELINE-R17.json"
    successor17_correction = json.loads(successor17_correction_path.read_text(encoding="utf-8"))
    successor17_path = ROOT / successor17_correction["authorized_successor"]["prereg"]
    sealed, message = method_seal.verify(successor17_path)
    assert sealed, message
    sealed, message = method_seal.verify(successor17_correction_path)
    assert sealed, message
    successor17 = json.loads(successor17_path.read_text(encoding="utf-8"))
    loopmod_hash = successor17["baseline_sha256"]["core-rs/src/loopmod.rs"]
    assert loopmod_hash == successor17_correction["authorized_successor"]["sha256"]
    accept_hash = successor17["baseline_sha256"]["bin/accept.py"]
    for name, expected in successor17_correction["baseline_sha256"].items():
        if name == "core-rs/src/loopmod.rs":
            continue  # loopmod авторизован successor R18 (E-0204) ниже
        actual = repo_digest.repo_file_digest(ROOT / name)
        assert actual == expected, (name, expected, actual)

    # T-262 (E-0204, carrier E-0203 READ-DIGEST-SCOPE-R1-BASELINE): R18 разрешает
    # successor только для core-rs/src/loopmod.rs — read digest scope/full EOF scan по
    # E-0202/T-261 (shown_range/next_line/total_lines/digest_scope/complete раздельно;
    # ошибки хвоста/UTF-8 не дают full/complete; from>1 не обещает весь текст).
    # accept.py — R15; исторические R1..R17 не переписаны.
    successor18_correction_path = ROOT / "lab/prereg/W03-REVIEW3-SUCCESSOR-BASELINE-R18.json"
    successor18_correction = json.loads(successor18_correction_path.read_text(encoding="utf-8"))
    successor18_path = ROOT / successor18_correction["authorized_successor"]["prereg"]
    sealed, message = method_seal.verify(successor18_path)
    assert sealed, message
    sealed, message = method_seal.verify(successor18_correction_path)
    assert sealed, message
    successor18 = json.loads(successor18_path.read_text(encoding="utf-8"))
    loopmod_hash = successor18["baseline_sha256"]["core-rs/src/loopmod.rs"]
    assert loopmod_hash == successor18_correction["authorized_successor"]["sha256"]
    accept_hash = successor18["baseline_sha256"]["bin/accept.py"]
    for name, expected in successor18_correction["baseline_sha256"].items():
        if name == "core-rs/src/loopmod.rs":
            continue  # loopmod авторизован successor R19 (E-0207) ниже
        actual = repo_digest.repo_file_digest(ROOT / name)
        assert actual == expected, (name, expected, actual)

    # T-264 (E-0207, carrier E-0206 OPT-024-STRICT-COUNT-R1-BASELINE): R19
    # авторизует только strict-only-number prompt exception в compose_prompt
    # (loopmod) и system_for (main prompt); answer для «Ответь только числом» —
    # ровно число, evidence остаётся в tool/result meta/journal; no extraction.
    successor19_correction_path = ROOT / "lab/prereg/W03-REVIEW3-SUCCESSOR-BASELINE-R19.json"
    successor19_correction = json.loads(successor19_correction_path.read_text(encoding="utf-8"))
    successor19_path = ROOT / successor19_correction["authorized_successor"]["prereg"]
    sealed, message = method_seal.verify(successor19_path)
    assert sealed, message
    sealed, message = method_seal.verify(successor19_correction_path)
    assert sealed, message
    successor19 = json.loads(successor19_path.read_text(encoding="utf-8"))
    loopmod_hash = successor19["baseline_sha256"]["core-rs/src/loopmod.rs"]
    assert loopmod_hash == successor19_correction["authorized_successor"]["sha256"]
    accept_hash = successor19["baseline_sha256"]["bin/accept.py"]
    for name, expected in successor19_correction["baseline_sha256"].items():
        if name == "core-rs/src/loopmod.rs":
            continue  # loopmod авторизован successor R20 (E-0216) ниже
        actual = repo_digest.repo_file_digest(ROOT / name)
        assert actual == expected, (name, expected, actual)

    # T-403 (E-0216, carrier E-0215 T403-EGRESS-LOOPMOD-R1-BASELINE): R20
    # авторизует только egress enforcement в loopmod (class-tag read/list/
    # search outputs, refuse secret/confidential перед bridge, HttpBridge
    # prompt guard до socket); gates/accept/READ_OUTPUT не меняются.
    successor20_correction_path = ROOT / "lab/prereg/W03-REVIEW3-SUCCESSOR-BASELINE-R20.json"
    successor20_correction = json.loads(successor20_correction_path.read_text(encoding="utf-8"))
    successor20_path = ROOT / successor20_correction["authorized_successor"]["prereg"]
    sealed, message = method_seal.verify(successor20_path)
    assert sealed, message
    sealed, message = method_seal.verify(successor20_correction_path)
    assert sealed, message
    successor20 = json.loads(successor20_path.read_text(encoding="utf-8"))
    loopmod_hash = successor20["baseline_sha256"]["core-rs/src/loopmod.rs"]
    assert loopmod_hash == successor20_correction["authorized_successor"]["sha256"]
    accept_hash = successor20["baseline_sha256"]["bin/accept.py"]
    for name, expected in successor20_correction["baseline_sha256"].items():
        actual = repo_digest.repo_file_digest(ROOT / name)
        assert actual == expected, (name, expected, actual)

    baseline = dict(prereg["baseline_sha256"])
    baseline.update(correction["corrected_baseline_sha256"])
    for name, expected in baseline.items():
        if name == "core-rs/src/loopmod.rs":
            expected = loopmod_hash
        if name == "bin/accept.py":
            expected = accept_hash
        if name == "tests/test_w03_lifecycle_review1.py":
            expected = review1_hash
        actual = repo_digest.repo_file_digest(ROOT / name)
        assert actual == expected, (name, expected, actual)


def main() -> int:
    failed = 0
    for name, fn in CASES:
        try:
            fn()
        except Exception as exc:  # noqa: BLE001
            failed += 1
            print(f"[FAIL] {name}: {type(exc).__name__}: {exc}")
        else:
            print(f"[ok] {name}")
    print(f"W03 review3 controls: {len(CASES) - failed}/{len(CASES)} ok; провалов: {failed}")
    return 1 if failed or len(CASES) != 9 else 0


if __name__ == "__main__":
    sys.exit(main())
