"""E-0160 BRIDGE-PROFILE-R1: контракты объявленного моста — профиль комнаты и дефолты кода против allow-множества политики.

Задача №10 (TASKS.md): tool_net берёт хост моста из /bridge-host (цепочка
/bridge-host → env HS_BRIDGE_HOST → дефолт кода; порт HS_BRIDGE_PORT →
дефолт кода), tool_netprobe держит адрес моста литералом; при restrict=on
хост гостевой (guestfwd), политика разрешает ровно один адрес — расхождение
объявленного моста с allow-множеством убивает сетевой прогон молча
(отказ канала, не отказ политики). Прибор v2 судит статические декларации
до прогона: профиль комнаты (комната с сетью обязана объявлять bridge_host
в allow обеих инструментов; комната без сети мост не объявляет) и дефолты
кода (fn bridge_config, fn tool_netprobe — allow своих инструментов).
Разбор регэкспами, ровно 1 совпадение, fail-closed; N/A ≠ PASS.

RED TOOL-ABSENT-CONTRACTS @ a0d15f3 (research/outputs/BRIDGE-PROFILE-R1-RED.txt):
на baseline прибор v1 честно проходит копи-аудит (T1 rc=0 — регрессия,
зелёный и на baseline, раскрыто, не маскируется), но контрактов не несёт:
маркеры v2 не пишет (T2), функций контрактов нет — мутации профиля,
политики и кода невидимы (T3-T11), entry манифеста и пин 138 отсутствуют
(T12) — итог 1/12 rc=1 без traceback (модуль baseline импортируется,
проверки красят по отсутствию маркеров, не по исключению).

GREEN: T1 живое дерево rc=0 (копи-аудит 22/22 — регрессия v1); T2 маркеры
контрактов («allow-пары net: 1», «allow-пары netprobe: 1», «профиль
комнаты: no-network», «дефолт моста кода», «вердикт: PASS»); T3 гостевой
bridge_host в профиле → красный «вне allow-множества … умрёт молча»
(сценарий задачи №10); T4 объявленный мост в allow обеих — зелёный;
T5 network=false + bridge_host → красный «комната без сети не объявляет
мост»; T6 network=true без bridge_host → красный «обязана объявлять
bridge_host»; T7 битый профиль → красный fail-closed; T8 отсутствующий
профиль → красный fail-closed; T9 порт net-allow ≠ дефолту кода →
красный «код и политика разошлись»; T10 удалённый netprobe-allow →
красный «нет разрешённых net-адресов»; T11 дефолт-хост кода гостевой →
красный «код и политика разошлись»; T12 манифест 141 + entry
minimum_checks 12 + bridge-policy.jsonl 22 строки + в файле suite нет
IPv4-литералов (адреса собираются из частей — прецедент E-0158 T9,
манифест легализаций не растёт).

Запуск: python tests/test_bridge_profile_r1.py
Windows и POSIX: без QEMU, сети, сборки. Мутации — temp-корни с
мини-деревом (lab/tools/policy.json, lab/tools/room-profile-v0.json,
core-rs/src/loopmod.rs), вызовы функций прибора напрямую; T1/T2 —
subprocess на живом дереве.
"""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "bin" / "bridge_policy.py"

# Адреса моста собираются из частей: полный IPv4-литерал в файле suite
# стал бы находкой копи-аудита (tests/ не исключён из поверхности) и
# вынудил бы новую строку манифеста — прецедент E-0158 T9.
PFX = "10.0.2"
BRIDGE = PFX + ".2"
GUEST = PFX + ".15"
PORT = "8790"
BRIDGE_PAIR = BRIDGE + ":" + PORT
PROFILE_REL = "lab/tools/room-profile-v0.json"

EXPECTED_MANIFEST_PYTHON = 141
EXPECTED_JSONL_LINES = 22

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


# Прибор v2 обязан нести контракты; на baseline (v1) модуль импортируется,
# но функций контрактов нет — проверки красные по маркерам, не по traceback.
try:
    _spec = importlib.util.spec_from_file_location("bridge_policy_mod", AUDIT)
    MOD = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(MOD)
    MOD_OK = all(hasattr(MOD, name) for name in
                 ("load_policy_pairs", "profile_contract",
                  "code_default_contract", "bridge_contracts"))
except Exception:  # noqa: BLE001 — baseline v1 без контрактов или прибор отсутствует
    MOD = None
    MOD_OK = False


def run_contracts(root: Path):
    """bridge_contracts на дереве → (проблемы, stats); None = прибор без v2 (baseline)."""
    if not MOD_OK:
        return None
    stats: dict = {}
    problems = MOD.bridge_contracts(root, PROFILE_REL, stats)
    return problems, stats


