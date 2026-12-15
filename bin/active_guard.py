"""D-90/BUG-017: guard против пересборки активного root во время прогона/свежего intake.

Проверяется только настоящий активный checkout (ROOT/.git — каталог); temp-root и
release-копии без .git не блокируются. Блокируем:
- свежий pending intake (intake/T-*.json моложе ACTIVE_PENDING_SEC) — критерий уже
  создан, прогон/воркер ещё может идти;
- незавершённый stream.jsonl (последнее событие не done) моложе ACTIVE_STREAM_SEC.
Старый pending intake (например, оставленный владельцем для «Повторить») не блокирует
вечную пересборку, но активный прогон с новым intake/stream — блокирует всегда.

    python bin/active_guard.py --root <root>   # rc=1 если пересборка запрещена
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ACTIVE_PENDING_SEC = 15 * 60
ACTIVE_STREAM_SEC = 30 * 60
ROOT = Path(__file__).resolve().parents[1]


def _active_worker() -> list[str]:
    """Активный воркер прогона: accept-run.ps1 или warm_room.py --ask (Windows)."""
    if os.name != "nt":
        return []
    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match "
             "'accept-run\\.ps1|warm_room\\.py\\s+--ask' } | ForEach-Object { "
             "\"$($_.ProcessId):$($_.Name)\" }"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=15,
        )
        lines = [line.strip() for line in (proc.stdout or "").splitlines() if line.strip()]
        return [f"активный воркер: {line}" for line in lines[:3]]
    except (OSError, subprocess.SubprocessError):
        return []


def detect(root: Path, now: float | None = None) -> list[str]:
    root = Path(root).resolve()
    if not (root / ".git").is_dir():
        return []  # temp-root, релизная копия или worktree — активный root не трогаем
    now = time.time() if now is None else now
    reasons: list[str] = _active_worker()
    intake = root / "intake"
    if intake.is_dir():
        fresh = []
        for path in sorted(intake.glob("T-*.json")):
            try:
                age = now - path.stat().st_mtime
            except OSError:
                continue
            if age < ACTIVE_PENDING_SEC:
                fresh.append(f"{path.name} ({int(age)}s)")
        if fresh:
            reasons.append("pending intake: " + ", ".join(fresh[:3]))
    stream = root / "runs" / "accept" / "stream.jsonl"
    if stream.exists():
        try:
            age = now - stream.stat().st_mtime
            last = None
            for line in stream.read_text(encoding="utf-8", errors="replace").splitlines():
                line = line.strip()
                if line:
                    try:
                        last = json.loads(line)
                    except ValueError:
                        pass
            if age < ACTIVE_STREAM_SEC and (not last or last.get("type") != "done"):
                reasons.append(
                    "незавершённый stream.jsonl: последнее событие "
                    f"{last.get('type') if last else '?'}, возраст {int(age)}s"
                )
        except OSError:
            pass
    return reasons


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="guard активного root (D-90/BUG-017)")
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv if argv is not None else sys.argv[1:])
    reasons = detect(Path(args.root))
    if args.json:
        print(json.dumps({"blocked": bool(reasons), "reasons": reasons}, ensure_ascii=False))
    elif reasons:
        for reason in reasons:
            print(f"[BLOCK] {reason}", file=sys.stderr)
        print("пересборка активного root запрещена: идёт прогон или свежий pending intake "
              "(D-90/BUG-017); используйте temp-root или дождитесь завершения", file=sys.stderr)
    else:
        print("active guard: ok")
    return 1 if reasons else 0


if __name__ == "__main__":
    sys.exit(main())
