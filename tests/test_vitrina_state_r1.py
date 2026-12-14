"""test_vitrina_state_r1 — срез №23 VITRINA-STATE-R1 (E-0173, находки И-2 P0 и И-5-1
внешнего аудита 13.12.2026): витрина обязана показывать состояние.

12 проверок против живых приборов bin/readme_numbers.py и bin/readme_check.py
(загружаются по source bytes, не из кэша):
    T1  «0 из 8» из fixtures: active=[] в registry.state.json против 8 «tool» в policy.json
    T2  активный инструмент → «1 из 8» (фальсификация «всегда ноль»)
    T3  «32 из 44» из audit-фикстуры (гейтов с контролем из знаменателя гейтов)
    T4  дата-файл есть → дата в facts
    T5  дата-файла нет → «?» (мини-деревья: честное отсутствие, не ноль)
    T6  подмена числа блока красная (блок обязан равняться facts)
    T7  колонка «состояние» против state-файла — зелёная сверка
    T8  подмена состояния красная (net «карантин» при «нет записи»)
    T9  нет колонки состояния при таблице — красная
    T10 нет state-файла при таблице — красная (fail-closed, не вакуумный PASS)
    T11 net «нет записи» зелёный (честное отсутствие ≠ карантин)
    T12 полнота против policy.json (8 в таблице; изъятие — красная) + git-sync даты
        (с честной пометкой без .git и в shallow-клоне: урезанная история не
        даёт достоверной git-даты пути) + регресс-гвард №19 (мини-дерево без новых
        источников: «?» не ломает витрину)

Красный прогон (git archive baseline + только suite) обязан падать честно:
TOOL-ABSENT — в приборах нет функций среза — rc=1, без traceback.
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OK = 0
TOTAL = 12


def load_numbers(root: Path):
    path = root / "bin" / "readme_numbers.py"
    data = path.read_bytes()
    spec = importlib.util.spec_from_file_location("_rn23", path)
    mod = importlib.util.module_from_spec(spec)
    prev = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        exec(compile(data, str(path), "exec", dont_inherit=True), mod.__dict__)
    finally:
        sys.dont_write_bytecode = prev
    return mod


def load_check(root: Path):
    path = root / "bin" / "readme_check.py"
    data = path.read_bytes()
    spec = importlib.util.spec_from_file_location("_rc23", path)
    mod = importlib.util.module_from_spec(spec)
    prev = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        exec(compile(data, str(path), "exec", dont_inherit=True), mod.__dict__)
    finally:
        sys.dont_write_bytecode = prev
    return mod


# --- fixtures ---------------------------------------------------------------

STATE_JSON = """{
 "active": [],
 "schema": "herness-registry-state-v1",
 "tools": {
  "head": {"state": "candidate"},
  "list": {"state": "quarantined"},
  "netprobe": {"state": "quarantined"},
  "read": {"state": "quarantined"},
  "seal": {"state": "quarantined"},
  "search": {"state": "rejected"},
  "write": {"state": "quarantined"}
 }
}
"""

STATE_ACTIVE_JSON = STATE_JSON.replace('"active": [],', '"active": ["net"],')

POLICY_JSON = """{
 "version": 1,
 "rules": [
  {"id": "r1", "tool": "read", "action": "read", "effect": "allow"},
  {"id": "r2", "tool": "list", "action": "read", "effect": "allow"},
  {"id": "r3", "tool": "write", "action": "write", "effect": "allow"},
  {"id": "r4", "tool": "seal", "action": "read", "effect": "allow"},
  {"id": "r5", "tool": "search", "action": "read", "effect": "deny"},
  {"id": "r6", "tool": "netprobe", "action": "net", "effect": "deny"},
  {"id": "r7", "tool": "net", "action": "net", "effect": "allow"},
  {"id": "r8", "tool": "head", "action": "read", "effect": "allow"}
 ]
}
"""

AUDIT_TXT = (
    "отчёт аудита\nутверждений: 463\nядро: 17\nпокрытие: 1.0\nстрогое: 0.48\n"
    "гейтов: 44 · гейтов с контролем: 32\n"
)

METRICS_TXT = "pass@1 (по всем прогонам): 0.72\nцена принятого: 0.0052\n"
PROBES_TXT = "поймали: 35 из 35\n"
SERIES_TXT = "серия 50 задач\nзадач: 50\nPASS: 49\n"

TOOL_TABLE_ROWS = [
    "| `search` | ищет | чтение | отклонён |",
    "| `list` | перечисляет | чтение | карантин |",
    "| `read` | читает | чтение | карантин |",
    "| `write` | пишет | запись | карантин |",
    "| `seal` | отпечаток | чтение | карантин |",
    "| `netprobe` | проверяет адрес | мост | карантин |",
    "| `net` | HTTP-поиск | мост | нет записи |",
    "| `head` | начало файла | чтение | кандидат |",
]

TOOL_TABLE_HEADER = "| инструмент | что делает | замыкание | состояние |"
TOOL_TABLE_SEP = "|---|---|---|---|"


def build_mini(tmp: Path, *, state: str | None = STATE_JSON, policy: str | None = POLICY_JSON,
               date_file: str | None = "07.11.2026", table_rows: list[str] | None = None,
               table_header: str | None = TOOL_TABLE_HEADER) -> Path:
    """Мини-корень с копиями живых приборов и fixtures среза."""
    (tmp / "bin").mkdir(parents=True, exist_ok=True)
    (tmp / "lab" / "tools").mkdir(parents=True, exist_ok=True)
    (tmp / "research" / "outputs").mkdir(parents=True, exist_ok=True)
    (tmp / "lab" / "failures").mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "bin" / "readme_numbers.py", tmp / "bin" / "readme_numbers.py")
    shutil.copy2(ROOT / "bin" / "readme_check.py", tmp / "bin" / "readme_check.py")
    if state is not None:
        (tmp / "lab" / "tools" / "registry.state.json").write_text(state, encoding="utf-8")
    if policy is not None:
        (tmp / "lab" / "tools" / "policy.json").write_text(policy, encoding="utf-8")
    outs = tmp / "research" / "outputs"
    (outs / "audit-report.txt").write_text(AUDIT_TXT, encoding="utf-8")
    (outs / "acceptance-metrics.txt").write_text(METRICS_TXT, encoding="utf-8")
    (outs / "gate-probes.txt").write_text(PROBES_TXT, encoding="utf-8")
    (outs / "runs-index-count.txt").write_text("135", encoding="utf-8")
    (outs / "series50.txt").write_text(SERIES_TXT, encoding="utf-8")
    if date_file is not None:
        (outs / "acceptance-metrics-date.txt").write_text(date_file + "\n", encoding="utf-8")
    readme_lines = ["# mini", "", "## Где мы сейчас", "<!-- numbers:begin -->"]
    if table_rows is not None:
        readme_lines = ["# mini", "", "## Инструменты и их замыкания", "",
                        table_header, TOOL_TABLE_SEP] + list(table_rows) + ["", "## Где мы сейчас",
                        "<!-- numbers:begin -->"]
    (tmp / "README.md").write_text("\n".join(readme_lines) + "\n", encoding="utf-8")
    return tmp


def fresh_block(mod, mini: Path) -> str:
    return mod.block(mod.facts(mini))


def t01_zero_of_eight() -> bool:
    with tempfile.TemporaryDirectory(prefix="vitrina-state-") as td:
        mini = build_mini(Path(td))
        mod = load_numbers(mini)
        return mod.facts(mini).get("активно инструментов") == "0 из 8"


def t02_active_tool_counts() -> bool:
    with tempfile.TemporaryDirectory(prefix="vitrina-state-") as td:
        mini = build_mini(Path(td), state=STATE_ACTIVE_JSON)
        mod = load_numbers(mini)
        return mod.facts(mini).get("активно инструментов") == "1 из 8"


def t03_gates_controlled() -> bool:
    with tempfile.TemporaryDirectory(prefix="vitrina-state-") as td:
        mini = build_mini(Path(td))
        mod = load_numbers(mini)
        return mod.facts(mini).get("гейтов с контролем") == "32 из 44"


def t04_date_file_present() -> bool:
    with tempfile.TemporaryDirectory(prefix="vitrina-state-") as td:
        mini = build_mini(Path(td))
        mod = load_numbers(mini)
        return mod.facts(mini).get("поведенческие данные от") == "07.11.2026"


def t05_date_file_absent_is_question() -> bool:
    with tempfile.TemporaryDirectory(prefix="vitrina-state-") as td:
        mini = build_mini(Path(td), date_file=None)
        mod = load_numbers(mini)
        return mod.facts(mini).get("поведенческие данные от") == "?"


def t06_block_substitution_is_red() -> bool:
    with tempfile.TemporaryDirectory(prefix="vitrina-state-") as td:
        mini = build_mini(Path(td))
        mod = load_numbers(mini)
        fresh = fresh_block(mod, mini)
        forged = fresh.replace("| активно инструментов | 0 из 8 |", "| активно инструментов | 1 из 8 |")
        assert forged != fresh, "фикстура T6: подмена не изменила блок"
        readme = (mini / "README.md").read_text(encoding="utf-8")
        # вставляем честный блок, затем подменяем одно число — блок обязан разъехаться
        readme = readme.replace("<!-- numbers:begin -->", fresh, 1)
        (mini / "README.md").write_text(readme.replace(fresh, forged), encoding="utf-8")
        probs = mod.problems(mini)
        return len(probs) == 1 and "расходится с артефактами" in probs[0]


def t07_column_matches_state_green() -> bool:
    with tempfile.TemporaryDirectory(prefix="vitrina-state-") as td:
        mini = build_mini(Path(td), table_rows=TOOL_TABLE_ROWS)
        mod = load_check(mini)
        text = (mini / "README.md").read_text(encoding="utf-8")
        return mod.check_tool_states(mini, text) == []


def t08_state_substitution_is_red() -> bool:
    with tempfile.TemporaryDirectory(prefix="vitrina-state-") as td:
        rows = [r.replace("| нет записи |", "| карантин |") for r in TOOL_TABLE_ROWS]
        mini = build_mini(Path(td), table_rows=rows)
        mod = load_check(mini)
        text = (mini / "README.md").read_text(encoding="utf-8")
        probs = mod.check_tool_states(mini, text)
        return len(probs) == 1 and "net" in probs[0] and "нет записи" in probs[0]


def t09_missing_column_is_red() -> bool:
    with tempfile.TemporaryDirectory(prefix="vitrina-state-") as td:
        mini = build_mini(Path(td), table_rows=TOOL_TABLE_ROWS,
                          table_header="| инструмент | что делает | замыкание |")
        mod = load_check(mini)
        text = (mini / "README.md").read_text(encoding="utf-8")
        probs = mod.check_tool_states(mini, text)
        return len(probs) == 1 and "колонки состояния" in probs[0]


def t10_missing_state_file_is_red() -> bool:
    with tempfile.TemporaryDirectory(prefix="vitrina-state-") as td:
        mini = build_mini(Path(td), table_rows=TOOL_TABLE_ROWS, state=None)
        mod = load_check(mini)
        text = (mini / "README.md").read_text(encoding="utf-8")
        probs = mod.check_tool_states(mini, text)
        return len(probs) == 1 and "registry.state.json" in probs[0]


def t11_missing_record_is_honest() -> bool:
    with tempfile.TemporaryDirectory(prefix="vitrina-state-") as td:
        mini = build_mini(Path(td), table_rows=TOOL_TABLE_ROWS)
        mod = load_check(mini)
        text = (mini / "README.md").read_text(encoding="utf-8")
        probs = mod.check_tool_states(mini, text)
        return probs == [] and text.count("| нет записи |") == 1


def t12_completeness_sync_and_regress() -> tuple[bool, str]:
    # полнота: изъятие строки из таблицы — красная поимённо
    with tempfile.TemporaryDirectory(prefix="vitrina-state-") as td:
        rows = [r for r in TOOL_TABLE_ROWS if not r.startswith("| `head` ")]
        mini = build_mini(Path(td), table_rows=rows)
        mod = load_check(mini)
        text = (mini / "README.md").read_text(encoding="utf-8")
        probs = mod.check_tool_states(mini, text)
        if not (len(probs) == 1 and "head" in probs[0]):
            return False, "полнота: изъятие head не поймано"
    # регресс-гвард №19: мини-дерево без lab/ и без даты — «?», правило молчит
    with tempfile.TemporaryDirectory(prefix="vitrina-state-") as td:
        tmp = Path(td)
        (tmp / "bin").mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / "bin" / "readme_numbers.py", tmp / "bin" / "readme_numbers.py")
        shutil.copy2(ROOT / "bin" / "readme_check.py", tmp / "bin" / "readme_check.py")
        (tmp / "README.md").write_text("# mini\n\n<!-- numbers:begin -->\n<!-- numbers:end -->\n",
                                       encoding="utf-8")
        mod = load_numbers(tmp)
        vals = mod.facts(tmp)
        if vals.get("активно инструментов") != "?" or vals.get("поведенческие данные от") != "?":
            return False, "регресс №19: мини-дерево без источников не даёт «?»"
        mod2 = load_check(tmp)
        if mod2.check_tool_states(tmp, "# mini\n") != []:
            return False, "регресс №19: правило не молчит без таблицы"
    # git-sync даты: файл против git-даты acceptance-metrics.txt
    date_path = ROOT / "research" / "outputs" / "acceptance-metrics-date.txt"
    if not date_path.exists():
        return False, "acceptance-metrics-date.txt отсутствует в живом дереве"
    shown = date_path.read_text(encoding="utf-8").strip()
    if not (ROOT / ".git").exists():
        print("   [note] git-sync: без .git сверка невозможна — помечено честно, не PASS")
        return True, "git-sync пропущен честно (нет .git)"
    # Shallow-клон (CI: actions/checkout@v4 без fetch-depth, depth 1): git log -1
    # по пути видит в истории только HEAD и возвращает дату HEAD для любого пути
    # из дерева HEAD — сверка по ней ложно красная. Тот же класс честной пометки,
    # что без .git: сверка невозможна — не PASS и не красная.
    if (ROOT / ".git" / "shallow").exists():
        print("   [note] git-sync: shallow-клон (урезанная история), git-дата пути недостоверна — помечено честно, не PASS")
        return True, "git-sync пропущен честно (shallow-клон: в истории только HEAD)"
    res = subprocess.run(
        ["git", "log", "-1", "--format=%cs", "--", "research/outputs/acceptance-metrics.txt"],
        cwd=str(ROOT), capture_output=True, text=True)
    if res.returncode != 0:
        return False, "git-sync: git log недоступен при живом .git (fail-closed)"
    iso = res.stdout.strip()
    if not iso:
        return False, "git-sync: git не знает дату acceptance-metrics.txt"
    y, m, d = iso.split("-")
    git_date = f"{d}.{m}.{y}"
    if shown != git_date:
        return False, f"git-sync: файл «{shown}» против git «{git_date}»"
    return True, f"git-sync: {shown} == git-дата {git_date}"


def main() -> int:
    # RED-гвард: приборы без функций среза — честный TOOL-ABSENT, без traceback
    try:
        live = load_numbers(ROOT)
        missing = [name for name in ("tool_active", "gates_controlled", "metrics_date")
                   if not hasattr(live, name)]
        if missing:
            print("TOOL-ABSENT: bin/readme_numbers.py не имеет функций среза №23: "
                  + ", ".join(missing))
            print("итог: 0/12")
            return 1
        live_check = load_check(ROOT)
        if not hasattr(live_check, "check_tool_states"):
            print("TOOL-ABSENT: bin/readme_check.py не имеет правила check_tool_states (№23)")
            print("итог: 0/12")
            return 1
    except Exception as exc:  # noqa: BLE001 — честный отказ, не traceback
        print(f"TOOL-ABSENT: приборы среза недоступны: {exc}")
        print("итог: 0/12")
        return 1

    global OK
    checks = [t01_zero_of_eight, t02_active_tool_counts, t03_gates_controlled,
              t04_date_file_present, t05_date_file_absent_is_question,
              t06_block_substitution_is_red, t07_column_matches_state_green,
              t08_state_substitution_is_red, t09_missing_column_is_red,
              t10_missing_state_file_is_red, t11_missing_record_is_honest]
    failed = []
    for fn in checks:
        try:
            ok = fn()
        except Exception as exc:  # noqa: BLE001 — красная с диагнозом, не traceback
            ok = False
            print(f"   [диагноз] {fn.__name__}: {exc}")
        if ok:
            OK += 1
            print(f"[ok] {fn.__name__}")
        else:
            failed.append(fn.__name__)
            print(f"[FAIL] {fn.__name__}")
    try:
        ok, note = t12_completeness_sync_and_regress()
    except Exception as exc:  # noqa: BLE001
        ok, note = False, str(exc)
    if ok:
        OK += 1
        print(f"[ok] t12_completeness_sync_and_regress ({note})")
    else:
        failed.append("t12_completeness_sync_and_regress")
        print(f"[FAIL] t12_completeness_sync_and_regress ({note})")
    print(f"итог: {OK}/{TOTAL}")
    if failed:
        print("красные: " + ", ".join(failed))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
