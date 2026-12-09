"""E-0158 CLOSURE-PROBE-R3: транзитивность, fs.read, словарь, rc=2, коллизия net/netprobe.

RED @ 4ea8c3a (research/outputs/CLOSURE-PROBE-R3-RED.txt): все девять проверок
красные на приборе E-0114 — транзитивные вызываемые вне tool-тел не видны
(T3/T4/T5 — мутации ловятся только новой транзитивностью или словарём),
третий скоуп fs.read не проверяется вовсе, отсутствие предмета давало rc=1
вместо CLOSURE_NOT_VERIFIABLE (T2), «net» поглощал tool_netprobe (T6),
упоминание маркера в комментарии краснило (T7), остаток F6 (bridge_config
читает /bridge-host+env до policy_allows) был невидим без строки net (T8).

Здесь тот же прибор v3 на минимальных корнях обязан: живое дерево PASS с
bodies_checked 38 и отверстиями net/head (ЗАФИКСИРОВАНО, не добавлено);
отсутствие предмета — rc=2 CLOSURE_NOT_VERIFIABLE без traceback; мутации
РЕАЛЬНОГО исходника ловятся транзитивно; строка-фикстура net (TEST-NET-1
192.0.2.9, вне /24-семейства моста) ловит F6 без поглощения netprobe.

Запуск: python tests/test_closure_probe_r3.py
Windows и POSIX: без QEMU, сети, секретов. Минимальный корень:
bin/{closure_probe.py,build_registry.py} + lab/tools/registry.jsonl +
core-rs/src/loopmod.rs (namespace-package bin работает без __init__.py).
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROBE = ROOT / "bin" / "closure_probe.py"
MANIFEST = ROOT / "tests" / "test-manifest.json"
REGISTRY = ROOT / "lab" / "tools" / "registry.jsonl"
LOOPMOD = ROOT / "core-rs" / "src" / "loopmod.rs"

# Строка-фикстура «net»: объявляет замыкание (fs read []/write [], сеть —
# только TEST-NET-1 192.0.2.9, заведомо вне /24-семейства моста, чтобы файл
# suite не нёс адреса моста). Живой реестр НЕ меняется: registry.jsonl
# заморожен digest-событиями E-0090, net легализован карточкой E-0115,
# добавление строк — решение владельца (№10).
NET_ROW = ('{"id": "net", "version": 0, '
           '"contract": "фикстура suite E-0158: объявляет замыкание net, чтобы '
           'транзитивная проверка видела производственный код tool_net", '
           '"closure": {"fs": {"read": [], "write": []}, '
           '"net": ["192.0.2.9:8790"], "time_ms": 3000, "memory_mb": 4, '
           '"output_bytes": 500}}')

RESULTS: list[tuple[bool, str]] = []


def check(flag: bool, message: str) -> None:
    RESULTS.append((bool(flag), message))


def make_root(mutate) -> Path:
    tmp = Path(tempfile.mkdtemp(prefix="cprobe-r3-"))
    for rel in ("bin", "lab/tools", "core-rs/src", "research/outputs"):
        (tmp / rel).mkdir(parents=True, exist_ok=True)
    for name in ("closure_probe.py", "build_registry.py"):
        shutil.copy2(ROOT / "bin" / name, tmp / "bin" / name)
    shutil.copy2(LOOPMOD, tmp / "core-rs" / "src" / "loopmod.rs")
    shutil.copy2(REGISTRY, tmp / "lab" / "tools" / "registry.jsonl")
    mutate(tmp)
    return tmp


def run_probe(tmp: Path) -> tuple[int, str]:
    proc = subprocess.run(
        [sys.executable, "bin/closure_probe.py"], cwd=tmp,
        capture_output=True, timeout=120)
    return proc.returncode, proc.stdout.decode("utf-8", "replace") + proc.stderr.decode("utf-8", "replace")


def inject(tmp: Path, anchor: str, code: str) -> None:
    """Вставка строки в тело функции по якорю (как negative_controls прибора)."""
    path = tmp / "core-rs" / "src" / "loopmod.rs"
    text = path.read_text(encoding="utf-8")
    i = text.index(anchor)
    j = text.index("{", i)
    path.write_text(text[:j + 1] + "\n    " + code + "\n" + text[j + 1:],
                    encoding="utf-8")


def add_net_row(tmp: Path) -> None:
    path = tmp / "lab" / "tools" / "registry.jsonl"
    path.write_text(path.read_text(encoding="utf-8").rstrip("\n") + "\n" + NET_ROW + "\n",
                    encoding="utf-8")


def m_no_subject(tmp: Path) -> None:
    (tmp / "core-rs" / "src" / "loopmod.rs").unlink()
    (tmp / "lab" / "tools" / "registry.jsonl").unlink()


def main() -> int:
    # T1: честное дерево — rc=0, покрытие 6/6, транзитивные тела (38),
    #     отверстия net, head зафиксированы, все 3 контроля пойманы.
    rc, out = run_probe(make_root(lambda t: None))
    check(rc == 0 and "покрытие: 6/6" in out and "bodies_checked: 38" in out
          and "net, head" in out and out.count("поймано") == 3
          and "Вердикт: PASS" in out,
          f"T1 honest: rc={rc}, ожидалось 0, 6/6, bodies 38, отверстия net/head, 3 поймано")

    # T2: нет loopmod.rs И нет реестра — предмета нет: rc=2 CLOSURE_NOT_VERIFIABLE.
    rc, out = run_probe(make_root(m_no_subject))
    check(rc == 2 and "CLOSURE_NOT_VERIFIABLE" in out and "Traceback" not in out,
          f"T2 no subject: rc={rc}, ожидалось 2 CLOSURE_NOT_VERIFIABLE без traceback")

    # T3: fs::read_to_string в теле tool_netprobe — чтение запрещено, ловится.
    def t3(tmp: Path) -> None:
        inject(tmp, "fn tool_netprobe",
               'let _t3 = std::fs::read_to_string("/bridge-host");')
    rc, out = run_probe(make_root(t3))
    check(rc == 1 and "netprobe" in out and "запрещает чтение" in out,
          f"T3 read in netprobe: rc={rc}, ожидалось 1 netprobe/запрещает чтение")

    # T4: libc::write в tool_search_in — raw-примитив в словаре записи.
    def t4(tmp: Path) -> None:
        inject(tmp, "fn tool_search_in",
               "let _t4 = unsafe { libc::write(1, std::ptr::null(), 0) };")
    rc, out = run_probe(make_root(t4))
    check(rc == 1 and "search" in out and "libc::write" in out,
          f"T4 libc::write in search: rc={rc}, ожидалось 1 search/libc::write")

    # T5: crate::sandbox::reach в tool_list_in — сетевой маркер sandbox::.
    def t5(tmp: Path) -> None:
        inject(tmp, "fn tool_list_in",
               'let _t5 = crate::sandbox::reach("192.0.2.9:8790");')
    rc, out = run_probe(make_root(t5))
    check(rc == 1 and "list" in out and "sandbox::" in out,
          f"T5 sandbox:: in list: rc={rc}, ожидалось 1 list/sandbox::")

    # T6: строка net + File::create в tool_netprobe — нарушение приписано
    #     netprobe, «net» НЕ поглощает tool_netprobe (коллизия закрыта).
    def t6(tmp: Path) -> None:
        add_net_row(tmp)
        inject(tmp, "fn tool_netprobe",
               'let _t6 = File::create("/mnt/nc6");')
    rc, out = run_probe(make_root(t6))
    check(rc == 1
          and "netprobe: замыкание запрещает запись, а в коде есть File::create" in out
          and "net: замыкание запрещает запись, а в коде есть File::create" not in out,
          f"T6 net/netprobe collision: rc={rc}, ожидалось 1 с атрибуцией netprobe")

    # T7: упоминание File::create в комментарии — не call-сайт: PASS.
    def t7(tmp: Path) -> None:
        inject(tmp, "fn tool_list_in",
               '// File::create("/mnt/x") упоминание в комментарии')
    rc, out = run_probe(make_root(t7))
    check(rc == 0 and "Вердикт: PASS" in out,
          f"T7 comment not a call-site: rc={rc}, ожидалось 0 PASS")

    # T8: строка net без мутаций — F6-остаток: bridge_config читает
    #     /bridge-host+env до policy_allows, пойман транзитивно.
    rc, out = run_probe(make_root(add_net_row))
    check(rc == 1 and "net" in out and "запрещает чтение" in out
          and "read_to_string" in out,
          f"T8 F6 transitive: rc={rc}, ожидалось 1 net/запрещает чтение/read_to_string")

    # T9: манифест 140 с этим suite (minimum_checks 9); прибор без сети;
    #     WRITE_MARKERS байт-в-байт (контракт E-0118); адресов моста нет.
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    entry = next((e for e in manifest["python"]
                  if e.get("id") == "test_closure_probe_r3.py"), None)
    probe_src = PROBE.read_text(encoding="utf-8")
    suite_src = Path(__file__).read_text(encoding="utf-8")
    # Литерал адреса собирается из частей: сам файл suite не должен
    # содержать префикс /24-семейства моста даже в этой проверке.
    bridge_prefix = "10.0.2" + "."
    write_markers_line = ('WRITE_MARKERS = ("File::create", "OpenOptions", '
                          '"fs::write", "write_all", "create_dir")')
    check(len(manifest["python"]) == 140
          and entry is not None and entry.get("minimum_checks") == 9
          and "import socket" not in probe_src and "socket." not in probe_src
          and "urllib" not in probe_src and "requests" not in probe_src
          and "httpx" not in probe_src
          and write_markers_line in probe_src
          and bridge_prefix not in probe_src and bridge_prefix not in suite_src,
          f"T9 manifest/statics: python={len(manifest['python'])} "
          f"(ожидалось 140), entry={entry is not None}")

    failed = [name for ok, name in RESULTS if not ok]
    for ok, name in RESULTS:
        print(f"[{'ok' if ok else 'FAIL'}] {name}")
    print(f"итог: {len(RESULTS) - len(failed)}/{len(RESULTS)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
