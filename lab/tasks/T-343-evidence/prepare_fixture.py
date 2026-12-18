#!/usr/bin/env python3
"""T-343: build a synthetic temp-home/root fixture for UI screenshots (no active data/keys)."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = ROOT / "lab" / "tasks" / "T-343-evidence"
BASE = Path(r"C:\111\herness-lab\temp-ui-t343")
TEMPLATE = BASE / "template"
HOME = TEMPLATE / "home"
ROOT_FIX = TEMPLATE / "root"
ENV = TEMPLATE / "env"

if BASE.exists():
    shutil.rmtree(BASE)
for d in [HOME / "data" / "sessions" / "main", HOME / "data" / "chats",
          ROOT_FIX / "intake", ROOT_FIX / "runs" / "telemetry",
          ROOT_FIX / "lab", ROOT_FIX / "core-rs" / "boot", ROOT_FIX / "docs",
          ROOT_FIX / "bin", ENV / "secrets"]:
    d.mkdir(parents=True, exist_ok=True)

now = datetime.now(timezone.utc)
local = now + timedelta(hours=3)
stamp = now.strftime("%Y%m%dT%H%M%SZ")

# --- minimal temp root (fingerprint/cache makes readiness ok without active room) ---
(ROOT_FIX / "lab" / "room.json").write_text(
    '{"version":1,"note":"T-343 synthetic temp UI fixture; not active room"}\n', encoding="utf-8")
for rel, content in {
    "core-rs/acc.img": b"T299-SYNTHETIC-TEMP-ROOM-IMAGE-NOT-REAL\n",
    "core-rs/hs-core": b"T299 synthetic hs-core placeholder\n",
    "core-rs/boot/vmlinuz-own-hardened2": b"T299 synthetic kernel placeholder\n",
    "core-rs/boot/initramfs.cpio.gz": b"T299 synthetic initramfs placeholder\n",
    "README.md": "herness — synthetic temp fixture for UI-VISUAL (not active).\n",
    "CLAIMS.md": "T-343 synthetic fixture; no production claims.\n",
    "NOT-CLAIMED.md": "T-343 synthetic fixture; no production claims.\n",
}.items():
    p = ROOT_FIX / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
(ROOT_FIX / "docs" / "STATUS.md").write_text("T-343 synthetic STATUS fixture\n", encoding="utf-8")
(ROOT_FIX / "docs" / "RECOVERY.md").write_text("T-343 synthetic RECOVERY fixture\n", encoding="utf-8")
(ROOT_FIX / "bin" / "placeholder.txt").write_text("T-343 synthetic bin fixture\n", encoding="utf-8")

# --- synthetic metrics / usage ---
metrics = []
for i, (minutes, calls, out, wall, ttft) in enumerate([
    (12, 2, 210, 4200, 680),
    (9, 4, 380, 8100, 920),
    (6, 3, 260, 5600, 740),
    (3, 1, 90, 2100, 410),
    (1, 3, 340, 6300, 640),
], 1):
    metrics.append({
        "at": (local - timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%S"),
        "kind": "room", "cell_id": "main", "session_id": "main-default",
        "model": "deepseek-v4.1-flash", "wall_ms": wall, "ttft_ms": ttft,
        "gen_ms": wall - ttft, "usage": {
            "input_tokens": 1800 + i * 170, "output_tokens": out,
            "cache_read_tokens": 256 + i * 32, "cache_write_tokens": None,
            "reasoning_tokens": 40 + i * 11, "estimated": False,
        },
        "context_window": 1000000, "tokens_per_second": 55.0 + i * 6.2,
        "speed_estimated": False, "context_used_tokens": 1800 + i * 170,
        "context_used_pct": 0.18 + i * 0.017, "note": None,
    })
(HOME / "data" / "metrics.jsonl").write_text(
    "\n".join(json.dumps(m, ensure_ascii=False) for m in metrics) + "\n", encoding="utf-8")

# --- synthetic board tasks ---
tasks = {
    "version": 1, "seq": 5,
    "tasks": [
        {
            "id": "T-343", "subject": "Свежий UI-VISUAL аудит после изменений 17.12",
            "description": "Temp-home снимки: 1280×720, 1536×864, узкое окно; без /ask.",
            "status": "in_progress", "owner": "room-ui", "created_by": "owner",
            "created_at": "2026-12-18T19:40:00", "claimed_at": "2026-12-18T19:41:00",
            "completed_at": None, "blocked_by": [], "result": None,
            "priority": "high", "tags": ["ui", "visual"], "session_id": "main-default",
            "main_id": "main",
        },
        {
            "id": "T-300", "subject": "Проверить вложения и плюс-меню на узком окне",
            "description": "Снимки с чипами вложений и фокусом композера.", "status": "pending",
            "owner": None, "created_by": "owner", "created_at": "2026-12-18T19:42:00",
            "claimed_at": None, "completed_at": None, "blocked_by": ["T-343"], "result": None,
            "priority": "normal", "tags": ["ui"], "session_id": "main-default", "main_id": "main",
        },
        {
            "id": "T-298", "subject": "UI-VISUAL 15.12 — старый набор снимков",
            "description": "Архивный снимок до изменений 17.12.", "status": "completed",
            "owner": "room-ui", "created_by": "owner", "created_at": "2026-12-15T15:00:00",
            "claimed_at": "2026-12-15T15:05:00", "completed_at": "2026-12-15T16:00:00",
            "blocked_by": [], "result": {"verdict": "PASS", "answer": "Старый набор снят.", "run_id": "", "evidence": ""},
            "priority": "normal", "tags": ["ui", "archive"], "session_id": "main-default", "main_id": "main",
        },
        {
            "id": "T-297", "subject": "Проверка ссылок и скриншотов",
            "description": "Быстрая проверка после вложений.", "status": "completed",
            "owner": "room-ui", "created_by": "owner", "created_at": "2026-12-18T17:00:00",
            "claimed_at": "2026-12-18T17:01:00", "completed_at": "2026-12-18T17:10:00",
            "blocked_by": [], "result": {"verdict": "PASS", "answer": "Ссылки в порядке.", "run_id": "", "evidence": ""},
            "priority": "normal", "tags": ["docs"], "session_id": "main-default", "main_id": "main",
        },
    ],
}
(HOME / "data" / "tasks.json").write_text(json.dumps(tasks, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

# --- synthetic chat rows (main default session) ---
def row(task, answer, verdict, seconds, at, *, user_message=None, diagnostic=None,
        actions=None, todos=None, files=None, extra=None):
    r = {
        "task": task, "answer": answer, "verdict": verdict, "seconds": seconds, "at": at,
        "user_message": user_message, "diagnostic": diagnostic,
        "actions": actions or [], "todos": todos or [], "pending": False,
    }
    if files:
        r["files"] = files
    if extra:
        r.update(extra)
    return r

history = [
    row("Старый вопрос по README", "Старый прогон: README.md:3 согласуется с внедрением.",
        "PASS", 8.4, "2026-12-15T12:00:00", user_message="Старый прогон: README.md:3 согласуется с внедрением."),
    row("Старый сбой проверки", "остановлен: шаги кончились (24)", "FAIL", 4.2,
        "2026-12-15T12:10:00", user_message="Не смог продвинуться по задаче — попробуй переформулировать или разбить её на части.",
        diagnostic="accept-run exit=1; старый диагностический след"),
    row("Архив: проверка ссылок", "Ссылки в порядке: 24/24.", "PASS", 6.1,
        "2026-12-15T12:20:00", user_message="Ссылки в порядке: 24/24."),
    row("Архив: сверка STATUS", "STATUS.md: раздел «Сейчас» согласован с README.", "PASS", 7.7,
        "2026-12-15T12:30:00", user_message="STATUS.md: раздел «Сейчас» согласован с README."),
    row("Сколько строк в NOT-CLAIMED.md? Ответь только числом.",
        "44 — /mnt/NOT-CLAIMED.md:44 «NC-029»", "PASS", 6.3, "2026-12-18T18:10:00",
        user_message="В файле 44 строки.",
        actions=[
            {"kind": "Model", "title": "Запрос к модели", "args": "deepseek-v4.1-flash", "status": "Done", "call": 1},
            {"kind": "Tool", "title": "read", "args": "/mnt/NOT-CLAIMED.md", "status": "Done"},
        ],
        todos=[
            {"content": "Прочитать NOT-CLAIMED.md", "status": "completed"},
            {"content": "Посчитать строки", "status": "completed"},
            {"content": "Ответить только числом", "status": "completed"},
        ],
        extra={"latency_breakdown": {
            "wall_ms": 6300, "provider_ms": 4200, "room_ms": 900, "ttft_ms": 640,
            "calls": 2, "output_tokens": 158, "reasoning_tokens": 80,
            "reasoning_effort": "high", "status": "PASS",
        }},
    ),
    row("Проверь /mnt/parts/VecDHT/README.md",
        "Ошибка: Wsl/E_ACCESSDENIED rc=-1", "FAIL", 12.7,
        "2026-12-18T18:12:00",
        user_message="Сервис временно недоступен, попробуй ещё раз",
        diagnostic="accept-run exit=1: Wsl/E_ACCESSDENIED; run=T-20261217T181200-demo; journal=error",
        actions=[
            {"kind": "Model", "title": "Запрос к модели", "args": "deepseek-v4.1-flash", "status": "Done", "call": 1},
            {"kind": "Tool", "title": "read", "args": "/mnt/parts/VecDHT/README.md", "status": "Failed"},
            {"kind": "Tool", "title": "list", "args": "/mnt/parts", "status": "Done"},
        ],
        extra={"latency_breakdown": {
            "wall_ms": 12700, "provider_ms": 10400, "room_ms": 1100, "ttft_ms": 710,
            "calls": 5, "output_tokens": 420, "reasoning_tokens": 230,
            "reasoning_effort": "high", "status": "FAIL",
        }},
    ),
    row("Сверь README.md и NOT-CLAIMED.md",
        "DONE Сверка завершена; источники /mnt/README.md:3 и /mnt/NOT-CLAIMED.md:7.",
        "PASS", 9.8, "2026-12-18T18:14:00",
        user_message=(
            "Сверил два документа: **README** — назначение и режимы, "
            "**NOT-CLAIMED** — чего нельзя утверждать.\n\n"
            "Источники: /mnt/README.md:3, /mnt/NOT-CLAIMED.md:7."
        ),
        actions=[
            {"kind": "Model", "title": "Запрос к модели", "args": "deepseek-v4.1-flash", "status": "Done", "call": 1},
            {"kind": "Tool", "title": "read", "args": "/mnt/README.md", "status": "Done"},
            {"kind": "Tool", "title": "read", "args": "/mnt/NOT-CLAIMED.md", "status": "Done"},
        ],
        files=["файл: README.md (33.5 КБ)", "файл: NOT-CLAIMED.md (16.7 КБ)"],
        extra={"latency_breakdown": {
            "wall_ms": 9800, "provider_ms": 7300, "room_ms": 1050, "ttft_ms": 590,
            "calls": 3, "output_tokens": 280, "reasoning_tokens": 140,
            "reasoning_effort": "high", "status": "PASS",
        }},
    ),
]
(ROOT_FIX / "intake" / "history.jsonl").write_text(
    "\n".join(json.dumps(r, ensure_ascii=False) for r in history) + "\n", encoding="utf-8")

# --- non-default sessions (visible in sidebar / session switching) ---
s2 = [row("Сверь STATUS.md и README.md", "STATUS и README согласованы по разделу «Сейчас».",
          "PASS", 5.1, "2026-12-18T17:20:00", user_message="STATUS и README согласованы по разделу «Сейчас».")]
s3 = [row("Проверь ссылки в docs", "Проверено 24 ссылки, битых нет.",
          "PASS", 3.4, "2026-12-18T16:50:00", user_message="Проверено 24 ссылки, битых нет.")]
(HOME / "data" / "sessions" / "main" / "s2.jsonl").write_text(
    "\n".join(json.dumps(r, ensure_ascii=False) for r in s2) + "\n", encoding="utf-8")
(HOME / "data" / "sessions" / "main" / "s3.jsonl").write_text(
    "\n".join(json.dumps(r, ensure_ascii=False) for r in s3) + "\n", encoding="utf-8")
p2 = [row("Проверь README.md", "README.md:3 — описание herness.", "PASS", 2.9,
          "2026-12-18T16:30:00", user_message="README.md:3 — описание herness.")]
(HOME / "data" / "chats" / "project-2.jsonl").write_text(
    "\n".join(json.dumps(r, ensure_ascii=False) for r in p2) + "\n", encoding="utf-8")

state = {
    "version": 2,
    "settings": {
        "root": str(ROOT_FIX), "model": "deepseek-v4.1-flash-1214",
        "reasoning_effort": "high", "bridge_port": 8790,
        "upstream": "https://token-plan.maas.qwencloudapi.com/compatible-mode/v1/chat/completions",
        "max_goal_rounds": 5, "usage": "compact", "reduce_motion": True,
        "text_scale": 100, "agent_can_set_rounds": True,
    },
    "cells": [
        {"id": "main", "name": "Главная", "role": "main", "parent": None, "created_at": "2026-12-18T19:00:00"},
        {"id": "project-2", "name": "Проект 2", "role": "main", "parent": None, "created_at": "2026-12-18T19:05:00"},
    ],
    "active_cell": "main",
    "sessions": [
        {"id": "main-default", "cell_id": "main", "title": "Главная", "created_at": "2026-12-18T19:00:00",
         "updated_at": "2026-12-18T19:30:00", "file": "@root-history", "goal": None, "archived": False},
        {"id": "s2", "cell_id": "main", "title": "Сверка STATUS и README", "created_at": "2026-12-18T17:15:00",
         "updated_at": "2026-12-18T17:20:00", "file": "sessions/main/s2.jsonl", "goal": None, "archived": False},
        {"id": "s3", "cell_id": "main", "title": "Проверка ссылок", "created_at": "2026-12-18T16:45:00",
         "updated_at": "2026-12-18T16:50:00", "file": "sessions/main/s3.jsonl", "goal": None, "archived": False},
        {"id": "project-2-default", "cell_id": "project-2", "title": "Главная", "created_at": "2026-12-18T19:05:00",
         "updated_at": "2026-12-18T19:06:00", "file": "chats/project-2.jsonl", "goal": None, "archived": False},
    ],
    "active_sessions": {"main": "main-default", "project-2": "project-2-default"},
    "schedules": [],
    "continuous": {"enabled": False},
}
(HOME / "data" / "state.json").write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
# dummy env only: never active keys. Active bridge health is read-only; fallback would read these placeholders.
(ENV / "secrets" / "bailian_key.txt").write_text("T299-PLACEHOLDER-NOT-A-REAL-KEY\n", encoding="utf-8")
(ENV / "bridge-token.txt").write_text("T299-PLACEHOLDER-NOT-A-REAL-TOKEN\n", encoding="utf-8")

# compile fingerprint helper (outside repo) and create matching ok cache.
helper_exe = BASE / "fingerprint.exe"
subprocess.run([
    "rustc", str(EV / "fingerprint.rs"), "-O", "-o", str(helper_exe),
], check=True)
fp = subprocess.check_output([str(helper_exe), str(ROOT_FIX)], text=True).strip()
cache = {
    "ok": True, "checked_at": local.strftime("%Y-%m-%dT%H:%M:%S"),
    "checked_at_unix": int(now.timestamp()), "fingerprint": fp,
    "problems": [], "deep": True, "duration_ms": 1,
}
(HOME / "data" / "room-check.json").write_text(json.dumps(cache, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

# manifest of template hashes.
manifest = {
    "created_at_utc": now.isoformat(), "stamp": stamp, "base": str(BASE), "template": str(TEMPLATE),
    "home": str(HOME), "root": str(ROOT_FIX), "env": str(ENV),
    "fingerprint": fp,
    "files": {},
    "note": "Synthetic fixture only; no active data/keys; bridge health is read-only localhost; HERNESS_ENV_DIR points here with dummy placeholders.",
}
for p in sorted(TEMPLATE.rglob("*")):
    if p.is_file():
        manifest["files"][str(p.relative_to(TEMPLATE)).replace("\\", "/")] = {
            "sha256": hashlib.sha256(p.read_bytes()).hexdigest(), "bytes": p.stat().st_size,
        }
(EV / "fixture-manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
(EV / "fixture-path.txt").write_text(str(BASE) + "\n", encoding="utf-8")
print(json.dumps({"base": str(BASE), "template": str(TEMPLATE), "fingerprint": fp,
                  "history_rows": len(history), "tasks": len(tasks["tasks"]),
                  "metrics": len(metrics), "manifest_files": len(manifest["files"])}, ensure_ascii=False, indent=2))
