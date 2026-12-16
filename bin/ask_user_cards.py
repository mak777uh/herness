#!/usr/bin/env python3
"""T-160: owner-only CLI для карточек ask_user (list / answer / skip / batch).

    python bin/ask_user_cards.py --root <root> list [--all]
    python bin/ask_user_cards.py --root <root> answer CARD_ID --answers-file file.json
    python bin/ask_user_cards.py --root <root> skip CARD_ID
    python bin/ask_user_cards.py --root <root> batch --items-file file.json

Карточки копятся и остаются отвечаемыми; skip и таймаут — не согласие.
CLI — для владельца/хоста; сабагент не должен использовать его как обход.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.ask_user import AskUserError, QuestionCardStore  # noqa: E402


def _load(value: str, path: str) -> object:
    if path:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    if value:
        return json.loads(value)
    raise SystemExit("нужен --answers-file/--items-file или --answers-json")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="T-160 owner-only ask_user cards CLI")
    ap.add_argument("--root", default=".")
    sub = ap.add_subparsers(dest="cmd", required=True)
    lst = sub.add_parser("list")
    lst.add_argument("--all", action="store_true")
    ans = sub.add_parser("answer")
    ans.add_argument("card_id")
    ans.add_argument("--answers-file", default="")
    ans.add_argument("--answers-json", default="")
    sk = sub.add_parser("skip")
    sk.add_argument("card_id")
    batch = sub.add_parser("batch")
    batch.add_argument("--items-file", default="")
    batch.add_argument("--items-json", default="")
    exp = sub.add_parser("expire")
    exp.add_argument("card_id")
    args = ap.parse_args(argv)
    store = QuestionCardStore(args.root)
    try:
        if args.cmd == "list":
            cards = store.list_cards() if args.all else store.open_cards()
            print(json.dumps(cards, ensure_ascii=False, indent=2))
            return 0
        if args.cmd == "answer":
            delivery = store.answer(args.card_id, _load(args.answers_json, args.answers_file),
                                    actor="owner")
            print(json.dumps(delivery, ensure_ascii=False, indent=2))
            return 0
        if args.cmd == "skip":
            delivery = store.answer(args.card_id, None, actor="owner", skip=True)
            print(json.dumps(delivery, ensure_ascii=False, indent=2))
            return 0
        if args.cmd == "batch":
            items = _load(args.items_json, args.items_file)
            print(json.dumps(store.answer_batch(items, actor="owner"), ensure_ascii=False, indent=2))
            return 0
        if args.cmd == "expire":
            print(json.dumps(store.expire(args.card_id), ensure_ascii=False, indent=2))
            return 0
    except (AskUserError, ValueError, OSError) as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
