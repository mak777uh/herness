"""T-272: offline fixtures for STATUS release families and CI SHA matching.

No network: all GitHub API calls are replaced by an in-memory fixture; the
real STATUS.md is never touched (temp file only).
"""
from __future__ import annotations

import importlib.util
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("update_status_t272", ROOT / "scripts/update_status.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

CURRENT = "0123456789abcdef0123456789abcdef01234567"
OLD = "fedcba9876543210fedcba9876543210fedcba98"
CASES = []


def check(name, cond):
    CASES.append((name, bool(cond)))


def rel(tag, *, draft=False, prerelease=False, at="2026-12-15T00:00:00Z"):
    return {"tag_name": tag, "draft": draft, "prerelease": prerelease,
            "html_url": f"https://github.com/mak777uh/herness/releases/tag/{tag}",
            "published_at": at}


def base_releases():
    return [
        rel("v9.9.9", draft=True, at="2026-12-18T00:00:00Z"),
        rel("v9.9.8", prerelease=True, at="2026-12-18T00:00:00Z"),
        rel("v2.0.0-beta", at="2026-12-18T00:00:00Z"),
        rel("ui-v9.9.9", draft=True, at="2026-12-18T00:00:00Z"),
        rel("ui-v9.9.8", prerelease=True, at="2026-12-18T00:00:00Z"),
        rel("ui-v2.0.0-rc", at="2026-12-18T00:00:00Z"),
        rel("random-latest", at="2026-12-18T00:00:00Z"),
        rel("v0.2.0", at="2026-12-15T00:00:00Z"),
        rel("v0.2.1", at="2026-12-15T01:00:00Z"),
        rel("ui-v0.2.5", at="2026-12-17T00:00:00Z"),
        rel("ui-v0.2.6", at="2026-12-17T01:00:00Z"),
        rel("ui-daily", at="2026-12-17T02:00:00Z"),
        rel("daily", at="2026-12-17T02:01:00Z"),
    ]


def api_fixture(runs, calls):
    def fake_api(url):
        calls.append(url)
        if "/repos/mak777uh/herness-ui" in url:
            raise AssertionError("old herness-ui repository must not be queried")
        if url.endswith("/repos/mak777uh/herness"):
            return {"default_branch": "main"}
        if "/commits/main" in url:
            return {"sha": CURRENT, "commit": {"message": "T-272 test commit\n\nbody"}}
        if "/actions/workflows/gates.yml/runs?" in url:
            return {"workflow_runs": runs}
        if "/releases?" in url:
            return base_releases()
        raise AssertionError(f"unexpected API URL: {url}")
    return fake_api


def run_main(runs):
    calls = []
    old_api = mod.api
    old_token = mod.TOKEN
    old_status = mod.STATUS
    try:
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / "STATUS.md"
            target.write_text("# STATUS\n\n<!-- status-facts:begin -->\nold\n<!-- status-facts:end -->\n\n## Focus\n\nkeep me\n", encoding="utf-8")
            mod.STATUS = target
            mod.TOKEN = "test-token"
            mod.api = api_fixture(runs, calls)
            rc = mod.main()
            text = target.read_text(encoding="utf-8")
            return rc, text, calls
    finally:
        mod.api = old_api
        mod.TOKEN = old_token
        mod.STATUS = old_status


def main() -> int:
    current_run = {"head_sha": CURRENT, "status": "completed", "conclusion": "success",
                   "html_url": "https://github.com/mak777uh/herness/actions/runs/222"}
    old_run = {"head_sha": OLD, "status": "completed", "conclusion": "failure",
               "html_url": "https://github.com/mak777uh/herness/actions/runs/111"}

    # Explicit, non-overlapping family classifier.
    check("families: vX.Y.Z full stable; ui-vX.Y.Z UI stable; daily/ui-daily rolling",
          mod.classify_release(rel("v1.2.3")) == "full_stable"
          and mod.classify_release(rel("ui-v1.2.3")) == "ui_stable"
          and mod.classify_release(rel("daily")) == "full_rolling"
          and mod.classify_release(rel("ui-daily")) == "ui_rolling")
    check("draft/prerelease/unknown never enter stable/UI stable",
          mod.classify_release(rel("v9.9.9", draft=True)) is None
          and mod.classify_release(rel("v9.9.8", prerelease=True)) is None
          and mod.classify_release(rel("ui-v9.9.9", draft=True)) is None
          and mod.classify_release(rel("ui-v9.9.8", prerelease=True)) is None
          and mod.classify_release(rel("v2.0.0-beta")) is None
          and mod.classify_release(rel("random")) is None)
    check("rolling exact tags: drafts rejected, prerelease rolling allowed (nightly semantics)",
          mod.classify_release(rel("daily", draft=True)) is None
          and mod.classify_release(rel("ui-daily", draft=True)) is None
          and mod.classify_release(rel("daily", prerelease=True)) == "full_rolling"
          and mod.classify_release(rel("ui-daily", prerelease=True)) == "ui_rolling")
    picks = mod.select_release_families(base_releases())
    check("independence: UI published later than runtime does not displace full stable",
          picks["full_stable"]["tag_name"] == "v0.2.1"
          and picks["ui_stable"]["tag_name"] == "ui-v0.2.6")
    check("rolling newer than both selected independently; draft/prerelease/unknown excluded",
          picks["full_rolling"]["tag_name"] == "daily"
          and picks["ui_rolling"]["tag_name"] == "ui-daily"
          and "9.9" not in str(picks) and "beta" not in str(picks) and "rc" not in str(picks))
    check("stable version selection uses numeric order, not API order",
          mod.select_release_families([rel("v0.10.0"), rel("v0.9.9"), rel("ui-v0.10.0"), rel("ui-v0.9.9")])["full_stable"]["tag_name"] == "v0.10.0"
          and mod.select_release_families([rel("v0.10.0"), rel("v0.9.9"), rel("ui-v0.10.0"), rel("ui-v0.9.9")])["ui_stable"]["tag_name"] == "ui-v0.10.0")

    # CI SHA matching helpers.
    check("CI: older SHA is not accepted",
          mod.select_ci_run([old_run], CURRENT) is None)
    check("CI: same SHA accepted even when a newer old-SHA run is first in list",
          mod.select_ci_run([old_run, current_run], CURRENT) is current_run)
    check("CI: empty commit SHA never matches",
          mod.select_ci_run([current_run], "") is None)

    # Same-SHA run older in API list: main must report current run, not latest old.
    rc, text, calls = run_main([old_run, current_run])
    check("main same SHA: reports matching current run, not latest old SHA",
          rc == 0 and "CI gates:** completed/success · [run](https://github.com/mak777uh/herness/actions/runs/222)" in text
          and "actions/runs/111" not in text)
    check("main same SHA: four explicit families in STATUS output",
          "**Full bundle herness:** stable [v0.2.1](" in text
          and "rolling [daily](" in text
          and "**UI herness-ui:** stable [ui-v0.2.6](" in text
          and "rolling [ui-daily](" in text)
    check("main same SHA: draft/prerelease/unknown tags absent from STATUS output",
          all(x not in text for x in ("v9.9.9", "ui-v9.9.9", "v9.9.8", "ui-v9.9.8", "v2.0.0-beta", "ui-v2.0.0-rc", "random-latest")))
    check("main same SHA: old herness-ui repo never queried; no network (fake API only)",
          rc == 0 and all("/repos/mak777uh/herness-ui" not in url for url in calls)
          and any("/actions/workflows/gates.yml/runs?" in url for url in calls)
          and "## Focus" in text and "keep me" in text)
    check("main same SHA: API call list has no unexpected endpoint",
          len(calls) == 4 and all("api.github.com/repos/mak777uh/herness" in url for url in calls))

    # Latest workflow run is on an old SHA and no matching SHA exists: show no CI, not the old run.
    rc2, text2, calls2 = run_main([old_run])
    check("main latest old SHA only: CI gates is —, old run URL absent",
          rc2 == 0 and "CI gates:** —" in text2 and "actions/runs/111" not in text2)
    check("main latest old SHA only: stable/UI families still correct; no herness-ui query",
          "[v0.2.1](" in text2 and "[ui-v0.2.6](" in text2
          and "rolling [ui-daily](" in text2
          and all("/repos/mak777uh/herness-ui" not in url for url in calls2))
    check("main latest old SHA only: same explicit API endpoints (no fallback/latest workaround)",
          len(calls2) == 4)
    check("main with no same-SHA run never falls back to old run",
          "https://github.com/mak777uh/herness/actions/runs/111" not in text2)

    failed = sum(1 for _, ok in CASES if not ok)
    for name, ok in CASES:
        print(f"[{'ok' if ok else 'FAIL'}] {name}")
    print(f"\nT-272 update_status: {len(CASES) - failed}/{len(CASES)} ok; провалов: {failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
