"""kernel_audit — проверка, какие стены в ядре есть, а каких нет.

Стены — это не договоры. Ядро ничего не обещает: оно просто не пускает.
Здесь перечислено, что должно быть включено в конфиге, и почему.

    python bin/kernel_audit.py                    # проверить все конфиги
    python bin/kernel_audit.py config-6.18.60-net # один конфиг
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KERNEL = ROOT / "core-rs" / "kernel"

# Стены: имя опции, ожидаемое значение, зачем.
# Три исхода: есть (ok), нет (missing), не проверялось (unknown).
# Стены, которых в этой версии ядра нет как опций конфига, и почему.
# Это не «забыли включить», а объявленное ограничение.
NOT_OPTIONS = {
    "X86_SMEP": "включается автоматически, если процессор умеет (setup_smep)",
    "X86_SMAP": "включается автоматически, если процессор умеет",
    "PAGE_TABLE_ISOLATION": "в 6.18 называется MITIGATION_PAGE_TABLE_ISOLATION",
    "SECURITY_PERF_EVENTS_RESTRICT": "в этой версии это sysctl, а не опция сборки",
    "MODULES": "модулей нет намеренно: меньше поверхности",
}

WALLS = [
    # изоляция
    ("SECURITY_LANDLOCK", "y", "ограничение файлового доступа для процесса"),
    ("SECCOMP", "y", "фильтр системных вызовов"),
    ("CGROUPS", "y", "лимиты памяти и CPU"),
    ("NAMESPACES", "y", "пространства имён"),
    ("USER_NS", "y", "пространства пользователей"),
    # защита памяти
    ("STACKPROTECTOR_STRONG", "y", "канарейки в стеке"),
    ("X86_SMEP", "y", "запрет исполнения в страницах данных"),
    ("X86_SMAP", "y", "запрет доступа к пространству пользователя из ядра"),
    ("MITIGATION_PAGE_TABLE_ISOLATION", "y", "изоляция таблиц страниц (Meltdown)"),
    ("STRICT_KERNEL_RWX", "y", "ядро не пишет в исполняемые страницы"),
    ("HARDENED_USERCOPY", "y", "проверка копирования из/в пользователя"),
    ("FORTIFY_SOURCE", "y", "проверки переполнений на этапе сборки"),
    # рандомизация
    ("RANDOMIZE_BASE", "y", "случайный адрес ядра (KASLR)"),
    ("SLAB_FREELIST_RANDOM", "y", "случайный порядок в куче"),
    ("SLAB_FREELIST_HARDENED", "y", "защита связей в куче"),
    ("RANDOM_KMALLOC_CACHES", "y", "разные кэши для разных размеров"),
    ("SHUFFLE_PAGE_ALLOCATOR", "y", "случайный порядок страниц"),
    # обнуление
    ("INIT_ON_ALLOC_DEFAULT_ON", "y", "память обнуляется при выделении"),
    ("INIT_ON_FREE_DEFAULT_ON", "y", "память обнуляется при освобождении"),
    # прочее
    ("BUG_ON_DATA_CORRUPTION", "y", "падение при повреждении структур"),
    ("DEBUG_LIST", "y", "проверка связных списков"),
    ("STATIC_USERMODEHELPER", "y", "нельзя подменить помощника в пространстве пользователя"),
    ("SECURITY_DMESG_RESTRICT", "y", "журнал ядра закрыт для пользователя"),
    ("SECURITY_PERF_EVENTS_RESTRICT", "y", "счётчики производительности закрыты"),
    ("X86_KERNEL_IBT", "y", "защита непрямых переходов"),
    ("LOCK_DOWN_KERNEL_FORCE_INTEGRITY", "y", "перевод ядра в режим ограничений"),
    # митигации процессора
    ("MITIGATION_RETPOLINE", "y", "защита от Spectre v2"),
    ("CPU_MITIGATIONS", "y", "митигации процессора включены"),
    # модули не нужны
    ("MODULES", "n", "модулей нет — меньше поверхности"),
]


def read_config(path: Path) -> dict[str, str]:
    values = {}
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.replace("CONFIG_", "", 1)] = value.strip('"')
    return values


def audit(path: Path) -> tuple[list[tuple[str, str, str]], list[tuple[str, str, str]]]:
    values = read_config(path)
    ok, missing = [], []
    for name, expected, why in WALLS:
        actual = values.get(name)
        if actual == expected:
            ok.append((name, why, actual))
        else:
            missing.append((name, why, actual or "нет"))
    return ok, missing

# T-401 / F-01: a statement that Landlock restricts the process may only stand
# when the same source actually applies a ruleset. ABI probing alone is not
# enforcement (NOT-CLAIMED NC-030).
LANDLOCK_CLAIM_RE = re.compile(
    r"(?i)landlock[^.!?\n]{0,120}"
    r"(?:ограничива(?:ет|ют|ются)|защища(?:ет|ют)|изолиру(?:ет|ют)|"
    r"контролиру(?:ет|ют)|применя(?:ет|ется|ются)|активен\b|действует\b)"
)
LANDLOCK_NEGATION_RE = re.compile(
    r"(?i)(?:не\s+(?:ограничивает|ограничивают|защищает|защищают|изолирует|"
    r"изолируют|контролирует|контролируют|применяется|применяются|активен|"
    r"активируется|действует)|лишь\s+проверяется|только\s+проверяется|"
    r"не\s+включает|не\s+ставит|не\s+применяет)"
)


def landlock_application_present(root: Path = ROOT) -> bool:
    """True only if core source actually applies a Landlock ruleset.

    A probe call `landlock_create_ruleset(NULL, 0, VERSION_FLAG)` is not
    enough: restrict_self must be present in non-comment source.
    """
    for rel in ("core-rs/src/main.rs", "core-rs/src/sandbox.rs", "core-rs/src/lib.rs"):
        path = root / rel
        if not path.exists():
            continue
        code = "\n".join(line.split("//", 1)[0] for line in
                         path.read_text(encoding="utf-8", errors="replace").splitlines())
        if "landlock_restrict_self" in code:
            return True
    return False


def landlock_claim_problems(text: str, application_present: bool | None = None) -> list[str]:
    """Flags a non-negated Landlock enforcement claim without restrict_self.

    Negative control: "Landlock ограничивает ..." with no
    `landlock_restrict_self` in source returns at least one problem.
    """
    if application_present is None:
        application_present = landlock_application_present()
    if application_present:
        return []
    problems = []
    for sentence in re.split(r"[.!?\n]+", text):
        if not LANDLOCK_CLAIM_RE.search(sentence):
            continue
        if LANDLOCK_NEGATION_RE.search(sentence):
            continue
        snippet = " ".join(sentence.split())[:180]
        problems.append(
            f"docs/ARCHITECTURE.md: заявление об ограничении Landlock без "
            f"landlock_restrict_self в core-rs: «{snippet}» (NC-030)"
        )
    return problems


def architecture_landlock_problems(root: Path = ROOT) -> list[str]:
    arch = root / "docs" / "ARCHITECTURE.md"
    if not arch.exists():
        return ["docs/ARCHITECTURE.md отсутствует"]
    return landlock_claim_problems(
        arch.read_text(encoding="utf-8", errors="replace"),
        landlock_application_present(root),
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="аудит стен ядра")
    parser.add_argument("config", nargs="?", help="имя конфига")
    parser.add_argument("--out", default="research/outputs/kernel-audit.txt")
    args = parser.parse_args(argv if argv is not None else sys.argv[1:])

    configs = [KERNEL / args.config] if args.config else sorted(KERNEL.glob("config-*"))
    lines = ["# Стены ядра: что есть, чего нет", ""]
    total_missing = 0
    for path in configs:
        if not path.exists():
            lines.append(f"{path.name}: файла нет")
            continue
        ok, missing = audit(path)
        total_missing += len(missing)
        lines.append(f"## {path.name}: стен {len(ok)} из {len(WALLS)}")
        lines.append("")
        if missing:
            lines.append("| нет стены | зачем нужна | сейчас |")
            lines.append("|---|---|---|")
            for name, why, actual in missing:
                note = NOT_OPTIONS.get(name)
                if note:
                    lines.append(f"| `{name}` | {why} | не применимо: {note} |")
                else:
                    lines.append(f"| `{name}` | {why} | {actual} |")
            lines.append("")
        else:
            lines.append("все стены на месте")
            lines.append("")
    lines.append(f"всего недостающих стен: {total_missing}")
    claim_problems = architecture_landlock_problems(ROOT)
    lines.append("")
    lines.append("## Заявление о Landlock (docs/ARCHITECTURE.md)")
    if claim_problems:
        for problem in claim_problems:
            lines.append(f"[FAIL] {problem}")
    else:
        lines.append("честно: процесс не применяет Landlock (ABI-проба — не граница; NC-030)")
    text = "\n".join(lines) + "\n"
    out = ROOT / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(text)
    return 1 if claim_problems else 0


if __name__ == "__main__":
    sys.exit(main())
