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
    check("loopmod W03 R20 checkout pin: all-CRLF 308091/5694, SHA-256 8c48a570…",
          len(loop) == 308091 and loop.count(b"\r\n") == 5694
          and loop_hash.startswith("8c48a570"))
    check("accept.py canonical pin b5a7c2f0… не изменён (R15)",
          repo_digest.repo_file_digest(ROOT / "bin/accept.py").startswith("b5a7c2f0"))
    carrier = ROOT / "lab/prereg/T403-EGRESS-LOOPMOD-R1-BASELINE.json"
    successor = ROOT / "lab/prereg/W03-REVIEW3-SUCCESSOR-BASELINE-R20.json"
    old_carrier = ROOT / "lab/prereg/READ-DIGEST-SCOPE-R1-BASELINE.json"
    old_successor = ROOT / "lab/prereg/W03-REVIEW3-SUCCESSOR-BASELINE-R18.json"
    ok_seal_s = seal.verify(successor)[0]
    ok_seal_c = seal.verify(carrier)[0]
    ok_seal_old_s = seal.verify(old_successor)[0]
    ok_seal_old_c = seal.verify(old_carrier)[0]
    succ = json.loads(successor.read_text(encoding="utf-8")) if successor.is_file() else {}
    car = json.loads(carrier.read_text(encoding="utf-8")) if carrier.is_file() else {}
    old_succ = json.loads(old_successor.read_text(encoding="utf-8")) if old_successor.is_file() else {}
    check("E-0215 carrier + E-0216 R20 sealed; авторизуют новый loopmod hash; R18 historical sealed",
          ok_seal_s and ok_seal_c and ok_seal_old_s and ok_seal_old_c
          and succ.get("authorized_successor", {}).get("prereg") == "lab/prereg/T403-EGRESS-LOOPMOD-R1-BASELINE.json"
          and succ.get("authorized_successor", {}).get("sha256") == loop_hash
          and succ.get("baseline_sha256", {}).get("core-rs/src/loopmod.rs") == loop_hash
          and car.get("baseline_sha256", {}).get("core-rs/src/loopmod.rs") == loop_hash
          and old_succ.get("baseline_sha256", {}).get("core-rs/src/loopmod.rs") == "f3ac7e72e82288f307472f44475274ebf9e47fb72a2c7b9c5bf727d3685e70c5")
    w03 = (ROOT / "tests/test_w03_lifecycle_review3.py").read_text(encoding="utf-8")
    w18 = (ROOT / "tests/test_w18_clean_clone.py").read_text(encoding="utf-8")
    check("W03 review3: R20-блок + R19 skip loopmod (исторические R1..R19 не переписаны)",
          "SUCCESSOR-BASELINE-R20.json" in w03 and "T-403" in w03
          and "continue  # loopmod авторизован successor R20 (E-0216)" in w03
          and "SUCCESSOR-BASELINE-R19.json" in w03
          and "SUCCESSOR-BASELINE-R18.json" in w03)
    check("W18: новые CHECKOUT/BLOB пины R20 (308091/5694, 9e061e7d…)",
          "8c48a57075ecbe4d50920072d6805ef4de70e2be1d3f60c4865a14e14cd7fe13" in w18
          and "9e061e7d1d5d7d4323a87c353f80625cd46cff84c8a327fd1c75f16e676a5987" in w18
          and "len(checkout) == 308091" in w18 and "checkout.count(CRLF) == 5694" in w18
          and "len(blob) == 302397" in w18)
    main = (ROOT / "core-rs/src/main.rs").read_text(encoding="utf-8")
    check("main.rs: скрытый дефолт 8 шагов заменён на 24/300; plan-prompt добавлен",
          "steps: 24, seconds: 300.0" in main
          and "steps: 8" not in main
          and "следующие диапазоны строк" in main
          and "Для больших read-only задач" in main)
    docs = (ROOT / "docs/BIG-TASKS-T157.md").read_text(encoding="utf-8")
    check("docs/BIG-TASKS-T157.md: H1/H2/H3/H4, R16..R20 successor, evidence, границы",
          all(x in docs for x in ("H1", "H2", "H3", "H4", "R16", "R17", "R18", "R19", "R20", "max_steps: 24",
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
