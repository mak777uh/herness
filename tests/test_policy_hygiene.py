"""E-0115 POLICY-HYGIENE-R1: учёт асимметрий политики на мутантах.

RED TOOL-ABSENT @ db6f0ba (research/outputs/POLICY-HYGIENE-R1-RED.txt):
на baseline прибор отсутствует, 14 асимметрий (12 правил вне production-запросов,
net вне реестра, head вне диспетчера) не учтены ничем. Здесь те же классы
несоответствия на temp-корнях обязаны дать предписанный rc: нелегализованная
находка, устаревшая/битая/дублирующая строка, неизвестный kind, отсутствие
манифеста или политики, пустая политика — красные; полное соответствие и
assert-исключение (тестовая поверхность не считается production-запросом) —
зелёные.

Запуск: python tests/test_policy_hygiene.py
Windows и POSIX: без QEMU, сети, сборки. Мутанты — temp-корни с мини-деревом
(policy.json, registry.state.json, фрагмент loopmod.rs, манифест).
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "bin" / "policy_hygiene.py"

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def run_audit(root: Path) -> tuple[int, str]:
    # Выход прибора декодируется UTF-8 явно: на Windows дочерний python пишет
    # UTF-8 в пайп, а locale-декодирование родителя (cp1251) даёт mojibake и
    # ложные FAIL русских подстрок. UTF-8 — контракт прибора на обеих платформах.
    try:
        proc = subprocess.run([sys.executable, str(AUDIT), "--root", str(root)],
                              capture_output=True, timeout=120)
        return proc.returncode, (proc.stdout + proc.stderr).decode("utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError) as exc:
        return 127, f"TOOL-ABSENT/ошибка запуска: {type(exc).__name__}: {exc}"


MINI_POLICY = {
    "rules": [
        {"id": "r-allow", "tool": "alpha", "subject": "agent", "action": "read",
         "resource": "file:/mnt/**", "effect": "allow", "level": "A"},
        {"id": "r-dead", "tool": "alpha", "subject": "agent", "action": "write",
         "resource": "file:/mnt/**", "effect": "deny", "level": "A"},
        {"id": "r-ghost", "tool": "ghost", "subject": "agent", "action": "read",
         "resource": "file:/mnt/**", "effect": "deny", "level": "A"},
        {"id": "r-delta", "tool": "delta", "subject": "agent", "action": "read",
         "resource": "file:/mnt/**", "effect": "deny", "level": "A"},
    ],
    "delegation": [{"from": "agent", "to": "stranger"}],
}
MINI_LOOPMOD = (
    'pub const KNOWN_TOOLS: [&str; 3] = ["alpha", "beta", "ghost"];\n'
    "fn run_tool_g(name: &str, arg: &str) {\n"
    "    match name {\n"
    '        "alpha" => tool_alpha(arg),\n'
    '        "beta" => tool_beta(arg),\n'
    "        other => Err(other),\n"
    "    }\n"
    "}\n"
    "fn tool_alpha(resource: &str) {\n"
    '    if !policy_allows("alpha", "read", resource) {\n'
    "        return;\n"
    "    }\n"
    "}\n"
    "#[cfg(test)]\n"
    "fn tests() {\n"
    '    assert!(policy_allows("alpha", "write", "file:/mnt/x"));\n'
    "}\n"
)
MINI_REGISTRY = {"tools": {"alpha": {"state": "candidate"}, "beta": {"state": "quarantined"}}}

# Находки мини-дерева: r-dead/r-ghost/r-delta вне production-запросов
# (assert-строка (alpha, write) НЕ считается), delta неизвестен рантайму,
# ghost вне реестра, beta без правил, ghost вне диспетчера, stranger в делегировании.
MINI_FINDINGS = [
    ("rule_not_queried", "r-dead"),
    ("rule_not_queried", "r-ghost"),
    ("rule_not_queried", "r-delta"),
    ("rule_tool_unknown", "delta"),
    ("tool_outside_registry", "ghost"),
    ("registry_tool_uncovered", "beta"),
    ("tool_not_dispatched", "ghost"),
    ("delegation_unknown", "stranger"),
]


def make_root(policy: dict | None = MINI_POLICY, manifest_lines: list[str] | None = None,
              drop_manifest: bool = False) -> Path:
    tmp = Path(tempfile.mkdtemp(prefix="policy-hygiene-"))
    (tmp / "lab" / "tools").mkdir(parents=True)
    (tmp / "core-rs" / "src").mkdir(parents=True)
    if policy is not None:
        (tmp / "lab" / "tools" / "policy.json").write_text(
            json.dumps(policy, ensure_ascii=False), encoding="utf-8")
    (tmp / "lab" / "tools" / "registry.state.json").write_text(
        json.dumps(MINI_REGISTRY, ensure_ascii=False), encoding="utf-8")
    (tmp / "core-rs" / "src" / "loopmod.rs").write_text(MINI_LOOPMOD, encoding="utf-8")
    if not drop_manifest:
        lines = manifest_lines if manifest_lines is not None else [
            json.dumps({"key": key, "kind": kind, "reason": "синтетика suite E-0115",
                        "date": "2026-12-05"}, ensure_ascii=False)
            for kind, key in MINI_FINDINGS]
        (tmp / "lab" / "policy-hygiene.jsonl").write_text(
            "\n".join(lines) + "\n", encoding="utf-8")
    return tmp


def entry(kind: str, key: str) -> str:
    return json.dumps({"key": key, "kind": kind, "reason": "синтетика suite E-0115",
                       "date": "2026-12-05"}, ensure_ascii=False)


def main() -> int:
    # C1: честное живое дерево — 14 находок = 14 строк манифеста.
    rc, out = run_audit(ROOT)
    check(rc == 0 and "вердикт: PASS" in out and "находок согласованности: 14" in out
          and "строк манифеста: 14" in out,
          f"C1 живое дерево: rc={rc}, ожидался PASS с 14 находками и 14 строками")

    # C2: чистое мини-дерево — все 8 находок легализованы, assert-исключение работает
    # (r-dead остаётся находкой, несмотря на assert!(policy_allows("alpha", "write"))).
    root = make_root()
    rc, out = run_audit(root)
    check(rc == 0 and "вердикт: PASS" in out and "находок согласованности: 8" in out,
          f"C2 чистое мини-дерево: rc={rc}, ожидался PASS с 8 находками")

    # C3: нелегализованная находка — из манифеста убрана одна строка.
    lines = [entry(kind, key) for kind, key in MINI_FINDINGS]
    root = make_root(manifest_lines=lines[:-1])
    rc, out = run_audit(root)
    check(rc == 1 and "нелегализованная находка" in out,
          f"C3 нелегализованная: rc={rc}, ожидался 1 с нелегализованной находкой")

    # C4: устаревшая строка — легализация находки, которой нет.
    root = make_root(manifest_lines=lines + [entry("rule_not_queried", "r-missing")])
    rc, out = run_audit(root)
    check(rc == 1 and "устаревшая строка манифеста" in out,
          f"C4 устаревшая: rc={rc}, ожидался 1 с устаревшей строкой")

    # C5: битая jsonl-строка — fail-closed парсинга.
    root = make_root(manifest_lines=lines + ["not json {"])
    rc, out = run_audit(root)
    check(rc == 1 and "битая строка манифеста" in out,
          f"C5 битая строка: rc={rc}, ожидался 1 с битой строкой")

    # C6: неизвестный kind — fail-closed словаря классов.
    root = make_root(manifest_lines=lines + [entry("bogus_kind", "r-dead")])
    rc, out = run_audit(root)
    check(rc == 1 and "неизвестный kind" in out,
          f"C6 неизвестный kind: rc={rc}, ожидался 1 с неизвестным kind")

    # C7: дублирующая строка (kind, key).
    root = make_root(manifest_lines=lines + [entry(*MINI_FINDINGS[0])])
    rc, out = run_audit(root)
    check(rc == 1 and "дублирующая строка" in out,
          f"C7 дублирующая: rc={rc}, ожидался 1 с дублирующей строкой")

    # C8: нет манифеста — асимметрии не учтены, fail-closed.
    root = make_root(drop_manifest=True)
    rc, out = run_audit(root)
    check(rc == 1 and "нет манифеста легализаций" in out,
          f"C8 нет манифеста: rc={rc}, ожидался 1 с отсутствием манифеста")

    # C9: нет policy.json — прибор не может судить, fail-closed источника.
    root = make_root(policy=None)
    rc, out = run_audit(root)
    check(rc == 1 and "источник отсутствует" in out,
          f"C9 нет политики: rc={rc}, ожидался 1 с отсутствующим источником")

    # C10: пустая политика — правил 0, вакуумного PASS нет.
    root = make_root(policy={"rules": [], "delegation": []})
    rc, out = run_audit(root)
    check(rc == 1 and "правил 0" in out,
          f"C10 пустая политика: rc={rc}, ожидался 1 с пустой политикой")

    failed = [name for ok, name in RESULTS if not ok]
    for ok, name in RESULTS:
        print(f"[{'ok' if ok else 'FAIL'}] {name}")
    print(f"итог: {len(RESULTS) - len(failed)}/{len(RESULTS)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
