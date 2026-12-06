#!/usr/bin/env python3
"""admit_allowlist — посредник как свойство кода: allow-зоны, храповик прямых
вызовов, маркеры посредника (E-0129 ADMIT-R1, docs см. lab/prereg/ADMIT-R1.json).

Зачем: policy_allows была pub-функцией, вызываемой вручную (7 инструментов,
loopmod.rs:676) — девятый инструмент мог забыть спросить политику, и ни один
гейт этого не ловил: прямой std::fs::read собирался где угодно. R1 делает
посредника типом: Granted выдаёт только admit(); прямой доступ к ФС/сети/env
вне занумерованных allow-зон запрещён clippy-deny и ловится здесь по исходнику.

Слои прибора (fail-closed на каждом):
  1. Маркеры посредника: admit.rs существует; fn policy_allows определена
     ТОЛЬКО в admit.rs; у Granted нет pub-конструктора; каждый инструментальный
     вход loopmod вызывает admit(); маркер HS_POLICY_SHA256 от build.rs.
  2. Allow-зоны: места с #[allow(unsafe_code|disallowed_methods|disallowed_types)]
     в core-rs/src сверяются с lab/tools/admit-allowlist.json (данные, не код);
     новое allow-место — красное (потолок долга, храповик).
  3. Прямые вызовы: std::fs::/std::net::/env::var/libc::open|read|write|socket|
     connect|syscall вне зон в НЕ-тестовом коде — красные с точным счётом
     (loopmod: только журнал/конфиг с reason; остальные — 0).

Область прибора (J-01/ADR-0063): domain: fs; quantifier: ∀; empty: FAIL.
Что НЕ делает: не доказывает отсутствие обхода через трейт/макрос/новый libc-путь
вне списка (ловит №17 CALLGRAPH-R1, не этот срез); не судит тесты (#[cfg(test)]
вырезаются); не запускает clippy (clippy — отдельный шаг suite).

    python bin/admit_allowlist.py            # проверить (rc=1 при дефекте)
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALLOWLIST_REL = "lab/tools/admit-allowlist.json"
SRC_DIR = "core-rs/src"
TOOL_ENTRIES = 7  # seal, net, netprobe, search, list, read, write (head — admission-gated)

ALLOW_RE = re.compile(r"#!?\[allow\(([^)]*)\)\]")
LINT_RE = re.compile(r"unsafe_code|disallowed_methods|disallowed_types")
DIRECT_RE = re.compile(
    r"std::fs::|OpenOptions|File::open|std::net::|env::var"
    r"|libc::open|libc::read|libc::write|libc::socket|libc::connect|libc::syscall"
)
TEST_MARK = "#[cfg(test)]"


def non_test_source(text: str) -> str:
    """Код до первого #[cfg(test)] — тесты прибор не судит (фикстуры легальны)."""
    cut = text.find(TEST_MARK)
    return text if cut < 0 else text[:cut]


def src_files(root: Path) -> list[Path]:
    base = root / SRC_DIR
    if not base.is_dir():
        return []
    return sorted(p for p in base.rglob("*.rs"))


def allow_places(root: Path) -> dict[str, int]:
    """Счёт allow-мест наших линтов по файлам (не-тестовая часть)."""
    counts: dict[str, int] = {}
    for path in src_files(root):
        text = non_test_source(path.read_text(encoding="utf-8", errors="ignore"))
        hits = 0
        for match in ALLOW_RE.finditer(text):
            if LINT_RE.search(match.group(1)):
                hits += 1
        if hits:
            counts[path.relative_to(root).as_posix()] = hits
    return counts


def direct_calls(root: Path) -> dict[str, int]:
    """Счёт прямых fs/net/env/libc-вызовов в не-тестовом коде."""
    counts: dict[str, int] = {}
    for path in src_files(root):
        text = non_test_source(path.read_text(encoding="utf-8", errors="ignore"))
        hits = len(DIRECT_RE.findall(text))
        if hits:
            counts[path.relative_to(root).as_posix()] = hits
    return counts


