"""T-133/D-92: runtime/host hook — маркер главного → pending-заявка T-130.

Читает ТОЛЬКО финальный ответ главного (`run/end` из HSJ-журнала) и вызывает
`core.self_spawn.request_from_markers`: создаются только pending-заявки (лимиты и
аудит T-130), state не меняется, approve/deny не вызываются. Ошибки/мусор/злые
маркеры не создают ячейку/заявку; хук не должен ронять прогон.

    python bin/self_spawn_hook.py --journal runs/accept/journal.bin --ui-home <дом UI> --parent main
    python bin/self_spawn_hook.py --text "..." --ui-home <дом UI>
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin import user_message  # noqa: E402
from core.self_spawn import SelfSpawnError, request_from_markers  # noqa: E402


def process_journal(ui_home: str | Path, journal: str | Path | None = None, *,
                    text: str | None = None, parent_id: str = "main",
                    requester: str = "agent-main", trace_id: str | None = None,
                    limit: int = 2) -> dict:
    """Выделить маркер из ответа и создать только pending-заявки; state не трогаем."""
    raw = ""
    error = ""
    if text is not None:
        raw = text
    elif journal is not None:
        path = Path(journal)
        try:
            if path.is_file():
                raw = user_message.raw_answer(path.read_bytes())
            else:
                error = "journal_missing"
        except OSError:
            error = "journal_unreadable"
    else:
        error = "no_source"
    if error:
        return {"markers": 0, "requests": [], "refused": [], "error": error}
    try:
        result = request_from_markers(ui_home, parent_id, raw, requester=requester,
                                      trace_id=trace_id, limit=limit)
    except SelfSpawnError as exc:
        return {"markers": 0, "requests": [], "refused": [exc.code], "error": "hook_refused"}
    except Exception:  # noqa: BLE001 — хук не должен ронять прогон/падать на мусоре
        return {"markers": 0, "requests": [], "refused": [], "error": "hook_error"}
    return {
        "markers": result.get("markers", 0),
        "requests": [
            {k: item.get(k) for k in ("id", "parent_id", "name", "status", "at") if item.get(k) is not None}
            for item in result.get("requests", [])
        ],
        "refused": result.get("refused", []),
        "error": "",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="self-spawn hook: marker -> pending request")
    parser.add_argument("--journal", default=None)
    parser.add_argument("--text", default=None)
    parser.add_argument("--ui-home", required=True)
    parser.add_argument("--parent", default="main")
    parser.add_argument("--requester", default="agent-main")
    parser.add_argument("--trace-id", default=None)
    parser.add_argument("--limit", type=int, default=2)
    args = parser.parse_args(argv)
    result = process_journal(args.ui_home, args.journal, text=args.text,
                             parent_id=args.parent, requester=args.requester,
                             trace_id=args.trace_id, limit=args.limit)
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
