#!/usr/bin/env python3
"""Ежедневная фактическая сводка: STATUS.md (README не меняется — он входит в образ комнаты).

Запускается в GitHub Actions (daily-status) с GITHUB_TOKEN; без токена не запускать.
Пишет только публичные факты (commit/CI/release), без секретов/данных. При ошибке API
завершается ненулевым кодом — workflow не коммитит, остаётся последняя хорошая сводка.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATUS = ROOT / "STATUS.md"
README = ROOT / "README.md"
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OWNER = "mak777uh"


def api(url: str):
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {TOKEN}",
        "User-Agent": "herness-daily-status",
    })
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)


def main() -> int:
    if not TOKEN:
        print("GITHUB_TOKEN отсутствует: ежедневная сводка не обновляется", file=sys.stderr)
        return 2
    now = dt.datetime.now(dt.timezone.utc)
    date_ru = now.strftime("%d.%m.%Y")

    repo = api(f"https://api.github.com/repos/{OWNER}/herness")
    branch = repo.get("default_branch", "main")
    commit = api(f"https://api.github.com/repos/{OWNER}/herness/commits/{branch}")
    commit_sha = str(commit.get("sha", ""))[:7]
    commit_subject = str((commit.get("commit") or {}).get("message", "")).splitlines()[0][:160]
    runs = api(f"https://api.github.com/repos/{OWNER}/herness/actions/workflows/gates.yml/runs?branch={branch}&per_page=1")
    run = (runs.get("workflow_runs") or [None])[0]
    if run:
        ci = f"{run.get('status','?')}/{run.get('conclusion') or '—'} · [run]({run.get('html_url','')})"
    else:
        ci = "—"
    releases = api(f"https://api.github.com/repos/{OWNER}/herness/releases?per_page=30")
    stable = next((r for r in releases if not r.get("draft") and not r.get("prerelease") and r.get("tag_name") != "daily" and not str(r.get("tag_name", "")).startswith("ui-")), None)
    daily = next((r for r in releases if r.get("tag_name") == "daily"), None)
    ui_releases = [r for r in releases if str(r.get("tag_name", "")).startswith("ui-v") and not r.get("draft") and not r.get("prerelease")]
    def _ver(r):
        try:
            return tuple(int(x) for x in r.get("tag_name", "").split("ui-v", 1)[1].split("."))
        except Exception:
            return ()
    ui = max(ui_releases, key=_ver) if ui_releases else None

    def rel(r):
        if not r:
            return "—"
        return f"[{r.get('tag_name')}]({r.get('html_url')})"

    facts = "\n".join([
        "<!-- status-facts:begin -->",
        f"_Автообновление: {date_ru} (UTC). Факты — GitHub; фокус/известные проблемы — ниже, обновляются goal-review._",
        "",
        f"- **Runtime `{branch}`:** `{commit_sha}` — {commit_subject}",
        f"- **CI gates:** {ci}",
        f"- **Full bundle herness:** stable {rel(stable)} · rolling {rel(daily)}",
        f"- **UI herness-ui:** {rel(ui)}",
        "<!-- status-facts:end -->",
    ])
    old = STATUS.read_text(encoding="utf-8") if STATUS.exists() else (
        "# STATUS — актуальное состояние herness\n\n"
        "Ежедневная фактическая сводка. Идея/реализованное/план — в [README.md](README.md).\n\n"
        "<!-- status-facts:begin -->\n<!-- status-facts:end -->\n\n"
        "## Фокус и известные проблемы\n\n"
        "_Обновляется goal-review/lead; не автоматически._\n"
    )
    if "<!-- status-facts:begin -->" in old and "<!-- status-facts:end -->" in old:
        new = re.sub(r"<!-- status-facts:begin -->.*?<!-- status-facts:end -->", facts, old, flags=re.S)
    else:
        new = facts + "\n\n" + old
    STATUS.write_text(new, encoding="utf-8")

    print(f"status updated: {date_ru}; runtime {commit_sha}; stable {stable.get('tag_name') if stable else '—'}; ui {ui.get('tag_name') if ui else '—'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
