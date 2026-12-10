"""E-0159 POLICY-CONTRACT-R1: контракт полей политики = движок ∩ модель, дрейф красный.

Задача №8 (TASKS.md, гигиена): гейт паритета нёс магическое число
«правил 23» — добавление правила валило гейт не по существу; а JSON-правило
несло поля id/subject/level/why/implied и delegation, которые движок
(struct Rule в core-rs/src/admit.rs: parse_policy читает только
tool/action/resource/effect) и модель (structure Rule в
proofs/Proofs/Policy.lean) не читают — «либо движок читает, либо JSON не
объявляет действующими». policy.json побайтово заморожен genesis-событием
реестра (digest в событии 0, изменение байта ломает computed_state),
поэтому контракт живёт в отдельном незамороженном файле
lab/tools/policy-contract.json (прецедент: path-semantics.json, E-0123).

Здесь гейт v2 обязан: живое дерево rc=0 с производным счётчиком и
конвергенцией контракта (T1); необъявленное поле правила — красный дрейф
(T2); правило для неизвестного инструмента — красный (T3); известный
инструмент без правил — красный (T4); delegation != [] — красный (T5);
лишнее поле в struct Rule admit.rs — красный (T6); изменённая structure
Rule Policy.lean — красный (T7); удалённый обязательный запрет — красный
(регрессия v1, зелёный и на baseline) (T8); манифест 143 + статика:
магического числа в приборе нет, контракт на месте (T9).

Запуск: python tests/test_policy_contract_r1.py
Windows и POSIX: без QEMU, сети, сборки. Минимальный корень:
bin/{check_policy_parity.py,tool_card.py,registry_state.py} +
lab/tools/{policy.json,policy-contract.json,registry.jsonl,
registry.events.jsonl,registry.state.json,room-profile-v0.json,
tool-card-v1.schema.json,cards/} + lab/refusal-codes.json +
docs/CONSTITUTION-v0-2026-11-16.md + core-rs/src/{loopmod.rs,admit.rs} +
proofs/Proofs/Policy.lean (namespace-package bin работает без __init__.py).
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GATE = ROOT / "bin" / "check_policy_parity.py"
MANIFEST = ROOT / "tests" / "test-manifest.json"
CONTRACT = ROOT / "lab" / "tools" / "policy-contract.json"

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


COPY_FILES = (
    "bin/tool_card.py",
    "bin/registry_state.py",
    "lab/tools/policy.json",
    "lab/tools/registry.jsonl",
    "lab/tools/registry.events.jsonl",
    "lab/tools/registry.state.json",
    "lab/tools/room-profile-v0.json",
    "lab/tools/tool-card-v1.schema.json",
    "lab/refusal-codes.json",
    "docs/CONSTITUTION-v0-2026-11-16.md",
    "core-rs/src/loopmod.rs",
    "core-rs/src/admit.rs",
    "proofs/Proofs/Policy.lean",
)


def make_root(mutate) -> Path:
    tmp = Path(tempfile.mkdtemp(prefix="polcontract-r1-"))
    for rel in ("bin", "lab/tools", "docs", "core-rs/src", "proofs/Proofs"):
        (tmp / rel).mkdir(parents=True, exist_ok=True)
    for rel in COPY_FILES:
        dest = tmp / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / rel, dest)
    shutil.copy2(GATE, tmp / "bin" / "check_policy_parity.py")
    # Контракт появился с E-0159: на baseline его нет — make_root обязан
    # пережить отсутствие (RED честно красный по подстрокам, не traceback).
    if CONTRACT.is_file():
        shutil.copy2(CONTRACT, tmp / "lab" / "tools" / "policy-contract.json")
    shutil.copytree(ROOT / "lab" / "tools" / "cards", tmp / "lab" / "tools" / "cards")
    mutate(tmp)
    return tmp


def run_gate(root: Path) -> tuple[int, str]:
    proc = subprocess.run(
        [sys.executable, "bin/check_policy_parity.py", "--check"], cwd=root,
        capture_output=True, timeout=120)
    return proc.returncode, proc.stdout.decode("utf-8", "replace") + proc.stderr.decode("utf-8", "replace")


def load_policy(tmp: Path) -> dict:
    return json.loads((tmp / "lab" / "tools" / "policy.json").read_text(encoding="utf-8"))


def save_policy(tmp: Path, document: dict) -> None:
    (tmp / "lab" / "tools" / "policy.json").write_text(
        json.dumps(document, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def main() -> int:
    # T1: живое дерево — rc=0, счётчик производный, конвергенция контракта.
    rc, out = run_gate(ROOT)
    check(rc == 0 and "23 правил," in out and "контракт Rust=Lean=JSON" in out
          and "[FAIL]" not in out,
          f"T1 honest: rc={rc}, ожидалось 0, производный счётчик, Rust=Lean=JSON")

    # T2: необъявленное поле правила — дрейф, красный.
    def t2(tmp: Path) -> None:
        document = load_policy(tmp)
        document["rules"][0]["risk_score"] = 1
        save_policy(tmp, document)
    rc, out = run_gate(make_root(t2))
    check(rc == 1 and "вне контракта" in out and "risk_score" in out,
          f"T2 undeclared field: rc={rc}, ожидалось 1 вне контракта/risk_score")

    # T3: правило для неизвестного инструмента — красный.
    def t3(tmp: Path) -> None:
        document = load_policy(tmp)
        document["rules"][0]["tool"] = "calc"
        save_policy(tmp, document)
    rc, out = run_gate(make_root(t3))
    check(rc == 1 and "не входит в KNOWN_TOOLS" in out,
          f"T3 unknown tool: rc={rc}, ожидалось 1 не входит в KNOWN_TOOLS")

    # T4: известный инструмент без правил — красный.
    def t4(tmp: Path) -> None:
        document = load_policy(tmp)
        document["rules"] = [r for r in document["rules"] if r.get("tool") != "search"]
        save_policy(tmp, document)
    rc, out = run_gate(make_root(t4))
    check(rc == 1 and "без правил политики" in out and "search" in out,
          f"T4 uncovered tool: rc={rc}, ожидалось 1 search/без правил политики")

    # T5: delegation != [] — красный: движок и модель его не читают.
    def t5(tmp: Path) -> None:
        document = load_policy(tmp)
        document["delegation"] = [{"who": "room", "may": "net"}]
        save_policy(tmp, document)
    rc, out = run_gate(make_root(t5))
    check(rc == 1 and "delegation" in out and "non-effective" in out,
          f"T5 delegation: rc={rc}, ожидалось 1 delegation/non-effective")

    # T6: лишнее поле в struct Rule admit.rs — движок и контракт разошлись.
    def t6(tmp: Path) -> None:
        path = tmp / "core-rs" / "src" / "admit.rs"
        text = path.read_text(encoding="utf-8")
        i = text.index("pub(crate) struct Rule {")
        j = text.index("}", i)
        path.write_text(text[:j] + "    pub priority: u8,\n" + text[j:],
                        encoding="utf-8")
    rc, out = run_gate(make_root(t6))
    check(rc == 1 and "движок и контракт разошлись" in out,
          f"T6 rust rule drift: rc={rc}, ожидалось 1 движок и контракт разошлись")

    # T7: изменённая structure Rule Policy.lean — модель и контракт разошлись.
    def t7(tmp: Path) -> None:
        path = tmp / "proofs" / "Proofs" / "Policy.lean"
        text = path.read_text(encoding="utf-8")
        i = text.index("public structure Rule where")
        j = text.index("deriving", i)
        path.write_text(text[:j] + "  priority : Nat\n  " + text[j:],
                        encoding="utf-8")
    rc, out = run_gate(make_root(t7))
    check(rc == 1 and "модель и контракт разошлись" in out,
          f"T7 lean rule drift: rc={rc}, ожидалось 1 модель и контракт разошлись")

    # T8: удалённый обязательный запрет — красный (регрессия v1, зелёный на baseline).
    def t8(tmp: Path) -> None:
        document = load_policy(tmp)
        document["rules"] = [r for r in document["rules"]
                             if not (r.get("resource", "").startswith("net:!")
                                     and r.get("effect") == "deny")]
        save_policy(tmp, document)
    rc, out = run_gate(make_root(t8))
    check(rc == 1 and "удалён обязательный запрет" in out,
          f"T8 required denies: rc={rc}, ожидалось 1 удалён обязательный запрет")

    # T9: манифест 143 с этим suite (minimum_checks 9); магического числа
    #     в приборе нет; контракт на месте; адресов моста в suite нет.
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    entry = next((e for e in manifest["python"]
                  if e.get("id") == "test_policy_contract_r1.py"), None)
    gate_src = GATE.read_text(encoding="utf-8")
    suite_src = Path(__file__).read_text(encoding="utf-8")
    # Контракт — предмет среза: на baseline его нет, T9 обязан честно краснеть.
    contract_doc = (json.loads(CONTRACT.read_text(encoding="utf-8"))
                    if CONTRACT.is_file() else None)
    bridge_prefix = "10.0.2" + "."
    check(contract_doc is not None
          and len(manifest["python"]) == 143
          and entry is not None and entry.get("minimum_checks") == 9
          and "len(rules) != 23" not in gate_src and "!= 23" not in gate_src
          and contract_doc.get("schema") == "herness-policy-contract-v1"
          and contract_doc.get("delegation_effect") == "non-effective"
          and sorted(contract_doc.get("effective")) == ["action", "effect", "resource", "tool"]
          and bridge_prefix not in suite_src,
          f"T9 manifest/statics: python={len(manifest['python'])} (ожидалось 143), "
          f"entry={entry is not None}, magic={'!= 23' in gate_src}, "
          f"contract={contract_doc is not None}")

    failed = [name for ok, name in RESULTS if not ok]
    for ok, name in RESULTS:
        print(f"[{'ok' if ok else 'FAIL'}] {name}")
    print(f"итог: {len(RESULTS) - len(failed)}/{len(RESULTS)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