def marker_problems(root: Path) -> list[str]:
    """Слой 1: посредник как тип — маркеры, каждый fail-closed."""
    problems: list[str] = []
    admit = root / SRC_DIR / "admit.rs"
    if not admit.exists():
        return ["маркер: нет core-rs/src/admit.rs — посредник не тип (fail-closed)"]
    for path in src_files(root):
        if path.name == "admit.rs":
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        if re.search(r"fn policy_allows", text):
            problems.append(
                f"маркер: fn policy_allows определена вне admit.rs ({path.name}) — "
                "решение политики должно быть только в admit()"
            )
    admit_text = admit.read_text(encoding="utf-8", errors="ignore")
    if re.search(r"pub fn new", admit_text):
        problems.append("маркер: у Granted есть pub-конструктор — тип не замкнут")
    if not re.search(r"pub fn admit\b", admit_text):
        problems.append("маркер: нет pub fn admit — единственного входа к политике")
    loopmod = root / SRC_DIR / "loopmod.rs"
    if loopmod.exists():
        body = non_test_source(loopmod.read_text(encoding="utf-8", errors="ignore"))
        calls = len(re.findall(r"\badmit\(", body))
        if calls < TOOL_ENTRIES:
            problems.append(
                f"маркер: admit() вызывается {calls} раз при {TOOL_ENTRIES} "
                "инструментальных входах — кто-то идёт мимо посредника"
            )
        if "HS_POLICY_SHA256" not in body:
            problems.append("маркер: loopmod не печатает HS_POLICY_SHA256 (build.rs-связь)")
    else:
        problems.append("маркер: нет core-rs/src/loopmod.rs")
    if not (root / "core-rs" / "build.rs").exists():
        problems.append("маркер: нет core-rs/build.rs — дайджест политики не вшивается")
    clippy = root / "core-rs" / "clippy.toml"
    if not clippy.exists():
        problems.append("маркер: нет core-rs/clippy.toml — запрет прямых вызовов не объявлен")
    cargo = root / "core-rs" / "Cargo.toml"
    if cargo.exists():
        cargo_text = cargo.read_text(encoding="utf-8", errors="ignore")
        for pin in ("unsafe_code", "disallowed_methods", "disallowed_types"):
            if pin not in cargo_text:
                problems.append(f"маркер: Cargo.toml [lints] не запрещает {pin}")
    else:
        problems.append("маркер: нет core-rs/Cargo.toml")
    return problems


def zone_problems(root: Path) -> list[str]:
    """Слои 2–3: allow-зоны и храповик прямых вызовов против baseline-данных."""
    data_path = root / ALLOWLIST_REL
    if not data_path.exists():
        return [f"нет {ALLOWLIST_REL} (MissingData: потолок долга allow-мест не задан, "
                "пустой знаменатель не даёт вакуумный PASS)"]
    try:
        data = json.loads(data_path.read_text(encoding="utf-8"))
    except ValueError as exc:
        return [f"{ALLOWLIST_REL}: не читается ({exc})"]
    zones = {z["file"] for z in data.get("zones", [])}
    problems: list[str] = []

    actual_allows = allow_places(root)
    for path, count in sorted(actual_allows.items()):
        if path not in zones:
            problems.append(f"allow-место вне зон: {path} ({count}) — новый потолок долга "
                            "требует записи в baseline-данных с reason")
    for zone in data.get("zones", []):
        expected = int(zone.get("allow_places", -1))
        actual = actual_allows.get(zone["file"], 0)
        if actual != expected:
            problems.append(
                f"allow-места {zone['file']}: {actual} против baseline {expected} "
                f"(reason: {zone.get('reason', '?')})"
            )

    actual_direct = direct_calls(root)
    for path, count in sorted(actual_direct.items()):
        if path in zones:
            continue  # посредник и его exemption-зоны: там syscall-обёртки и живут
        limit = 0
        for zone in data.get("zones", []):
            if zone["file"] == path:
                limit = int(zone.get("direct_calls", 0))
        if count > limit:
            problems.append(
                f"прямые вызовы {path}: {count} против потолка {limit} — мимо посредника"
            )
    return problems


def problems(root: Path) -> list[str]:
    """Гейт-вид: маркеры + зоны + храповик. Пусто — проверено и чисто."""
    root = Path(root)
    return marker_problems(root) + zone_problems(root)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="посредник как свойство кода (ADMIT-R1)")
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--dump", action="store_true",
                    help="напечатать фактические счёты (для обновления baseline-данных)")
    args = ap.parse_args(argv if argv is not None else sys.argv[1:])
    root = Path(args.root)
    if args.dump:
        print("allow-места:", json.dumps(allow_places(root), ensure_ascii=False))
        print("прямые вызовы:", json.dumps(direct_calls(root), ensure_ascii=False))
        return 0
    probs = problems(root)
    if probs:
        print(f"[FAIL] посредник: {len(probs)} проблем")
        for p in probs[:30]:
            print("   -", p)
        return 1
    print("[ok] посредник: маркеры, allow-зоны, храповик прямых вызовов")
    return 0


if __name__ == "__main__":
    sys.exit(main())
