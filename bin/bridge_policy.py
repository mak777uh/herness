#!/usr/bin/env python3
"""bridge_policy — учёт копий адреса моста и нелегализованных адресов (E-0117 BRIDGE-POLICY-R1).

Политика сети (lab/tools/policy.json) разрешает ровно один адрес — мост
net:10.0.2.2:8790 (net-allow-bridge, netprobe-allow), но сам адрес
размножен копиями по production-дереву без прибора сверки:
core-rs/src/loopmod.rs (default env-фолбэком net/journal-контуров,
hard-coded tool_netprobe), core-rs/src/main.rs (default хоста),
bin/check_net_policy.py (константа BRIDGE), фикстуры и черновики карточек
(bin/build_registry.py, bin/check_policy_parity.py, bin/contract.py,
bin/make_initramfs.py, bin/policy_diff.py); restrict-гость 10.0.2.15
упомянут в коде, но политикой не разрешён. Recon 05.12 (baseline
87baf40, research/outputs/BRIDGE-POLICY-R1-RED.txt): 11 асимметрий
(8 копий + 3 нелегализованных адреса), учёт 0 («дисциплина вместо
прибора», класс E-0115/E-0116). Прибор превращает слепоту в данные:
каждая находка обязана иметь строку-легализацию {key, kind, reason,
date} в lab/bridge-policy.jsonl; каждая строка обязана соответствовать
живой находке.

E-0160 BRIDGE-PROFILE-R1 (срез №10, задача TASKS.md №10): tool_net берёт
хост моста из /bridge-host (цепочка /bridge-host → env HS_BRIDGE_HOST →
дефолт кода, порт env HS_BRIDGE_PORT → дефолт кода; fn bridge_config),
tool_netprobe держит адрес моста по умолчанию литералом (fn
tool_netprobe); при restrict=on хост обязан быть гостевым (guestfwd),
политика разрешает ровно net:10.0.2.2:8790 — расхождение объявленного
моста с allow-множеством убивает сетевой прогон молча (tool_net получает
отказ канала, а не отказ политики). Прибор v2 судит СТАТИЧЕСКИЕ
декларации ДО прогона и превращает молчание в красный маркер:
(1) профиль комнаты (lab/tools/room-profile-v0.json, schema
room-profile-v0): комната с сетью ОБЯЗАНА объявлять bridge_host, и
объявленный мост обязан входить в allow-множества ОБЕИХ инструментов
(net и netprobe) — иначе «профиль объявил мост … вне allow-множества … —
прогон умрёт молча»; комната без сети мост не объявляет;
(2) дефолты кода (fn bridge_config: unwrap_or_else-хост + unwrap_or-порт;
fn tool_netprobe: литерал адреса) обязаны входить в allow-множества
своих инструментов — иначе «код и политика разошлись». Разбор
регэкспами с требованием ровно 1 совпадения (fail-closed): скрыть,
продублировать или переименовать дефолт нельзя. Runtime-источники
(/bridge-host, env HS_BRIDGE_HOST/HS_BRIDGE_PORT) вне git-дерева:
при restrict=on их расхождение ловится контрактом профиля (комната
с сетью обязана объявлять bridge_host — гейт сверяет объявленное
с разрешённым до прогона); релей core-rs/src/main.rs (fn bridge_host())
вне tool-policy — копия легализована E-0117. N/A ≠ PASS: отсутствующий
или битый профиль, политика без allow-пар у net/netprobe — красные,
не пропуски.

Источники (единственные, без второй копии списков):
  - lab/tools/policy.json: net-правила — ресурсы «net:ADDR:PORT»
    (effect allow) дают разрешённые хосты, «net:!ADDR:PORT» подтверждают
    семейство; /24-семейство моста выводится из этих адресов;
    allow-пары инструментов net/netprobe — из тех же правил (tool-поле);
  - production-поверхность: файлы .py/.rs под root, исключая .git,
    docs/ (проза), runs/ (untracked данные), research/ (свидетельства
    и зонды), evidence/ (байт-в-байт тела), target/, __pycache__
    (сборки), и сам policy.json (единственная легальная копия адреса);
    строки, содержащие «assert» (py assert / rs assert!), исключены —
    тестовая поверхность; IPv4 вне /24-семейства моста (loopback
    127.0.0.1, внешние адреса) вне домена прибора — их держит
    validate_upstream (core/http_boundary.py) и свои гейты;
  - lab/tools/room-profile-v0.json: декларация комнаты (schema
    room-profile-v0, network, bridge_host/bridge_port) — единственный
    источник объявленного моста;
  - core-rs/src/loopmod.rs: дефолты моста кода (fn bridge_config,
    fn tool_netprobe) — единственный источник дефолтов.

Fail-closed в обе стороны: нелегализованная находка, устаревшая/битая/
дублирующая строка, неизвестный kind, отсутствие манифеста или
policy.json, отсутствие net-правил в политике, пустая поверхность —
провал, не вакуумный PASS; счётчики печатаются явно. Прибор судит
декларации и учёт копий, не исполнение: поведение сети на прогоне
держат гейты политики (gate_policy_parity, gate_policy_hygiene) и
netns-джобы CI.

    python bin/bridge_policy.py                # живое дерево
    python bin/bridge_policy.py --root TMP     # мутанты на копиях

Область прибора (J-01/ADR-0063): domain: git; quantifier: ∀; empty: FAIL
(нет policy.json, нет net-правил или пустая поверхность — провал;
знаменатель печатается явно; множество предметов — вхождения адресов
в git-дереве, политика и поверхность — файлы дерева).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

MANIFEST_REL = "lab/bridge-policy.jsonl"
POLICY_REL = "lab/tools/policy.json"
REQUIRED_KEYS = ("key", "kind", "reason", "date")
KINDS = ("address_copy", "address_not_allowed")

PROD_SUFFIXES = (".py", ".rs")
EXCLUDED_DIRS = {".git", "docs", "runs", "research", "evidence",
                 "target", "__pycache__", "trash"}

NET_RES_RE = re.compile(r"^net:(!?)([0-9.]+):(\d+)$")
IPV4_RE = re.compile(r"\b(\d{1,3}(?:\.\d{1,3}){3})\b")
KEY_SEP = "|"

TOOL_SCOPE = ("net", "netprobe")
ROOM_PROFILE_REL = "lab/tools/room-profile-v0.json"
LOOPMOD_REL = "core-rs/src/loopmod.rs"
PROFILE_SCHEMA = "room-profile-v0"
DEFAULT_BRIDGE_PORT = 8790

HOST_DEFAULT_RE = re.compile(r'unwrap_or_else\(\|\| "(\d{1,3}(?:\.\d{1,3}){3})"\.to_string\(\)\)')
PORT_DEFAULT_RE = re.compile(r"unwrap_or\((\d{1,5})\)")
NETPROBE_LITERAL_RE = re.compile(r'"(\d{1,3}(?:\.\d{1,3}){3}):(\d{1,5})"')


def load_policy(policy_path: Path) -> tuple[set[str], set[str]]:
    """(разрешённые хосты, все хосты net-правил) из policy.json — единственный источник."""
    data = json.loads(policy_path.read_text(encoding="utf-8", errors="replace"))
    if not isinstance(data, dict) or not isinstance(data.get("rules"), list):
        raise ValueError("policy.json: нет списка rules")
    allowed: set[str] = set()
    seen: set[str] = set()
    for rule in data["rules"]:
        if not isinstance(rule, dict):
            continue
        resource = rule.get("resource")
        if not isinstance(resource, str):
            continue
        match = NET_RES_RE.match(resource)
        if not match:
            continue
        negated, host = match.group(1) == "!", match.group(2)
        seen.add(host)
        if not negated and rule.get("effect") == "allow":
            allowed.add(host)
    return allowed, seen


def load_policy_pairs(policy_path: Path) -> dict[str, set[str]]:
    """{tool: {"host:port", …}} из allow-правил net-ресурсов — единственный источник пар."""
    data = json.loads(policy_path.read_text(encoding="utf-8", errors="replace"))
    if not isinstance(data, dict) or not isinstance(data.get("rules"), list):
        raise ValueError("policy.json: нет списка rules")
    pairs: dict[str, set[str]] = {tool: set() for tool in TOOL_SCOPE}
    for rule in data["rules"]:
        if not isinstance(rule, dict):
            continue
        resource = rule.get("resource")
        if not isinstance(resource, str):
            continue
        match = NET_RES_RE.match(resource)
        if not match or match.group(1) == "!" or rule.get("effect") != "allow":
            continue
        tool = rule.get("tool")
        if tool in pairs:
            pairs[tool].add(f"{match.group(2)}:{match.group(3)}")
    return pairs


def families_of(hosts: set[str]) -> set[str]:
    """/24-семейства (первые три октета) net-адресов политики."""
    return {".".join(host.split(".")[:3]) + "." for host in hosts if host.count(".") == 3}


def iter_surface(root: Path):
    """Production-поверхность: .py/.rs вне исключённых каталогов и вне policy.json."""
    root = root.resolve()
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix not in PROD_SUFFIXES:
            continue
        rel_parts = path.relative_to(root).parts
        if any(part in EXCLUDED_DIRS for part in rel_parts[:-1]):
            continue
        if "/".join(rel_parts) == POLICY_REL:
            continue
        yield path, "/".join(rel_parts)


def scan_findings(root: Path, allowed: set[str],
                  families: set[str]) -> tuple[set[tuple[str, str]], int]:
    """Живые находки: {(kind, «relpath|host»), …} и число просмотренных файлов."""
    findings: set[tuple[str, str]] = set()
    files = 0
    for _path, rel in iter_surface(root):
        files += 1
        text = Path(root, rel).read_text(encoding="utf-8", errors="replace")
        for line in text.splitlines():
            if "assert" in line:
                continue
            for match in IPV4_RE.finditer(line):
                host = match.group(1)
                if not any(host.startswith(fam) for fam in families):
                    continue
                kind = "address_copy" if host in allowed else "address_not_allowed"
                findings.add((kind, f"{rel}{KEY_SEP}{host}"))
    return findings, files


def load_manifest(path: Path) -> tuple[set[tuple[str, str]], list[str]]:
    """Строки манифеста -> ({(kind, key), …}, проблемы парсинга)."""
    entries: set[tuple[str, str]] = set()
    problems: list[str] = []
    name = path.name
    for lineno, line in enumerate(path.read_text(encoding="utf-8", errors="replace")
                                  .splitlines(), 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as exc:
            problems.append(f"{name}:{lineno}: битая строка манифеста: {exc.msg}")
            continue
        if not isinstance(obj, dict) or any(k not in obj or not str(obj[k]).strip()
                                           for k in REQUIRED_KEYS):
            problems.append(f"{name}:{lineno}: строка без обязательных непустых полей {REQUIRED_KEYS}")
            continue
        if obj["kind"] not in KINDS:
            problems.append(f"{name}:{lineno}: неизвестный kind {obj['kind']!r}")
            continue
        key = (obj["kind"], obj["key"])
        if key in entries:
            problems.append(f"{name}:{lineno}: дублирующая строка ({obj['kind']}, {obj['key']})")
            continue
        entries.add(key)
    return entries, problems


def _func_body(text: str, fn_name: str) -> str:
    """Тело fn до первой строки-скобки «}» на нуле; ровно 1 объявление, иначе ValueError."""
    starts = [m.end() for m in re.finditer(rf"fn {fn_name}\(", text)]
    if len(starts) != 1:
        raise ValueError(f"объявлений fn {fn_name}: {len(starts)}, ожидалось ровно 1 (fail-closed)")
    end = text.find("\n}", starts[0])
    if end == -1:
        raise ValueError(f"тело fn {fn_name} не закрыто (fail-closed)")
    return text[starts[0]:end]


def profile_contract(root: Path, profile_rel: str,
                     pairs: dict[str, set[str]]) -> tuple[list[str], str]:
    """Контракт профиля комнаты → (проблемы, state). Fail-closed: N/A ≠ PASS."""
    path = root / profile_rel
    if not path.exists():
        return ([f"{profile_rel}: профиль комнаты отсутствует — прибор не может "
                 f"судить объявленный мост (fail-closed)"], "absent")
    try:
        data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except Exception as exc:  # noqa: BLE001
        return ([f"{profile_rel}: профиль комнаты не читается: {type(exc).__name__}: {exc} (fail-closed)"],
                "broken")
    if not isinstance(data, dict):
        return ([f"{profile_rel}: профиль комнаты не является JSON-объектом (fail-closed)"], "broken")
    if data.get("schema") != PROFILE_SCHEMA:
        return ([f"{profile_rel}: schema {data.get('schema')!r} != {PROFILE_SCHEMA!r} (fail-closed)"],
                "broken")
    network = data.get("network")
    if not isinstance(network, bool):
        return ([f"{profile_rel}: network не bool — прибор не может судить (fail-closed)"], "broken")
    if not network:
        if "bridge_host" in data:
            return ([f"{profile_rel}: комната без сети не объявляет мост — bridge_host объявлен"],
                    "no-network")
        return ([], "no-network")
    host = data.get("bridge_host")
    if not isinstance(host, str) or IPV4_RE.fullmatch(host) is None:
        return ([f"{profile_rel}: комната с сетью обязана объявлять bridge_host (IPv4) — "
                 f"без объявления прибор не может судить мост (fail-closed)"], "no-host")
    port = data.get("bridge_port", DEFAULT_BRIDGE_PORT)
    if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
        return ([f"{profile_rel}: bridge_port {port!r} не int 1..65535 (fail-closed)"], "broken")
    pair = f"{host}:{port}"
    problems: list[str] = []
    for tool in TOOL_SCOPE:
        if pair not in pairs[tool]:
            problems.append(f"{profile_rel}: профиль объявил мост {pair} вне allow-множества "
                            f"{tool} — прогон умрёт молча (задача №10)")
    return problems, f"bridge:{pair}"


def code_default_contract(root: Path,
                          pairs: dict[str, set[str]]) -> tuple[list[str], str]:
    """Контракт дефолтов моста кода (loopmod.rs) → (проблемы, «host:port» дефолта)."""
    loopmod_path = root / LOOPMOD_REL
    if not loopmod_path.exists():
        return ([f"{LOOPMOD_REL} отсутствует — дефолты моста не читаются (fail-closed)"], "-")
    text = loopmod_path.read_text(encoding="utf-8", errors="replace")
    try:
        body_cfg = _func_body(text, "bridge_config")
    except ValueError as exc:
        return ([f"{LOOPMOD_REL}: {exc}"], "-")
    hosts = HOST_DEFAULT_RE.findall(body_cfg)
    if len(hosts) != 1:
        return ([f"{LOOPMOD_REL}: дефолт-хост bridge_config — совпадений {len(hosts)}, "
                 f"ожидалось ровно 1 (fail-closed)"], "-")
    ports = PORT_DEFAULT_RE.findall(body_cfg)
    if len(ports) != 1:
        return ([f"{LOOPMOD_REL}: дефолт-порт bridge_config — совпадений {len(ports)}, "
                 f"ожидалось ровно 1 (fail-closed)"], "-")
    default_pair = f"{hosts[0]}:{ports[0]}"
    problems: list[str] = []
    if default_pair not in pairs["net"]:
        problems.append(f"{LOOPMOD_REL}: дефолт моста tool_net {default_pair} вне "
                        f"allow-множества net — код и политика разошлись (задача №10)")
    try:
        body_probe = _func_body(text, "tool_netprobe")
    except ValueError as exc:
        problems.append(f"{LOOPMOD_REL}: {exc}")
        return problems, default_pair
    literals = NETPROBE_LITERAL_RE.findall(body_probe)
    if len(literals) != 1:
        problems.append(f"{LOOPMOD_REL}: литерал моста tool_netprobe — совпадений "
                         f"{len(literals)}, ожидалось ровно 1 (fail-closed)")
    else:
        probe_pair = f"{literals[0][0]}:{literals[0][1]}"
        if probe_pair not in pairs["netprobe"]:
            problems.append(f"{LOOPMOD_REL}: литерал моста tool_netprobe {probe_pair} вне "
                            f"allow-множества netprobe — код и политика разошлись (задача №10)")
    return problems, default_pair


def bridge_contracts(root: Path, profile_rel: str, stats: dict) -> list[str]:
    """Контракты объявленного моста (E-0160) → проблемы; счётчики в stats."""
    root = Path(root).resolve()
    if not (root / POLICY_REL).exists():
        return [f"{POLICY_REL}: политика отсутствует — контракты моста не могут судить (fail-closed)"]
    try:
        pairs = load_policy_pairs(root / POLICY_REL)
    except Exception as exc:  # noqa: BLE001
        return [f"{POLICY_REL}: политика не читается: {type(exc).__name__}: {exc} (fail-closed)"]
    problems: list[str] = []
    for tool in TOOL_SCOPE:
        if not pairs[tool]:
            problems.append(f"контракт мост↔политика: у инструмента {tool} нет "
                            f"разрешённых net-адресов (fail-closed)")
    stats["allow_net"] = len(pairs["net"])
    stats["allow_netprobe"] = len(pairs["netprobe"])
    if problems:
        return problems
    profile_problems, state = profile_contract(root, profile_rel, pairs)
    stats["profile"] = state
    problems += profile_problems
    code_problems, default_pair = code_default_contract(root, pairs)
    stats["code_default"] = default_pair
    problems += code_problems
    return problems


def audit(root: Path, manifest_rel: str = MANIFEST_REL,
          profile_rel: str = ROOM_PROFILE_REL) -> tuple[list[str], dict]:
    """Проблемы соответствия манифеста живым находкам + контракты моста + отчёт."""
    root = Path(root).resolve()
    stats: dict = {"allowed_hosts": 0, "policy_hosts": 0, "families": 0,
                   "files": 0, "findings": 0, "entries": 0,
                   "allow_net": 0, "allow_netprobe": 0, "profile": "-", "code_default": "-"}
    problems: list[str] = []
    manifest_path = root / manifest_rel
    if not manifest_path.exists():
        problems.append(f"{manifest_rel}: нет манифеста легализаций — "
                        f"копии адреса моста не учтены (fail-closed)")
    if not (root / POLICY_REL).exists():
        problems.append(f"{POLICY_REL}: политика отсутствует — прибор не может "
                        f"вывести семейство и разрешения (fail-closed)")
    if problems:
        return problems, stats
    try:
        allowed, policy_hosts = load_policy(root / POLICY_REL)
    except Exception as exc:  # noqa: BLE001
        problems.append(f"{POLICY_REL}: политика не читается: {type(exc).__name__}: {exc}")
        return problems, stats
    families = families_of(policy_hosts)
    stats["allowed_hosts"] = len(allowed)
    stats["policy_hosts"] = len(policy_hosts)
    stats["families"] = len(families)
    if not policy_hosts or not allowed:
        problems.append(f"{POLICY_REL}: нет разрешённых net-адресов — прибор "
                        f"не может судить (fail-closed)")
        return problems, stats
    findings, files = scan_findings(root, allowed, families)
    stats["files"] = files
    stats["findings"] = len(findings)
    if not files:
        problems.append("production-поверхность пуста (нет .py/.rs вне исключений) — "
                        "прибор не может судить (fail-closed)")
        return problems, stats
    declared, manifest_problems = load_manifest(manifest_path)
    stats["entries"] = len(declared)
    problems += manifest_problems
    for kind, key in sorted(findings - declared):
        problems.append(f"нелегализованная находка: {kind} {key} — "
                        f"копия/адрес моста без строки манифеста")
    for kind, key in sorted(declared - findings):
        problems.append(f"устаревшая строка манифеста: {kind} {key} — "
                        f"такой находки на дереве нет")
    problems += bridge_contracts(root, profile_rel, stats)
    return problems, stats


def problems(root: Path, manifest_rel: str = MANIFEST_REL,
             profile_rel: str = ROOM_PROFILE_REL) -> list[str]:
    """Гейт-поверхность: только список проблем (пустой = зелёный)."""
    probs, _stats = audit(root, manifest_rel, profile_rel)
    return probs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="аудит копий адреса моста, нелегализованных адресов и контрактов объявленного моста (E-0117 BRIDGE-POLICY-R1, E-0160 BRIDGE-PROFILE-R1)")
    parser.add_argument("--root", default=".", help="корень дерева (по умолчанию текущий)")
    parser.add_argument("--manifest", default=MANIFEST_REL, help="путь манифеста относительно root")
    parser.add_argument("--profile", default=ROOM_PROFILE_REL, help="путь профиля комнаты относительно root")
    args = parser.parse_args(argv)
    try:
        probs, stats = audit(Path(args.root), args.manifest, args.profile)
    except Exception as exc:  # noqa: BLE001
        print(f"аудит недоступен: {type(exc).__name__}: {exc}")
        print("вердикт: FAIL")
        return 1
    print(f"разрешённых net-хостов политики: {stats['allowed_hosts']}")
    print(f"net-хостов в правилах (включая запреты): {stats['policy_hosts']}")
    print(f"/24-семейств моста: {stats['families']}")
    print(f"файлов production-поверхности: {stats['files']}")
    print(f"находок копий/адресов: {stats['findings']}")
    print(f"строк манифеста: {stats['entries']}")
    print(f"allow-пары net: {stats['allow_net']}")
    print(f"allow-пары netprobe: {stats['allow_netprobe']}")
    print(f"профиль комнаты: {stats['profile']}")
    print(f"дефолт моста кода: {stats['code_default']}")
    for line in probs:
        print(f"[FAIL] {line}")
    print("вердикт: FAIL" if probs else "вердикт: PASS")
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main())
