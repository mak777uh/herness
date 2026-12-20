"""T-414 red-baseline repro (before fix): GrepTool ignores _denied and reads unbounded;
webfetch passes caller max_bytes+1 straight to response.read.

Run: python lab/tasks/T-414-evidence/repro.py   (prints observed values, rc 0 always)
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from core.tools import GrepTool, ReadTool, ToolRouter  # noqa: E402
from core import webfetch  # noqa: E402


def main() -> int:
    root = Path(tempfile.mkdtemp(prefix="t414-repro-"))
    (root / "docs").mkdir()
    (root / ".env").write_text("API_KEY=supersecret-env-value\n", encoding="utf-8")
    (root / "credentials.yaml").write_text("password: supersecret-yaml-value\n", encoding="utf-8")
    (root / "docs" / "a.md").write_text("обычный документ\n", encoding="utf-8")
    print("ReadTool .env:", repr(ReadTool(root).run(".env").text.strip()))
    g = GrepTool(root)
    out = g.run("secret", glob="*", max_results=5000)
    print("GrepTool 'secret' (glob=*):", repr(out.text.strip()[:200]))
    print("GrepTool reads .env?", "supersecret-env-value" in out.text,
          "| reads credentials.yaml?", "supersecret-yaml-value" in out.text)
    # caller-controlled max_results beyond configured cap
    many = root / "many.txt"
    many.write_text("".join(f"hit line {i}\n" for i in range(300)), encoding="utf-8")
    out2 = g.run("hit line", glob="many.txt", max_results=100000)
    print("GrepTool max_results=100000 -> lines:", len(out2.text.splitlines()))
    # webfetch clamp today
    print("clamp_max_bytes(10**12):", webfetch.clamp_max_bytes(10 ** 12),
          "| webfetch.MAX_FETCH_BYTES present:", hasattr(webfetch, "MAX_FETCH_BYTES"),
          "| server cap:", getattr(webfetch, "MAX_FETCH_BYTES", webfetch.clamp_max_bytes(10 ** 12)))
    # router passes model-supplied integer straight through (monkeypatch fetch to observe arg)
    seen = {}

    def fake_fetch(url, max_bytes=0, *a, **k):
        seen["max_bytes"] = max_bytes
        return webfetch.WebResult(url=url, status=200, kind="ok", bytes_read=0, text="")

    orig = webfetch.fetch
    webfetch.fetch = fake_fetch
    try:
        ToolRouter(root).dispatch("fetch", {"url": "http://127.0.0.1:1/x", "max_bytes": 10 ** 12})
    finally:
        webfetch.fetch = orig
    print("ToolRouter passes model max_bytes to webfetch.fetch:", seen.get("max_bytes"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
