#!/usr/bin/env python
"""Hidden-desktop hygiene: инвентарь окон + классификация + cleanup.

Правило (HD-EXECUTORS-R0 R2-9): на hidden desktop `herness` живут
только (а) инфраструктура пайплайна (CDP-Chrome :9333, hd_agent),
(б) осознанные тестовые окна текущей сессии. Всё остальное —
кандидат на закрытие.

Использование:
  python -B hd_gc.py            # инвентарь + классификация (read-only)
  python -B hd_gc.py --close    # закрыть окна класса 'stale'
  python -B hd_gc.py --close --older-than 3600  # только старше N сек
"""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from tools.av_desktop import HiddenDesktop  # noqa: E402

# (подстрока в имени окна или pid-исключение) -> класс
KEEP_PATTERNS = ("Chrome",)          # CDP-Chrome пайплайна
KEEP_PIDS = set()                    # pid'ы, которые нельзя трогать никогда

STALE_PATTERNS = ("Блокнот", "Notepad", "bench", "test", "Test",
                  "AUDIT-OPEN-QUESTIONS")


def classify(win: dict) -> str:
    name = win.get("name") or ""
    pid = win.get("pid")
    if pid in KEEP_PIDS:
        return "keep-pid"
    if any(p in name for p in KEEP_PATTERNS):
        return "keep-infra"
    if any(p in name for p in STALE_PATTERNS):
        return "stale"
    return "unknown"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--close", action="store_true")
    ap.add_argument("--older-than", type=float, default=0,
                    help="закрывать только окна старше N секунд (по окну нет "
                         "timestamp — применимо к 'stale' по запуску сессии)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    hd = HiddenDesktop(auto_spawn=True, timeout=30)
    r = hd.windows()
    wins = r.get("data", {}).get("windows", [])
    rows = []
    for w in wins:
        cls = classify(w)
        rows.append({**w, "class": cls})
    summary = {}
    for row in rows:
        summary[row["class"]] = summary.get(row["class"], 0) + 1

    closed = []
    if a.close:
        for row in rows:
            if row["class"] == "stale":
                cr = hd.close(hwnd=row["hwnd"])
                closed.append({"hwnd": row["hwnd"], "name": row["name"],
                               "ok": cr.get("ok"),
                               "alive": (cr.get("data") or {}).get(
                                   "window_still_alive")})

    out = {"windows": rows, "summary": summary,
           "closed": closed if a.close else None,
           "note": "unknown-класс не закрывается никогда — только stale"}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
    else:
        for row in rows:
            print(f"[{row['class']:>11}] hwnd={row['hwnd']} "
                  f"pid={row['pid']} {row['name'][:60]}")
        print("summary:", summary)
        if closed:
            print("closed:", len([c for c in closed if c["ok"]]), "/",
                  len(closed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
