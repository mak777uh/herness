"""E-0133 VITRINA-R1: витрина README под контрактом.

RED на baseline efb9eac (research/outputs/VITRINA-R1-RED.txt, прогноз prereg — 0/6):
прибора bin/readme_check.py нет (две проверки прибора красные — файл отсутствует,
fail-closed), мерка verify_repo даёт долю 0.3 (10 чисел / 3 команды) < порога 0.90
(реальный дефект F-0094, живая сверка 06.12), гейт «витрина» не зарегистрирован,
знаменатели разошлись (закоммиченный audit-report.txt «гейтов: 35» против живого
regex-счёта 43 — реальный дрейф артефакта, T4), правило 9 в AGENTS.md отсутствует.
Все шесть красные; две из них — дефекты САМОГО дерева, не отсутствие инструментации.

GREEN: 6/6 — прибор в дереве (self-test 10/10), витрина чиста, мерка ≥ 0.90 (порог
POLICY предрегистрирован до прогона), гейт зарегистрирован в контуре B сразу после
(«README», gate_readme_numbers) с областью fs/∀/empty FAIL и пробой, знаменатели
согласованы (audit-report == gate_circuits), правило 9 на месте.

Структура: def main() + __main__-гейт — контракт custom-main манифеста тестов
(bin/test_manifest.py --check: top-level main() и guard обязательны); фикс-коммит
после candidate f2ed145, CI которого красил «Покрытие test manifest» — набор
проверок не менялся, менялась только обёртка запуска.

Запуск: python3 tests/test_vitrina.py (чистый Python, cargo не нужен).
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def run(args: list[str]) -> tuple[int, str]:
    """Прогон инструмента деревом; выход целиком (stdout+stderr), rc без piped-потерь."""
    proc = subprocess.run([sys.executable] + args, capture_output=True, text=True, cwd=ROOT, timeout=600)
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def main() -> int:
    # 1. Негативные контроли прибора: self-test ровно 10 кейсов, rc=0 (fail-closed внутри).
    rc, out = run(["bin/readme_check.py", "--self-test"])
    ok_count = out.count("[ok]")
    check(rc == 0 and ok_count == 10 and "[FAIL]" not in out,
          f"прибор self-test: 10/10 rc=0 (rc={rc}, [ok]={ok_count})")

    # 2. Живая витрина: прибор на собственном README даёт 0 дефектов, rc=0.
    rc, out = run(["bin/readme_check.py"])
    check(rc == 0, f"живая витрина: readme_check rc=0 (rc={rc})")

    # 3. Мерка F-0094: доля чисел-метрик прозы с командой рядом ≥ 0.90 (порог POLICY R3).
    share = None
    rc, out = run(["bin/verify_repo.py", ".", "--json"])
    try:
        share = json.loads(out).get("share")
    except Exception:  # noqa: BLE001 — JSON не разобрался: fail-closed красным, не пропуском
        share = None
    check(share is not None and share >= 0.90, f"мерка: доля чисел с командой ≥ 0.90 (share={share})")

    # 4. Гейт «витрина»: контур B сразу после («README», ...); докстринг домена
    #    fs/∀/empty FAIL (матрица instrument-domains генерится из докстрингов);
    #    область в research/instrument-domains.json; проба в bin/gate_probe.py.
    hs_text = (ROOT / "bin" / "hs.py").read_text(encoding="utf-8")
    gate_def = re.search(r"def gate_readme_policy.*?(?=\ndef |\nclass )", hs_text, re.S)
    registered = re.search(r'\("README", gate_readme_numbers\),\s*\n\s*\("витрина", gate_readme_policy\),', hs_text)
    doc_ok = bool(gate_def) and "domain: fs" in gate_def.group(0) \
        and "quantifier: ∀" in gate_def.group(0) and "empty: FAIL" in gate_def.group(0)
    domains_ok = '"витрина"' in (ROOT / "research" / "instrument-domains.json").read_text(encoding="utf-8")
    probe_text = (ROOT / "bin" / "gate_probe.py").read_text(encoding="utf-8")
    probe_ok = '"витрина"' in probe_text and "gate_readme_policy" in probe_text
    check(bool(registered) and doc_ok and domains_ok and probe_ok,
          "гейт «витрина»: контур B после README, домен fs/∀/empty FAIL, область и проба на месте")

    # 5. T4-знаменатели: закоммиченный audit-report.txt «гейтов: N» == regex-счёт gate_circuits
    #    (тот же regex, что bin/audit.py; артефакт читается как есть, без перегенерации).
    audit_text = (ROOT / "research" / "outputs" / "audit-report.txt").read_text(encoding="utf-8")
    m = re.search(r"гейтов: (\d+)", audit_text)
    gates_count = len(re.findall(r'\("[^"]+", gate_[a-z_]+\)', hs_text))
    check(bool(m) and int(m.group(1)) == gates_count,
          f"знаменатели: audit-report == gate_circuits ({m.group(1) if m else 'нет'} vs {gates_count})")

    # 6. Правило 9 AGENTS.md: витрина под контрактом, check-команды на месте.
    agents_text = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    check("Витрина под контрактом" in agents_text and "readme_check" in agents_text,
          "правило 9 AGENTS.md: «Витрина под контрактом» + check-команды")

    failed = [message for flag, message in RESULTS if not flag]
    for flag, message in RESULTS:
        print(("[ok] " if flag else "[FAIL] ") + message)
    print(f"итог: {len(RESULTS) - len(failed)}/{len(RESULTS)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
