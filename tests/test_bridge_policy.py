"""E-0117 BRIDGE-POLICY-R1: учёт копий адреса моста и нелегализованных адресов на мутантах.

RED TOOL-ABSENT @ 87baf40 (research/outputs/BRIDGE-POLICY-R1-RED.txt):
на baseline прибор отсутствует, 11 асимметрий (8 файлов с копиями адреса
моста 10.0.2.2 вне policy.json: core-rs/src/loopmod.rs — default и
hard-coded, core-rs/src/main.rs — default, bin/check_net_policy.py —
константа BRIDGE, bin/build_registry.py, bin/check_policy_parity.py,
bin/contract.py, bin/make_initramfs.py, bin/policy_diff.py — фикстуры;
3 файла с restrict-гостем 10.0.2.15, политикой не разрешённым) не учтены
ничем. Здесь те же классы несоответствия на temp-корнях обязаны дать
предписанный rc: нелегализованная копия, устаревшая/битая/дублирующая
строка, неизвестный kind, отсутствие манифеста или policy.json — красные;
полное соответствие, assert-строка и адрес вне семейства — зелёные.

E-0160 BRIDGE-PROFILE-R1 (фикстуры v2): прибор вырос в контракты
объявленного моста (профиль комнаты + дефолты кода против
allow-множества), и мини-дерево честно отражает живое: MINI_POLICY несёт
netprobe-правила (netprobe-allow/netprobe-deny-other), make_root пишет
профиль комнаты (room-profile-v0, network=false — комната без сети
мост не объявляет) и core-rs/src/loopmod.rs (fn bridge_config с
дефолтами моста, fn tool_netprobe с литералом) — новая находка
address_copy core-rs/src/loopmod.rs|10.0.2.2 легализована строкой MINI.
Число проверок (10), форматы сообщений и строка манифеста живого дерева
не меняются: проверка 1 остаётся зелёной (4:4), контракт-секция на
мини-дереве зелёная (no-network, дефолты в allow), красные проверки
краснят по своим копи-маркерам, а не по контракту.

Запуск: python tests/test_bridge_policy.py
Windows и POSIX: без QEMU, сети, сборки. Мутанты — temp-корни с мини-деревом
(lab/tools/policy.json с net-правилами, production-файлы .py/.rs,
манифест lab/bridge-policy.jsonl).
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "bin" / "bridge_policy.py"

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


# Мини-дерево: политика разрешает единственный адрес моста net:10.0.2.2:8790
# (allow) и запрещает прочие (net:!10.0.2.2:8790) — netprobe-правила те же
# (E-0160: allow-пары обоих инструментов); bin/bridge_client.py держит
# копию адреса (константа BRIDGE) и коммент с restrict-гостем 10.0.2.15;
# core-rs/src/loop.rs держит копию адреса и assert-строку с ним (исключена);
# core-rs/src/loopmod.rs держит дефолты моста (fn bridge_config) и литерал
# tool_netprobe; lab/tools/room-profile-v0.json — комната без сети (мост
# не объявляет).
MINI_POLICY = {
    "version": 1,
    "principle": "запрет сильнее разрешения; неявных разрешений нет",
    "rules": [
        {"id": "net-allow-bridge", "tool": "net", "subject": "agent", "action": "net",
         "resource": "net:10.0.2.2:8790", "effect": "allow", "level": "A",
         "why": "единственный разрешённый адрес — мост"},
        {"id": "net-deny-other", "tool": "net", "subject": "agent", "action": "net",
         "resource": "net:!10.0.2.2:8790", "effect": "deny", "level": "A",
         "why": "сеть за мостом — отказ", "implied": True},
        {"id": "netprobe-allow", "tool": "netprobe", "subject": "agent", "action": "net",
         "resource": "net:10.0.2.2:8790", "effect": "allow", "level": "A",
         "why": "единственный разрешённый адрес — мост"},
        {"id": "netprobe-deny-other", "tool": "netprobe", "subject": "agent",
         "action": "net", "resource": "net:!10.0.2.2:8790", "effect": "deny",
         "level": "A", "why": "сеть за мостом — отказ", "implied": True},
    ],
}
MINI_CLIENT = (
    'BRIDGE = "net:10.0.2.2:8790"\n'
    "# restrict=on адрес обязан быть гостевым (10.0.2.15), без restrict — 10.0.2.2\n"
    "def call(payload):\n"
    "    return BRIDGE, payload\n"
)
MINI_LOOP = (
    'fn bridge_default() -> String {\n'
    '    let address = if arg.trim().is_empty() { "10.0.2.2:8790" } else { arg.trim().to_string() };\n'
    '    address\n'
    "}\n"
    'assert!(policy_allows("net", "net", "net:10.0.2.2:8790"));\n'
)
MINI_LOOPMOD = (
    'fn bridge_config() -> (String, u16, String) {\n'
    '    let host = std::env::var("HS_BRIDGE_HOST")\n'
    '        .ok()\n'
    '        .unwrap_or_else(|| "10.0.2.2".to_string());\n'
    '    let port: u16 = std::env::var("HS_BRIDGE_PORT")\n'
    '        .ok()\n'
    '        .and_then(|value| value.parse().ok())\n'
    '        .unwrap_or(8790);\n'
    '    (host, port, String::new())\n'
    "}\n"
    "\n"
    'fn tool_netprobe(arg: &str) -> Result<String, String> {\n'
    '    let address = if arg.trim().is_empty() { "10.0.2.2:8790" } else { arg.trim() };\n'
    '    Ok(address)\n'
    "}\n"
)
MINI_PROFILE = {
    "schema": "room-profile-v0",
    "id": "room:mini",
    "network": False,
}

# Находки мини-дерева: копия разрешённого адреса в клиенте, loop.rs и
# loopmod.rs (дефолты и литерал — копии, легализованы), restrict-гость
# 10.0.2.15 в клиенте (семейство моста, политикой не разрешён);
# assert-строка loop.rs исключена из поверхности.
MINI_FINDINGS = [
    ("address_copy", "bin/bridge_client.py|10.0.2.2"),
    ("address_not_allowed", "bin/bridge_client.py|10.0.2.15"),
    ("address_copy", "core-rs/src/loop.rs|10.0.2.2"),
    ("address_copy", "core-rs/src/loopmod.rs|10.0.2.2"),
]


def make_root(manifest_lines: list[str] | None = None, drop_manifest: bool = False,
              drop_policy: bool = False) -> Path:
    tmp = Path(tempfile.mkdtemp(prefix="bridge-policy-"))
    (tmp / "bin").mkdir(parents=True)
    (tmp / "core-rs" / "src").mkdir(parents=True)
    (tmp / "lab" / "tools").mkdir(parents=True)
    if not drop_policy:
        (tmp / "lab" / "tools" / "policy.json").write_text(
            json.dumps(MINI_POLICY, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (tmp / "lab" / "tools" / "room-profile-v0.json").write_text(
        json.dumps(MINI_PROFILE, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (tmp / "bin" / "bridge_client.py").write_text(MINI_CLIENT, encoding="utf-8")
    (tmp / "core-rs" / "src" / "loop.rs").write_text(MINI_LOOP, encoding="utf-8")
    (tmp / "core-rs" / "src" / "loopmod.rs").write_text(MINI_LOOPMOD, encoding="utf-8")
    if not drop_manifest:
        lines = manifest_lines if manifest_lines is not None else [entry(kind, key)
                                                                  for kind, key in MINI_FINDINGS]
        (tmp / "lab" / "bridge-policy.jsonl").write_text("\n".join(lines) + "\n",
                                                        encoding="utf-8")
    return tmp


def entry(kind: str, key: str) -> str:
    return json.dumps({"key": key, "kind": kind, "reason": "синтетика suite E-0117",
                       "date": "2026-12-05"}, ensure_ascii=False)


def main() -> int:
    # 1. Полное соответствие находок манифесту — зелёное (4:4).
    rc, out = run_audit(make_root())
    check(rc == 0, f"соответствие 4:4 зелёное (rc={rc})")

    # 2. Нелегализованная копия: строка bridge_client|10.0.2.2 удалена — красная.
    rc, out = run_audit(make_root(manifest_lines=[entry(k, key) for k, key in MINI_FINDINGS
                                                  if key != "bin/bridge_client.py|10.0.2.2"]))
    check(rc != 0 and "нелегализованная" in out, "нелегализованная копия краснит")

    # 3. Устаревшая строка: легализованной находки на дереве нет — красная.
    rc, out = run_audit(make_root(manifest_lines=[entry(k, key) for k, key in MINI_FINDINGS]
                                  + [entry("address_copy", "bin/no-such.py|10.0.2.2")]))
    check(rc != 0 and "устаревшая" in out, "устаревшая строка манифеста краснит")

    # 4. Битая jsonl-строка манифеста — красная.
    rc, out = run_audit(make_root(manifest_lines=[entry(k, key) for k, key in MINI_FINDINGS]
                                  + ["{broken json"]))
    check(rc != 0 and "битая строка" in out, "битая строка манифеста краснит")

    # 5. Неизвестный kind — красный.
    rc, out = run_audit(make_root(manifest_lines=[entry(k, key) for k, key in MINI_FINDINGS]
                                  + [entry("magic", "bin/bridge_client.py|10.0.2.2")]))
    check(rc != 0 and "неизвестный kind" in out, "неизвестный kind краснит")

    # 6. Дублирующая строка манифеста — красная.
    rc, out = run_audit(make_root(manifest_lines=[entry(k, key) for k, key in MINI_FINDINGS]
                                  + [entry("address_copy", "bin/bridge_client.py|10.0.2.2")]))
    check(rc != 0 and "дублирующая" in out, "дублирующая строка краснит")

    # 7. Отсутствие манифеста — красное (асимметрии не учтены, fail-closed).
    rc, out = run_audit(make_root(drop_manifest=True))
    check(rc != 0 and "нет манифеста" in out, "отсутствие манифеста краснит")

    # 8. Отсутствие policy.json — красное (fail-closed источник: прибор не
    # может вывести семейство и разрешения).
    rc, out = run_audit(make_root(drop_policy=True))
    check(rc != 0 and "policy.json" in out, "отсутствие policy.json краснит")

    # 9. Новая копия адреса без строки манифеста — красная.
    root = make_root()
    (root / "bin" / "extra_tool.py").write_text(
        'UPSTREAM = "10.0.2.2:8790"\n', encoding="utf-8")
    rc, out = run_audit(root)
    check(rc != 0 and "extra_tool.py" in out, "новая копия адреса без строки краснит")

    # 10. Негативный контроль: assert-строка с адресом семейства исключена
    # из поверхности, адрес вне семейства (127.0.0.1) вне домена прибора —
    # оба не требуют строки и не краснят.
    root = make_root()
    (root / "bin" / "loopback.py").write_text(
        'assert policy_allows("net", "net", "net:10.0.2.2:8790")\n'
        'BIND = "127.0.0.1"\n', encoding="utf-8")
    rc, out = run_audit(root)
    check(rc == 0, f"assert-строка и адрес вне семейства не требуют строки (rc={rc})")

    passed = sum(1 for ok, _ in RESULTS if ok)
    for ok, message in RESULTS:
        print(f"[{'ok' if ok else 'FAIL'}] {message}")
    print(f"итог: {passed}/{len(RESULTS)}")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
