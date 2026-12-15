"""D-68 (T37.1b): человекочитаемый ответ пользователю без фальсификации успеха.

Raw-ответ/verdict/evidence остаются в журнале и приёмке; здесь только отображение:
- chat PASS → естественный текст (DONE tolerated);
- blocked/застой/шаги кончились/ошибка → понятное объяснение и следующий шаг;
- успешная файловая задача → её ответ как есть.
Пишет runs/accept/user-message.json (его читает UI herness-ui-rs/room_ui).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin import accept as accept_mod  # noqa: E402

OUT = ROOT / "runs" / "accept" / "user-message.json"


def raw_answer(journal_bytes: bytes) -> str:
    try:
        records, _tail, _problems = accept_mod.parse_journal(journal_bytes)
    except Exception:  # noqa: BLE001 — битый журнал не должен ронять отображение
        return ""
    answers = [
        payload[len("run/end "):]
        for kind, payload in records
        if kind == 1 and isinstance(payload, str) and payload.startswith("run/end ")
    ]
    return answers[-1].strip() if answers else ""


def human_message(raw: str, verdict: str, chat: bool) -> tuple[str, str]:
    """Возвращает (user_message, kind); verdict/raw не подменяются."""
    text = (raw or "").strip()
    low = text.lower()
    stopped = text.startswith(("остановлен", "ждёт человека", "шаги кончились", "делать нечего"))
    blocked_words = ("ждёт человека", "blocked", "не содержит вопроса", "нет вопроса")
    stalled_words = ("застой", "шаги кончились", "делать нечего", "без новых данных")
    if chat:
        if verdict == "PASS" and text and not stopped:
            if text.startswith(("DONE ", "DONE:")):
                text = text[5:].strip()
            return text, "chat"
        if verdict == "PASS" and text and not any(word in low for word in blocked_words):
            return text, "chat"
        return "Извини, не могу ответить на это. Попробуй спросить иначе.", "chat-blocked"
    if verdict == "PASS" and text and not stopped:
        return text, "ok"
    if any(word in low for word in blocked_words):
        return "Не понял задачу — уточни, пожалуйста, что нужно сделать.", "blocked"
    if any(word in low for word in stalled_words):
        return ("Не смог продвинуться по задаче — попробуй переформулировать "
                "или разбить её на части."), "stalled"
    if "доступ" in low or "network" in low or "сеть" in low:
        return "Нужен доступ или данные — уточни, что можно использовать.", "access"
    if text and not stopped:
        return text, "error"
    return ("Не получилось выполнить задачу — попробуй переформулировать "
            "или уточни детали."), "error"


def build(journal: Path | None, verdict: str, chat: bool) -> dict:
    raw = ""
    if journal and journal.exists():
        raw = raw_answer(journal.read_bytes())
    message, kind = human_message(raw, verdict, chat)
    return {
        "verdict": verdict,
        "kind": kind,
        "raw_answer": raw,
        "user_message": message,
        "display_answer": message,
    }


def write(journal: Path | None, verdict: str, chat: bool, out: Path | None = None) -> dict:
    payload = build(journal, verdict, chat)
    target = out or OUT
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return payload


def _criteria_chat(path: str) -> bool:
    if not path:
        return False
    try:
        return bool(json.loads(Path(path).read_text(encoding="utf-8")).get("chat"))
    except (OSError, json.JSONDecodeError):
        return False


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--journal", default="")
    parser.add_argument("--verdict", default="UNKNOWN")
    parser.add_argument("--criteria", default="")
    parser.add_argument("--chat", action="store_true")
    parser.add_argument("--out", default=str(OUT))
    args = parser.parse_args()
    chat = args.chat or _criteria_chat(args.criteria)
    journal = Path(args.journal) if args.journal else None
    payload = write(journal, args.verdict, chat, Path(args.out))
    print(json.dumps({"user_message": payload["user_message"], "kind": payload["kind"]},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
