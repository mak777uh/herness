#!/usr/bin/env python3
"""Обновляет блок актуальной ежедневной сборки в README между маркерами.

Вызывается daily-release workflow после сборки; не трогает остальной README.
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

START = "<!-- DAILY_INSTALL:START -->"
END = "<!-- DAILY_INSTALL:END -->"
BASE = "https://github.com/mak777uh/herness"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True)
    ap.add_argument("--commit", required=True)
    ap.add_argument("--readme", default=str(Path(__file__).resolve().parents[1] / "README.md"))
    args = ap.parse_args()

    path = Path(args.readme)
    text = path.read_text(encoding="utf-8")
    if START not in text or END not in text:
        raise SystemExit("README.md: нет маркеров DAILY_INSTALL:START/END")

    block = f"""{START}
### Актуальная ежедневная сборка (daily)

_Обновляется автоматически раз в сутки (03:00 UTC). Последняя сборка: {args.date}; коммит `{args.commit[:7]}`._

- [herness-ui-windows-x64.zip]({BASE}/releases/download/ui-daily/herness-ui-windows-x64.zip) — portable (exe + cli + ico + README/INSTALL + LICENSES)
- **Полный бандл herness (runtime + UI):** [herness v0.2.1 — full bundle](https://github.com/mak777uh/herness/releases/tag/v0.2.1) · [herness daily — full bundle](https://github.com/mak777uh/herness/releases/tag/daily) · установщик [install.ps1](https://github.com/mak777uh/herness/releases/download/v0.2.1/install.ps1)
- [herness-ui.exe]({BASE}/releases/download/ui-daily/herness-ui.exe) · [herness-cli.exe]({BASE}/releases/download/ui-daily/herness-cli.exe) · [SHA256SUMS.txt]({BASE}/releases/download/ui-daily/SHA256SUMS.txt)
- [Релиз ui-daily]({BASE}/releases/tag/ui-daily) · [все релизы]({BASE}/releases) · стабильные версии — теги `ui-v*`.
- Установка: [INSTALL.md](INSTALL.md). Runtime herness — отдельно; ключи в архив не входят; комната работает только на чтение.
{END}"""

    new, n = re.subn(re.escape(START) + r".*?" + re.escape(END), lambda _m: block, text, flags=re.S)
    if n != 1:
        raise SystemExit(f"README.md: ожидался 1 блок, найдено {n}")
    path.write_text(new, encoding="utf-8", newline="\n")
    print(f"README updated: {path} (commit {args.commit[:7]})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
