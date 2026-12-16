"""T-157: lightweight gate for big read-only task fix + W03 R16 / W18 pins.

Rust-поведение воспроизводится отдельно:
  cargo test --release --test t157_big_task
(в WSL с CARGO_HOME=/mnt/c/Users/Admin/.cargo и CARGO_TARGET_DIR=/tmp/t157-target).
Этот helper проверяет консистентность артефактов/пинов/документа без запуска
тяжёлой компиляции и без сети/active root/UI/state.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin import repo_digest, seal  # noqa: E402

CASES = []


def check(name, cond, detail=""):
    CASES.append((name, bool(cond), detail))


def main() -> int:
    loop = (ROOT / "core-rs/src/loopmod.rs").read_bytes()
    loop_text = loop.decode("utf-8")
    loop_hash = hashlib.sha256(loop).hexdigest()
    check("loopmod content-новизна: seen_results, stop_reason, новые stop-сообщения",
          "seen_results" in loop_text and "stop_reason" in loop_text
          and "provider-empty" in loop_text and "ошибка модели или провайдера" in loop_text
          and "seen_words" not in loop_text)
    check("loopmod W03 R16 checkout pin: all-CRLF 282102/5167, SHA-256 40341ac4…",
          len(loop) == 282102 and loop.count(b"\r\n") == 5167
          and loop_hash.startswith("40341ac4"))
    check("accept.py canonical pin b5a7c2f0… не изменён (R15)",
          repo_digest.repo_file_digest(ROOT / "bin/accept.py").startswith("b5a7c2f0"))
    carrier = ROOT / "lab/prereg/T157-BIG-TASKS-BASELINE.json"
    successor = ROOT / "lab/prereg/W03-REVIEW3-SUCCESSOR-BASELINE-R16.json"
    ok_seal_s = seal.verify(successor)[0]
    ok_seal_c = seal.verify(carrier)[0]
    succ = json.loads(successor.read_text(encoding="utf-8")) if successor.is_file() else {}
    car = json.loads(carrier.read_text(encoding="utf-8")) if carrier.is_file() else {}
    check("E-0192 carrier + E-0193 R16 sealed; авторизуют новый loopmod hash",
          ok_seal_s and ok_seal_c
          and succ.get("authorized_successor", {}).get("prereg") == "lab/prereg/T157-BIG-TASKS-BASELINE.json"
          and succ.get("authorized_successor", {}).get("sha256") == loop_hash
          and succ.get("baseline_sha256", {}).get("core-rs/src/loopmod.rs") == loop_hash
          and car.get("baseline_sha256", {}).get("core-rs/src/loopmod.rs") == loop_hash)
    w03 = (ROOT / "tests/test_w03_lifecycle_review3.py").read_text(encoding="utf-8")
    w18 = (ROOT / "tests/test_w18_clean_clone.py").read_text(encoding="utf-8")
    check("W03 review3: R16-блок + R15 skip loopmod (исторические R1..R15 не переписаны)",
          "SUCCESSOR-BASELINE-R16.json" in w03 and "T-157 successor R16" in w03
          and "continue  # loopmod авторизован T-157 successor R16" in w03)
    check("W18: новые CHECKOUT/BLOB пины (282102/5167, e273ffe0…)",
          "40341ac486ddc759474ec9bbaced12d60bab8612fa0afedc51bfb7d96fede1e7" in w18
          and "e273ffe0262d6091b9f2fbcbfb1f46d5598e626cfe6dbdc5d4217c73ed476d02" in w18
          and "len(checkout) == 282102" in w18 and "checkout.count(CRLF) == 5167" in w18)
    main = (ROOT / "core-rs/src/main.rs").read_text(encoding="utf-8")
    check("main.rs: скрытый дефолт 8 шагов заменён на 24/300; plan-prompt добавлен",
          "steps: 24, seconds: 300.0" in main
          and "steps: 8" not in main
          and "следующие диапазоны строк" in main
          and "Для больших read-only задач" in main)
    docs = (ROOT / "docs/BIG-TASKS-T157.md").read_text(encoding="utf-8")
    check("docs/BIG-TASKS-T157.md: H1/H2/H3/H4, R16 successor, evidence, границы",
          all(x in docs for x in ("H1", "H2", "H3", "H4", "R16", "max_steps: 24",
                                  "попыток = calls + 1", "не заявляет"))
          and (ROOT / "core-rs/tests/t157_big_task.rs").is_file())
    # Если явно попросили — прогоняем Rust probe (не по умолчанию: CI без cargo-сборки).
    if __import__("os").environ.get("T157_RUN_CARGO") == "1":
        proc = subprocess.run(
            ["cargo", "test", "--release", "--test", "t157_big_task", "--offline"],
            cwd=ROOT / "core-rs", capture_output=True, text=True, timeout=300)
        check("cargo test --release --test t157_big_task", proc.returncode == 0,
              (proc.stdout + proc.stderr)[-600:])
    failed = sum(1 for _, ok, _ in CASES if not ok)
    for name, ok, detail in CASES:
        print(f"[{'ok' if ok else 'FAIL'}] {name}" + (f" :: {detail}" if not ok and detail else ""))
    print(f"\nT-157: {len(CASES) - failed}/{len(CASES)} ok; провалов: {failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
