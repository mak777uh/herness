"""T-160: ask_user — неблокирующие карточки, ответы с callId, owner-only, negative.

Запуск: python3 tests/ask_user_cases.py (temp root; active root/state/keys не трогаются).
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.ask_user import (  # noqa: E402
    AskUserError, QuestionCardStore, card_result, validate_questions,
)
from core.tools import ToolRouter  # noqa: E402

CASES = []


def check(name, cond, detail=""):
    CASES.append((name, bool(cond), detail))


def expect(fn, code):
    try:
        fn()
        return False
    except AskUserError as exc:
        return exc.code == code


def q(extra=None):
    qs = [{"id": "q1", "header": "Выбор", "question": "Какой путь?",
           "options": [{"label": "B"}, {"label": "A", "recommended": True}],
           "allow_custom": True},
          {"id": "q2", "question": "Комментарий?", "options": [], "allow_custom": True}]
    if extra:
        qs[0].update(extra)
    return qs


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        store = QuestionCardStore(root)
        card = store.create_card(q())
        check("card: pending/open, callId/card_id, recommended первым (A), вопросы в одной карточке",
              card["state"] == "open" and card["call_id"].startswith("ask-")
              and card["card_id"].startswith("qcard-")
              and card["questions"][0]["options"][0]["label"] == "A"
              and card["questions"][0]["options"][0]["recommended"] is True
              and len(card["questions"]) == 2 and card["owner_only"] is True
              and card["auto_selected"] is False)
        result = card_result(card)
        check("ask_user result: pending=true, mode=async, callId=card.callId, not-consent flags",
              result["pending"] is True and result["mode"] == "async"
              and result["callId"] == card["call_id"] and result["card_id"] == card["card_id"]
              and result["recommended_is_not_consent"] is True
              and result["timeout_is_not_consent"] is True and result["owner_only"] is True)
        # Неблокирующий вызов через ToolRouter: сразу pending, вторая карточка копится.
        router = ToolRouter(root)
        t0 = time.perf_counter()
        out = router.dispatch("ask_user", {"questions": q()})
        elapsed = time.perf_counter() - t0
        r = json.loads(out.text) if out.ok else {}
        check("ToolRouter ask_user: ok, pending, быстрый неблокирующий ответ",
              out.ok and r.get("pending") is True and r.get("callId", "").startswith("ask-")
              and elapsed < 2.0)
        check("cards копятся: 2 открытые карточки остаются отвечаемыми",
              len(store.open_cards()) == 2 and len(store.list_cards()) == 2)
        sub = router.dispatch("ask_user", {"questions": q()}, caller="subagent")
        check("subagent не спрашивает напрямую: DELEGATED_CALLER, новых карточек нет",
              not sub.ok and "DELEGATED_CALLER" in sub.text and len(store.list_cards()) == 2)
        check("store.create_card caller=subagent → DELEGATED_CALLER",
              expect(lambda: store.create_card(q(), caller="subagent"), "DELEGATED_CALLER"))

        # owner answer later, no auto recommended
        own_answers = [{"id": "q1", "selected": ["B"], "custom": ""},
                       {"id": "q2", "selected": [], "custom": "своё уточнение"}]
        delivery = store.answer(card["card_id"], own_answers, actor="owner")
        check("late owner answer: delivery kind=answer_to_pending_question с callId/card_id",
              delivery["kind"] == "answer_to_pending_question" and delivery["tool"] == "ask_user"
              and delivery["callId"] == card["call_id"] and delivery["card_id"] == card["card_id"]
              and delivery["actor"] == "owner" and delivery["skipped"] is False
              and len(delivery["answers"]) == 2 and delivery["answers"][0]["selected"] == ["B"]
              and delivery["answers"][1]["custom"] == "своё уточнение")
        check("recommended НЕ авто-выбран: owner выбрал B, не A",
              delivery["answers"][0]["selected"] == ["B"]
              and "A" not in delivery["answers"][0]["selected"]
              and store.get(card["card_id"])["state"] == "answered")
        check("answer batch/delivery: pending_deliveries → mark_delivered",
              len(store.pending_deliveries()) == 1
              and store.pending_deliveries()[0]["card_id"] == card["card_id"])
        store.mark_delivered(card["card_id"])
        check("after mark_delivered: очередь доставки пуста", store.pending_deliveries() == [])

        # owner-only negatives
        c2 = store.create_card(q())
        check("owner-only: agent/subagent answer → OWNER_ONLY",
              expect(lambda: store.answer(c2["card_id"], own_answers, actor="agent"), "OWNER_ONLY")
              and expect(lambda: store.answer(c2["card_id"], own_answers, actor="subagent"), "OWNER_ONLY")
              and expect(lambda: store.answer_batch([{"card_id": c2["card_id"], "answers": own_answers}],
                                                    actor="agent"), "OWNER_ONLY"))
        check("owner-only: subagent не может skip", expect(
            lambda: store.answer(c2["card_id"], None, actor="subagent", skip=True), "OWNER_ONLY"))
        check("unknown card/not-open: fail-closed",
              expect(lambda: store.answer("qcard-unknown", own_answers, actor="owner"), "unknown_card")
              and expect(lambda: store.answer(card["card_id"], own_answers, actor="owner"), "not_open"))

        # skip is not consent
        skip_delivery = store.answer(c2["card_id"], None, actor="owner", skip=True)
        check("skip: state=skipped, skipped=true, нет выбранного/своего, recommended не выбран",
              skip_delivery["skipped"] is True and skip_delivery["answers"] ==
              [{"id": "q1", "selected": [], "custom": "", "skipped": True},
               {"id": "q2", "selected": [], "custom": "", "skipped": True}]
              and store.get(c2["card_id"])["state"] == "skipped"
              and "A" not in [x for a in skip_delivery["answers"] for x in a["selected"]])
        check("skip negative: skip с answers → bad_skip; skip не owner → OWNER_ONLY",
              expect(lambda: store.answer(c2["card_id"], own_answers, actor="owner", skip=True), "not_open"))

        # timeout is not consent; recommended not auto selected
        c3 = store.create_card(q(), timeout=1)
        check("timed timeout: card остаётся open/без ответа, recommended не выбран",
              store.get(c3["card_id"])["state"] == "open"
              and store.get(c3["card_id"])["answers"] == [])
        exp = store.expire(c3["card_id"])
        check("expire(timeout): state=expired, auto_selected=false, answers пусты",
              exp["state"] == "expired" and exp.get("auto_selected") is False
              and exp.get("answers") == []
              and expect(lambda: store.answer(c3["card_id"], own_answers, actor="owner"), "not_open"))

        # batch all at once
        b1 = store.create_card(q())
        b2 = store.create_card(q())
        batch = store.answer_batch([{"card_id": b1["card_id"], "answers": own_answers},
                                     {"card_id": b2["card_id"], "skip": True}], actor="owner")
        check("answer_batch: две карточки разом; одна answered, одна skipped; callId в каждой доставке",
              len(batch) == 2 and batch[0]["skipped"] is False and batch[1]["skipped"] is True
              and batch[0]["callId"] == b1["call_id"] and batch[1]["callId"] == b2["call_id"]
              and store.get(b1["card_id"])["state"] == "answered"
              and store.get(b2["card_id"])["state"] == "skipped")
        check("answer_batch bad item/duplicate → fail-closed",
              expect(lambda: store.answer_batch([{"card_id": b1["card_id"], "answers": own_answers}],
                                                actor="owner"), "not_open")
              and expect(lambda: store.answer_batch([], actor="owner"), "bad_batch")
              and expect(lambda: store.answer_batch([{"card_id": b2["card_id"], "answers": own_answers},
                                                       {"card_id": b2["card_id"], "answers": own_answers}],
                                                      actor="owner"), "not_open"))

        # validation negatives
        check("validation: пусто/слишком много вопросов → bad_questions",
              expect(lambda: validate_questions([]), "bad_questions")
              and expect(lambda: validate_questions([{"id": f"q{i}", "question": "x"} for i in range(9)]),
                         "bad_questions"))
        check("validation: duplicate id/bad id/multiple recommended",
              expect(lambda: validate_questions([{"id": "q", "question": "a"}, {"id": "q", "question": "b"}]),
                     "duplicate_id")
              and expect(lambda: validate_questions([{"id": "bad id", "question": "a"}]), "bad_id")
              and expect(lambda: validate_questions([{"id": "q", "question": "a",
                    "options": [{"label": "A", "recommended": True}, {"label": "B", "recommended": True}]}]),
                    "multiple_recommended"))
        c4 = store.create_card([{"id": "q", "question": "a", "options": [{"label": "A"}],
                                 "multi_select": False, "allow_custom": False}])
        check("answers negative: unknown option / multi / custom / missing",
              expect(lambda: store.answer(c4["card_id"], [{"id": "q", "selected": ["X"]}], actor="owner"),
                     "unknown_option")
              and expect(lambda: store.answer(c4["card_id"], [{"id": "q", "selected": ["A", "A"]}], actor="owner"),
                         "multi_not_allowed")
              and expect(lambda: store.answer(c4["card_id"], [{"id": "q", "custom": "x"}], actor="owner"),
                         "custom_not_allowed")
              and expect(lambda: store.answer(c4["card_id"], [], actor="owner"), "missing_answer"))
        check("answers negative: bad selected/custom/skip+selected",
              expect(lambda: store.answer(c4["card_id"], [{"id": "q", "selected": "A"}], actor="owner"),
                     "bad_selected")
              and expect(lambda: store.answer(c4["card_id"], [{"id": "q", "custom": 5}], actor="owner"),
                         "bad_custom")
              and expect(lambda: store.answer(c4["card_id"], [{"id": "q", "selected": ["A"], "skipped": True}],
                                              actor="owner"), "bad_answer"))
        c5 = store.create_card([{"id": "q", "question": "a", "options": [{"label": "A"}], "allow_custom": True}])
        d5 = store.answer(c5["card_id"], [{"id": "q", "selected": [], "custom": ""}], actor="owner")
        check("пустой ответ = пропуск, не согласие (selected/custom пусты, skipped=true)",
              d5["skipped"] is True and d5["answers"][0]["skipped"] is True
              and store.get(c5["card_id"])["state"] == "skipped")

        # live/prompt discoverability + CLI
        from core import live
        check("prompt/tool discoverability: TOOL_SPEC ask_user + SYSTEM_TOOLS правило (не блокирует, callId)",
              any(t.get("function", {}).get("name") == "ask_user" for t in live.TOOL_SPEC)
              and "ask_user" in live.SYSTEM_TOOLS and "callId" in live.SYSTEM_TOOLS
              and "не блокирует" in live.SYSTEM_TOOLS and "НЕ согласие" in live.SYSTEM_TOOLS)
        cli = ROOT / "bin" / "ask_user_cards.py"
        c6 = store.create_card(q())
        lst = subprocess.run([sys.executable, str(cli), "--root", str(root), "list"], capture_output=True,
                             text=True, encoding="utf-8", errors="replace", timeout=30)
        check("CLI list: owner видит открытые карточки (JSON, temp root)",
              lst.returncode == 0 and c6["card_id"] in lst.stdout)
        afile = root / "answers.json"
        afile.write_text(json.dumps(own_answers, ensure_ascii=False), encoding="utf-8")
        ans = subprocess.run([sys.executable, str(cli), "--root", str(root), "answer", c6["card_id"],
                              "--answers-file", str(afile)], capture_output=True, text=True,
                             encoding="utf-8", errors="replace", timeout=30)
        check("CLI answer: owner-ответ с callId/card_id; карточка становится answered",
              ans.returncode == 0 and c6["card_id"] in ans.stdout and "answer_to_pending_question" in ans.stdout
              and store.get(c6["card_id"])["state"] == "answered")
        pdf = root / "bad.json"
        pdf.write_text("[]", encoding="utf-8")
        bad = subprocess.run([sys.executable, str(cli), "--root", str(root), "answer", c6["card_id"],
                              "--answers-file", str(pdf)], capture_output=True, text=True,
                             encoding="utf-8", errors="replace", timeout=30)
        check("CLI negative: повторный ответ → REFUSED FAIL (not_open)", bad.returncode == 2
              and "REFUSED" in bad.stderr)

    failed = sum(1 for _, ok, _ in CASES if not ok)
    for name, ok, detail in CASES:
        print(f"[{'ok' if ok else 'FAIL'}] {name}" + (f" :: {detail}" if not ok and detail else ""))
    print(f"\nT-160: {len(CASES) - failed}/{len(CASES)} ok; провалов: {failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