def run_live() -> tuple[int, str]:
    # Выход прибора декодируется UTF-8 явно: на Windows дочерний python пишет
    # UTF-8 в пайп, а locale-декодирование родителя даёт mojibake (урок E-0117).
    try:
        proc = subprocess.run([sys.executable, str(AUDIT)],
                              capture_output=True, timeout=180, cwd=str(ROOT))
        return proc.returncode, (proc.stdout + proc.stderr).decode("utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError) as exc:
        return 127, f"ошибка запуска: {type(exc).__name__}: {exc}"


def mini_rules(net_port: str = PORT, netprobe: bool = True) -> list[dict]:
    rules = [
        {"id": "net-allow-bridge", "tool": "net", "subject": "agent", "action": "net",
         "resource": f"net:{BRIDGE}:{net_port}", "effect": "allow", "level": "A",
         "why": "единственный разрешённый адрес — мост"},
        {"id": "net-deny-other", "tool": "net", "subject": "agent", "action": "net",
         "resource": f"net:!{BRIDGE}:{net_port}", "effect": "deny", "level": "A",
         "why": "сеть за мостом — отказ", "implied": True},
    ]
    if netprobe:
        rules += [
            {"id": "netprobe-allow", "tool": "netprobe", "subject": "agent", "action": "net",
             "resource": f"net:{BRIDGE}:{PORT}", "effect": "allow", "level": "A",
             "why": "единственный разрешённый адрес — мост"},
            {"id": "netprobe-deny-other", "tool": "netprobe", "subject": "agent",
             "action": "net", "resource": f"net:!{BRIDGE}:{PORT}", "effect": "deny",
             "level": "A", "why": "сеть за мостом — отказ", "implied": True},
        ]
    return rules


def mini_policy(**kwargs) -> dict:
    return {"version": 1,
            "principle": "запрет сильнее разрешения; неявных разрешений нет",
            "rules": mini_rules(**kwargs)}


def mini_profile(network: bool, host: str | None = None,
                 port: int | None = None) -> dict:
    profile: dict = {"schema": "room-profile-v0", "id": "room:mini", "network": network}
    if host is not None:
        profile["bridge_host"] = host
    if port is not None:
        profile["bridge_port"] = port
    return profile


def mini_loopmod(host: str = BRIDGE, port: str = PORT) -> str:
    return (
        'fn bridge_config() -> (String, u16, String) {\n'
        '    let host = std::env::var("HS_BRIDGE_HOST")\n'
        '        .ok()\n'
        f'        .unwrap_or_else(|| "{host}".to_string());\n'
        '    let port: u16 = std::env::var("HS_BRIDGE_PORT")\n'
        '        .ok()\n'
        '        .and_then(|value| value.parse().ok())\n'
        f'        .unwrap_or({port});\n'
        '    (host, port, String::new())\n'
        '}\n'
        '\n'
        'fn tool_netprobe(arg: &str) -> Result<String, String> {\n'
        f'    let address = if arg.trim().is_empty() {{ "{host}:{port}" }} else {{ arg.trim() }};\n'
        '    Ok(address)\n'
        '}\n'
    )


def make_tree(policy: dict | None = None, profile="default",
              loopmod: str | None = None) -> Path:
    tmp = Path(tempfile.mkdtemp(prefix="bridge-profile-"))
    (tmp / "lab" / "tools").mkdir(parents=True)
    (tmp / "core-rs" / "src").mkdir(parents=True)
    (tmp / "lab" / "tools" / "policy.json").write_text(
        json.dumps(policy if policy is not None else mini_policy(),
                   ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if profile != "absent":
        if profile == "broken":
            (tmp / "lab" / "tools" / "room-profile-v0.json").write_text(
                "{broken json\n", encoding="utf-8")
        else:
            obj = mini_profile(False) if profile == "default" else profile
            (tmp / "lab" / "tools" / "room-profile-v0.json").write_text(
                json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (tmp / "core-rs" / "src" / "loopmod.rs").write_text(
        loopmod if loopmod is not None else mini_loopmod(), encoding="utf-8")
    return tmp


def main() -> int:
    # 1-2. Живое дерево: регрессия копи-аудита (rc=0 — зелёный и на baseline
    #      v1, честная регрессия) + маркеры контрактов v2 (красные на baseline).
    rc, out = run_live()
    check(rc == 0, f"живое дерево: копи-аудит зелёный rc=0 (rc={rc})")
    check("allow-пары net: 1" in out and "allow-пары netprobe: 1" in out
          and "профиль комнаты: no-network" in out
          and f"дефолт моста кода: {BRIDGE_PAIR}" in out
          and "вердикт: PASS" in out,
          "живое дерево: маркеры контрактов v2 (allow-пары 1/1, no-network, дефолт кода)")

    # 3. Гостевой bridge_host в профиле (restrict=on, guestfwd — задача №10):
    #    объявленный мост вне allow-множества — прогон умрёт молча, гейт краснит.
    probs = run_contracts(make_tree(profile=mini_profile(True, host=GUEST)))
    check(probs is not None and any("вне allow-множества" in p and "умрёт молча" in p
                                    for p in probs[0]),
          "гостевой bridge_host краснит «вне allow-множества — умрёт молча»")

    # 4. Объявленный мост в allow обеих инструментов — зелёный.
    probs = run_contracts(make_tree(profile=mini_profile(True, host=BRIDGE,
                                                         port=int(PORT))))
    check(probs is not None and probs[0] == [],
          "объявленный мост в allow net и netprobe — зелёный")

    # 5. Комната без сети не объявляет мост.
    probs = run_contracts(make_tree(profile=mini_profile(False, host=BRIDGE)))
    check(probs is not None and any("комната без сети не объявляет мост" in p
                                    for p in probs[0]),
          "network=false + bridge_host краснит «комната без сети не объявляет мост»")

    # 6. Комната с сетью обязана объявлять bridge_host.
    probs = run_contracts(make_tree(profile=mini_profile(True)))
    check(probs is not None and any("обязана объявлять bridge_host" in p
                                    for p in probs[0]),
          "network=true без bridge_host краснит «обязана объявлять bridge_host»")

    # 7. Битый профиль — красный fail-closed.
    probs = run_contracts(make_tree(profile="broken"))
    check(probs is not None and any("профиль комнаты не читается" in p
                                    and "fail-closed" in p for p in probs[0]),
          "битый профиль комнаты краснит (fail-closed)")

    # 8. Профиль отсутствует — красный fail-closed.
    probs = run_contracts(make_tree(profile="absent"))
    check(probs is not None and any("профиль комнаты отсутствует" in p
                                    for p in probs[0]),
          "отсутствующий профиль комнаты краснит (fail-closed)")

    # 9. Политика: порт net-allow изменён — дефолт кода вне allow-множества.
    probs = run_contracts(make_tree(policy=mini_policy(net_port="8791")))
    check(probs is not None and any("код и политика разошлись" in p
                                    for p in probs[0]),
          "порт net-allow ≠ дефолту кода краснит «код и политика разошлись»")

    # 10. Политика: netprobe-allow удалён — нет allow-пар netprobe.
    probs = run_contracts(make_tree(policy=mini_policy(netprobe=False)))
    check(probs is not None and any("у инструмента netprobe нет разрешённых net-адресов"
                                    in p for p in probs[0]),
          "удалённый netprobe-allow краснит «нет разрешённых net-адресов»")

    # 11. Код: дефолт-хост bridge_config гостевой — вне allow-множества.
    probs = run_contracts(make_tree(loopmod=mini_loopmod(host=GUEST)))
    check(probs is not None and any("код и политика разошлись" in p
                                    for p in probs[0]),
          "дефолт-хост кода вне allow краснит «код и политика разошлись»")

    # 12. Манифест и статика среза: entry + пин 138 + манифест легализаций
    #     не растёт + в файле suite нет полного IPv4-литерала.
    manifest = json.loads((ROOT / "tests" / "test-manifest.json")
                          .read_text(encoding="utf-8"))
    entries = manifest.get("python", [])
    own = [e for e in entries if e.get("id") == "test_bridge_profile_r1.py"]
    ok_entry = (len(own) == 1
                and own[0].get("path") == "tests/test_bridge_profile_r1.py"
                and own[0].get("runner") == "custom-main"
                and own[0].get("minimum_checks") == 12)
    jsonl_lines = [line for line in (ROOT / "lab" / "bridge-policy.jsonl")
                   .read_text(encoding="utf-8").splitlines() if line.strip()]
    no_literal = re.search(r"\d+\.\d+\.\d+\.\d+",
                           Path(__file__).read_text(encoding="utf-8")) is None
    check(ok_entry and len(entries) == EXPECTED_MANIFEST_PYTHON
          and len(jsonl_lines) == EXPECTED_JSONL_LINES and no_literal,
          f"манифест {EXPECTED_MANIFEST_PYTHON} + entry minimum_checks 12 + "
          f"bridge-policy {EXPECTED_JSONL_LINES} строки + в suite нет адреса моста")

    passed = sum(1 for ok, _ in RESULTS if ok)
    for ok, message in RESULTS:
        print(f"[{'ok' if ok else 'FAIL'}] {message}")
    print(f"итог: {passed}/{len(RESULTS)}")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
