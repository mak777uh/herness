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
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin import accept as accept_mod  # noqa: E402
from bin import answer_finalization as answer_finalization_mod  # noqa: E402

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


def _safe_display_path(value: object) -> str:
    """Allow only a concrete /mnt path from the structured tool result in UI text."""
    if not isinstance(value, str):
        return ""
    path = value.strip().strip("`")
    if (len(path) > 240
            or not re.fullmatch(r"/mnt/[A-Za-z0-9._/\-]+", path)):
        return ""
    return path


def structured_result_from_records(records: object) -> dict:
    """Extract the display-safe cause type from structured journal events.

    Only tool/result errors are used; we never copy the internal run/blocked
    diagnostic into the human message. The path comes from the structured
    read call, never from model prose. Permission/other errors keep their own
    reason and must not be described as a missing file.
    """
    last_call: dict | None = None
    last_error: dict | None = None
    for item in records or []:
        try:
            kind, payload = item
        except (TypeError, ValueError):
            continue
        if kind != 1 or not isinstance(payload, str):
            continue
        if payload.startswith("tool/call "):
            body = payload[len("tool/call "):].strip()
            tool, _, arg = body.partition(" ")
            last_call = {"tool": tool.strip(), "arg": arg.strip()}
        elif payload.startswith("tool/result "):
            body = payload[len("tool/result "):].strip()
            if body.startswith("err "):
                error = body[4:].strip()
                code = error.split(":", 1)[0].strip().split()[0] if error else "UNKNOWN"
                path = _safe_display_path(last_call.get("arg") if last_call else "")
                reason = "tool_error"
                if code == "S10_NOT_FOUND":
                    reason = "missing_path" if path else "missing_path_without_path"
                elif code.upper() in {"E_ACCESSDENIED", "EACCES", "EPERM", "ACCESS_DENIED"}:
                    reason = "access_denied"
                entry: dict = {"reason": reason, "code": code, "source": "tool/result"}
                if path:
                    entry["path"] = path
                if last_call and last_call.get("tool"):
                    entry["tool"] = last_call["tool"]
                last_error = entry
            elif body.startswith("ok") and last_error and last_call:
                # A later successful read of the same path invalidates an old
                # S10 error; list/search successes do not.
                if (last_call.get("tool") == "read"
                        and _safe_display_path(last_call.get("arg")) == last_error.get("path")):
                    last_error = None
    return last_error or {}


def structured_result(journal: Path | None) -> dict:
    """Read cause type/path from the journal's structured tool events only."""
    if journal is None or not Path(journal).exists():
        return {}
    try:
        records, _tail, _problems = accept_mod.parse_journal(Path(journal).read_bytes())
    except Exception:  # noqa: BLE001 — broken journal falls back to generic text
        return {}
    return structured_result_from_records(records)


def model_blocked_detail_from_records(records: object) -> str:
    """Return a model's BLOCKED refusal text, but never loop/stall diagnostics.

    T-334: Step::Blocked stores the model's safe refusal in run/blocked and writes
    the protocol placeholder "ждёт человека" to run/end. Do not copy a run/blocked
    loop/stall diagnostic or a run without a BLOCKED model reply into the UI.
    """
    model_blocked = False
    for item in records or []:
        try:
            kind, payload = item
        except (TypeError, ValueError):
            continue
        if kind != 1 or not isinstance(payload, str):
            continue
        if payload.startswith("model/reply "):
            model_blocked = "начало: BLOCKED" in payload
            continue
        if payload.startswith("run/blocked "):
            detail = payload[len("run/blocked "):].strip()
            if (model_blocked and detail
                    and not detail.startswith(("петля:", "застой:"))):
                return detail if detail.startswith("BLOCKED") else "BLOCKED " + detail
    return ""


def model_blocked_detail(journal: Path | None) -> str:
    if journal is None or not Path(journal).exists():
        return ""
    try:
        records, _tail, _problems = accept_mod.parse_journal(Path(journal).read_bytes())
    except Exception:  # noqa: BLE001 — broken journal falls back to generic text
        return ""
    return model_blocked_detail_from_records(records)


def human_message(raw: str, verdict: str, chat: bool,
                  structured: dict | None = None,
                  blocked_detail: str = "") -> tuple[str, str]:
    """Возвращает (user_message, kind); verdict/raw не подменяются."""
    text = (raw or "").strip()
    low = text.lower()
    stopped = text.startswith(("остановлен", "ждёт человека", "шаги кончились", "делать нечего"))
    blocked_words = ("ждёт человека", "blocked", "не содержит вопроса", "нет вопроса")
    stalled_words = ("застой", "шаги кончились", "делать нечего", "без новых данных")
    if answer_finalization_mod.protocol_fragment_problem(text):
        return ("Модель вернула служебный фрагмент вместо ответа — задача не выполнена; "
                "попробуйте ещё раз."), "error"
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
    if (not chat and isinstance(structured, dict)
            and structured.get("reason") == "missing_path"
            and (verdict != "PASS" or stopped
                 or any(word in low for word in blocked_words))):
        path = _safe_display_path(structured.get("path"))
        if path:
            return (f"В комнате нет {path}. Проверьте путь или приложите файл.",
                    "blocked")
    if (not chat and blocked_detail
            and (verdict != "PASS" or stopped
                 or any(word in low for word in blocked_words))):
        # T-334: Step::Blocked preserves the model's safe refusal in run/blocked;
        # run/end is only the placeholder "ждёт человека". Show that refusal
        # instead of the generic misunderstanding fallback (verdict/raw unchanged).
        return blocked_detail, "blocked"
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
    structured = structured_result(journal)
    blocked_detail = model_blocked_detail(journal)
    message, kind = human_message(raw, verdict, chat, structured, blocked_detail)
    return {
        "verdict": verdict,
        "kind": kind,
        "reason": structured.get("reason", ""),
        "evidence": structured,
        "answer": raw,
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
