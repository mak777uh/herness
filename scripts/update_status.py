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
FULL_STABLE_RE = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")
UI_STABLE_RE = re.compile(r"^ui-v(\d+)\.(\d+)\.(\d+)$")
FULL_ROLLING_TAG = "daily"
UI_ROLLING_TAG = "ui-daily"


def classify_release(release) -> str | None:
    """Classify one GitHub release into one explicit, non-overlapping family.

    Families: full_stable (vX.Y.Z, never ui), full_rolling (exact daily),
    ui_stable (ui-vX.Y.Z), ui_rolling (exact ui-daily).

    Drafts and unknown tags never qualify. A prerelease flag excludes stable
    families; exact rolling tags may be prereleases (nightly semantics) but
    drafts never qualify. There is deliberately no "latest release at large".
    """
    if not isinstance(release, dict) or release.get("draft"):
        return None
    tag = str(release.get("tag_name") or "")
    if tag == FULL_ROLLING_TAG:
        return "full_rolling"
    if tag == UI_ROLLING_TAG:
        return "ui_rolling"
    if release.get("prerelease"):
        return None
    if FULL_STABLE_RE.fullmatch(tag):
        return "full_stable"
    if UI_STABLE_RE.fullmatch(tag):
        return "ui_stable"
    return None


def _stable_version(tag: str, pattern: re.Pattern) -> tuple[int, int, int] | None:
    match = pattern.fullmatch(tag)
    return tuple(int(part) for part in match.groups()) if match else None


def select_release_families(releases) -> dict:
    """Select independent releases per explicit family.

    Stable families use the highest numeric vX.Y.Z/UI-vX.Y.Z version (not API
    order). Exact rolling tags are selected independently, so a UI or rolling
    release published later never displaces the runtime full stable family.
    """
    picks = {
        "full_stable": None,
        "full_rolling": None,
        "ui_stable": None,
        "ui_rolling": None,
    }
    stable_versions: dict[str, tuple[int, int, int]] = {}
    for release in releases or []:
        family = classify_release(release)
        if family is None:
            continue
        if family in ("full_stable", "ui_stable"):
            tag = str(release.get("tag_name") or "")
            pattern = FULL_STABLE_RE if family == "full_stable" else UI_STABLE_RE
            version = _stable_version(tag, pattern)
            if version is None:
                continue
            if picks[family] is None or version > stable_versions[family]:
                picks[family] = release
                stable_versions[family] = version
        elif picks[family] is None:
            # Exact rolling tags are unique in GitHub releases; keep the first
            # occurrence deterministically and never let it populate stable.
            picks[family] = release
    return picks


def select_ci_run(runs, commit_sha: str):
    """Return the gates run whose head_sha is exactly the current commit SHA.

    Never fall back to the latest workflow run: an older commit's run must not
    be reported as CI for the current main commit. Missing/empty SHA or no
    matching run yields None.
    """
    wanted = str(commit_sha or "")
    if not wanted:
        return None
    for run in runs or []:
        if isinstance(run, dict) and str(run.get("head_sha") or "") == wanted:
            return run
    return None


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
    commit_sha_full = str(commit.get("sha", ""))
    commit_sha = commit_sha_full[:7]
    commit_subject = str((commit.get("commit") or {}).get("message", "")).splitlines()[0][:160]
    runs = api(f"https://api.github.com/repos/{OWNER}/herness/actions/workflows/gates.yml/runs?branch={branch}&per_page=100")
    workflow_runs = runs.get("workflow_runs") if isinstance(runs, dict) else []
    run = select_ci_run(workflow_runs, commit_sha_full)
    if run:
        ci = f"{run.get('status','?')}/{run.get('conclusion') or '—'} · [run]({run.get('html_url','')})"
    else:
        ci = "—"
    releases = api(f"https://api.github.com/repos/{OWNER}/herness/releases?per_page=30")
    families = select_release_families(releases)
    stable = families["full_stable"]
    daily = families["full_rolling"]
    ui = families["ui_stable"]
    ui_daily = families["ui_rolling"]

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
        f"- **UI herness-ui:** stable {rel(ui)} · rolling {rel(ui_daily)}",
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

    print(f"status updated: {date_ru}; runtime {commit_sha}; stable {stable.get('tag_name') if stable else '—'}; ui {ui.get('tag_name') if ui else '—'}; ui_rolling {ui_daily.get('tag_name') if ui_daily else '—'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
