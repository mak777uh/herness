#!/usr/bin/env python3
"""T-436 / N-PY-01: typed records reject string None/null instead of coercing to null."""
import sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.task_protocol import Question, Attempt, Task, TaskProtocolError
from core.task_comments import TaskComment, TaskCommentsError
from core.task_history import HistoryEntry, TaskHistoryError

def must_fail(fn, label):
    try: fn()
    except (TaskProtocolError, TaskCommentsError, TaskHistoryError): return 1
    raise AssertionError(f"{label}: string None/null allowed")

ok = 0
ok += must_fail(lambda: Question.from_dict({"id":"q1","task_id":"T-1","question":"x","owner":"None"}), "Question.owner")
ok += must_fail(lambda: Question.from_dict({"id":"q1","task_id":"T-1","question":"x","answer":"null"}), "Question.answer")
ok += must_fail(lambda: Attempt.from_dict({"task_id":"T-1","owner":"None","at":"2026-12-19T00:00:00Z","outcome":"PASS"}), "Attempt.owner")
ok += must_fail(lambda: Attempt.from_dict({"task_id":"T-1","owner":"x","at":"2026-12-19T00:00:00Z","outcome":"PASS","note":"None"}), "Attempt.note")
base = dict(id="c1", author="lead", at="2026-12-19T00:00:00Z", text="x", source="typed")
ok += must_fail(lambda: TaskComment.from_dict(dict(base, text="None")), "TaskComment.text")
ok += must_fail(lambda: TaskComment.from_dict(dict(base, author="null")), "TaskComment.author")
hb = dict(id="h1", object_id="T-1", kind="note", author="lead", at="2026-12-19T00:00:00Z", text="x")
ok += must_fail(lambda: HistoryEntry.from_dict(dict(hb, text="None")), "HistoryEntry.text")
ok += must_fail(lambda: HistoryEntry.from_dict(dict(hb, ref="null")), "HistoryEntry.ref")
print("T-436 strict_none cases %d/8 ok" % ok)
