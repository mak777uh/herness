"""CLI общего списка задач с машинно-проверяемым вердиктом (D-101).

    python bin/task_protocol.py validate lab/tasks/board.json
    python bin/task_protocol.py next lab/tasks/board.json [--json]
    python bin/task_protocol.py claim lab/tasks/board.json T-101 --owner herness-dev
    python bin/task_protocol.py finish lab/tasks/board.json T-101 --owner lead --result result.json

Задача не закрывается без вердикта, свидетельства, limitations и причины
для VOID/N-A/PARTIAL. Артефакт/команда важнее прозы.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.task_protocol import (  # noqa: E402
    AttemptLog, QuestionQueue, TaskBoard, TaskProtocolError, block_task,
    ensure_questions, import_legacy, load_stuck, record_attempt,
    render_agent_state, render_worklist, unblock_task,
)


def _load(path: str) -> TaskBoard:
    board = TaskBoard.load(path)
    board.validate()
    return board


def _print_error(error: Exception) -> int:
    print(f"FAIL: {error}", file=sys.stderr)
    return 1


def cmd_validate(args: argparse.Namespace) -> int:
    try:
        board = _load(args.board)
    except (TaskProtocolError, OSError, json.JSONDecodeError) as error:
        return _print_error(error)
    open_count = sum(1 for task in board.tasks if task.status == "open")
    done_count = sum(1 for task in board.tasks if task.status == "done")
    print(f"OK: задач {len(board.tasks)}; open {open_count}; done {done_count}; schema {board.schema}")
    return 0


def cmd_next(args: argparse.Namespace) -> int:
    try:
        board = _load(args.board)
    except (TaskProtocolError, OSError, json.JSONDecodeError) as error:
        return _print_error(error)
    task = board.next_task()
    if task is None:
        print("нет готовых open-задач")
        return 0
    if args.json:
        print(json.dumps(task.as_dict(), ensure_ascii=False, indent=2))
    else:
        print(f"{task.id} · impact {task.impact} · {task.cost} · {task.title}")
        print(f"goal: {task.goal}")
        print(f"acceptance: {task.acceptance}")
    return 0


def cmd_claim(args: argparse.Namespace) -> int:
    try:
        task = TaskBoard.mutate(
            args.board, lambda board: board.claim(
                args.task, args.owner,
                lease_ttl=getattr(args, "lease_ttl", None),
                now=getattr(args, "now", None),
            )
        )
    except (TaskProtocolError, OSError, json.JSONDecodeError) as error:
        return _print_error(error)
    print(f"claimed {task.id} -> {task.owner} at {task.claimed_at}")
    return 0


def cmd_plan(args: argparse.Namespace) -> int:
    """T-152: записать whole-list план в задачу доски (revision +1)."""
    try:
        if args.todos_file:
            todos = json.loads(Path(args.todos_file).read_text(encoding="utf-8"))
        else:
            todos = json.loads(args.todos or "[]")
        if isinstance(todos, dict):
            todos = todos.get("todos", todos.get("items", todos))
        task = TaskBoard.mutate(
            args.board, lambda board: board.set_plan(args.task, todos)
        )
    except (TaskProtocolError, OSError, json.JSONDecodeError, ValueError) as error:
        return _print_error(error)
    plan = task.plan or {}
    print(f"plan {task.id}: revision {plan.get('revision')} · {len(plan.get('items', []))} пунктов")
    return 0


def cmd_finish(args: argparse.Namespace) -> int:
    try:
        result = json.loads(Path(args.result).read_text(encoding="utf-8"))
        task = TaskBoard.mutate(
            args.board, lambda board: board.finish(args.task, args.owner, result)
        )
    except (TaskProtocolError, OSError, json.JSONDecodeError) as error:
        return _print_error(error)
    print(f"done {task.id}: {task.verdict}; evidence {len(task.evidence)}; limitations: yes")
    return 0


def cmd_submit(args: argparse.Namespace) -> int:
    """T-347: submit evidence; does NOT accept or close the task."""
    try:
        result = json.loads(Path(args.result).read_text(encoding="utf-8"))
        task = TaskBoard.mutate(
            args.board, lambda board: board.submit(args.task, args.owner, result)
        )
    except (TaskProtocolError, OSError, json.JSONDecodeError) as error:
        return _print_error(error)
    print(
        f"submitted {task.id}: {task.verdict}; evidence {len(task.evidence)}; "
        "waiting independent verification"
    )
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    """T-347: independent verifier records PASS/FAIL/NEEDS_REVISION + evidence."""
    try:
        result = json.loads(Path(args.result).read_text(encoding="utf-8"))
        task = TaskBoard.mutate(
            args.board, lambda board: board.verify(args.task, args.verifier, result)
        )
    except (TaskProtocolError, OSError, json.JSONDecodeError) as error:
        return _print_error(error)
    record = task.verification or {}
    print(
        f"{task.status} {task.id}: verifier {record.get('verifier')} · "
        f"outcome {record.get('outcome')}"
    )
    return 0


def cmd_accept(args: argparse.Namespace) -> int:
    """T-347: lead (routine) or owner (important) accepts a verified task."""
    try:
        task = TaskBoard.mutate(
            args.board,
            lambda board: board.accept(args.task, args.by, args.by, args.note),
        )
    except (TaskProtocolError, OSError, json.JSONDecodeError) as error:
        return _print_error(error)
    record = task.acceptance_record or {}
    print(
        f"accepted {task.id}: by {record.get('accepted_by')} · "
        f"role {record.get('role')} at {task.finished_at}"
    )
    return 0


def cmd_requeue(args: argparse.Namespace) -> int:
    """T-417/F-31: explicit requeue of a rejected task into open."""
    try:
        task = TaskBoard.mutate(
            args.board,
            lambda board: board.requeue_rejected(args.task, args.actor, args.note,
                                                 now=args.now),
        )
    except (TaskProtocolError, OSError, json.JSONDecodeError) as error:
        return _print_error(error)
    print(f"requeued {task.id}: status {task.status}; next claim needs an explicit owner")
    return 0


def cmd_stats(args: argparse.Namespace) -> int:
    try:
        board = _load(args.board)
    except (TaskProtocolError, OSError, json.JSONDecodeError) as error:
        return _print_error(error)
    counts: dict[str, int] = {}
    verdicts: dict[str, int] = {}
    for task in board.tasks:
        counts[task.status] = counts.get(task.status, 0) + 1
        if task.verdict:
            verdicts[task.verdict] = verdicts.get(task.verdict, 0) + 1
    print(json.dumps({"statuses": counts, "verdicts": verdicts}, ensure_ascii=False, sort_keys=True))
    return 0


def cmd_import_legacy(args: argparse.Namespace) -> int:
    try:
        board = _load(args.board)
        result = import_legacy(board, args.queue, args.map)
        if args.dry_run:
            print(json.dumps({"dry_run": True, **result["counts"]}, ensure_ascii=False))
            return 0
        board.save(args.board)
    except (TaskProtocolError, OSError, json.JSONDecodeError) as error:
        return _print_error(error)
    counts = result["counts"]
    print(
        f"legacy: active {counts['active']}; imported {counts['imported']}; "
        f"already {counts['already_present']}; completed skipped {counts['skipped_completed']}; "
        f"map {args.map}"
    )
    return 0


def _path(value: str | None, board: str, name: str) -> Path:
    return Path(value) if value else Path(board).parent / name


def cmd_questions(args: argparse.Namespace) -> int:
    try:
        board = _load(args.board)
        qpath = _path(args.questions, args.board, "questions.jsonl")
        queue = QuestionQueue.load(qpath)
        added = ensure_questions(board, queue) if args.sync else []
        if added:
            queue.save(qpath)
    except (TaskProtocolError, OSError, json.JSONDecodeError) as error:
        return _print_error(error)
    if args.json:
        print(json.dumps([q.as_dict() for q in queue.questions], ensure_ascii=False, indent=2))
        return 0
    opened = queue.open_questions()
    print(f"questions: {len(queue.questions)}; open {len(opened)}; answered {len(queue.questions) - len(opened)}; sync added {len(added)}")
    for q in opened:
        print(f"  {q.id} · {q.task_id} · owner {q.owner}: {q.question}")
    return 0


def cmd_answer(args: argparse.Namespace) -> int:
    try:
        qpath = _path(args.questions, args.board, "questions.jsonl")
        queue = QuestionQueue.load(qpath)
        q = queue.answer(args.question, args.answer, args.owner)
        queue.save(qpath)
    except (TaskProtocolError, OSError, json.JSONDecodeError) as error:
        return _print_error(error)
    print(f"answered {q.id}: {q.answered_by} · {q.answered_at}")
    return 0


def cmd_block(args: argparse.Namespace) -> int:
    try:
        board = _load(args.board)
        qpath = _path(args.questions, args.board, "questions.jsonl")
        queue = QuestionQueue.load(qpath)
        task, q = block_task(board, queue, args.task, args.owner, args.question, args.question_owner)
        board.save(args.board)
        queue.save(qpath)
    except (TaskProtocolError, OSError, json.JSONDecodeError) as error:
        return _print_error(error)
    print(f"blocked {task.id}; question {q.id} ({q.owner})")
    return 0


def cmd_attempt(args: argparse.Namespace) -> int:
    try:
        board = _load(args.board)
        qpath = _path(args.questions, args.board, "questions.jsonl")
        apath = _path(args.attempts, args.board, "attempts.jsonl")
        spath = _path(args.stuck, args.board, "stuck.jsonl")
        queue = QuestionQueue.load(qpath)
        attempts = AttemptLog.load(apath)
        result = record_attempt(
            board, attempts, queue, spath, args.task, args.owner, args.outcome,
            measure=args.measure, note=args.note, question_owner=args.question_owner,
        )
        board.save(args.board)
        if result.get("stuck"):
            queue.save(qpath)
    except (TaskProtocolError, OSError, json.JSONDecodeError) as error:
        return _print_error(error)
    if result.get("stuck"):
        q = result["question"]
        print(f"STUCK {args.task}: {result['reason']}; question {q['id']} ({q['owner']}); цикл остановлен")
        return 3
    print(f"attempt {args.task}: {result['attempt']['outcome']} · measure {result['attempt']['measure'] or '—'}")
    return 0


def cmd_unblock(args: argparse.Namespace) -> int:
    try:
        board = _load(args.board)
        qpath = _path(args.questions, args.board, "questions.jsonl")
        queue = QuestionQueue.load(qpath)
        task = unblock_task(board, queue, args.task, args.owner)
        board.save(args.board)
    except (TaskProtocolError, OSError, json.JSONDecodeError) as error:
        return _print_error(error)
    print(f"unblocked {task.id}; open; владельца и критерий подтвердить при взятии")
    return 0


def cmd_worklist(args: argparse.Namespace) -> int:
    try:
        board = _load(args.board)
        qpath = _path(args.questions, args.board, "questions.jsonl")
        queue = QuestionQueue.load(qpath)
        if args.sync:
            added = ensure_questions(board, queue)
            if added:
                queue.save(qpath)
        apath = _path(args.attempts, args.board, "attempts.jsonl")
        spath = _path(args.stuck, args.board, "stuck.jsonl")
        attempts = AttemptLog.load(apath)
        stuck_records = load_stuck(spath)
        worklist = render_worklist(board, queue, attempts, stuck_records)
        state = render_agent_state(board, queue, attempts, stuck_records)
        outdir = Path(args.out_dir) if args.out_dir else Path(args.board).parent
        work_path = outdir / "WORKLIST.md"
        state_path = outdir / "AGENT_STATE.md"
        if args.write:
            outdir.mkdir(parents=True, exist_ok=True)
            work_path.write_text(worklist, encoding="utf-8")
            state_path.write_text(state, encoding="utf-8")
            print(f"written {work_path}; {state_path}")
            return 0
        if args.check:
            problems = []
            if not work_path.exists() or work_path.read_text(encoding="utf-8") != worklist:
                problems.append(str(work_path))
            if not state_path.exists() or state_path.read_text(encoding="utf-8") != state:
                problems.append(str(state_path))
            if problems:
                print("FAIL: drift: " + ", ".join(problems), file=sys.stderr)
                return 1
            print(f"OK: worklist/state актуальны ({len(worklist)} + {len(state)} байт)")
            return 0
        print(worklist)
        return 0
    except (TaskProtocolError, OSError, json.JSONDecodeError) as error:
        return _print_error(error)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Общий список задач с обязательным вердиктом (D-101)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_validate = sub.add_parser("validate", help="проверить доску")
    p_validate.add_argument("board")
    p_validate.set_defaults(func=cmd_validate)

    p_next = sub.add_parser("next", help="выбрать следующую готовую задачу")
    p_next.add_argument("board")
    p_next.add_argument("--json", action="store_true")
    p_next.set_defaults(func=cmd_next)

    p_claim = sub.add_parser("claim", help="взять задачу")
    p_claim.add_argument("board")
    p_claim.add_argument("task")
    p_claim.add_argument("--owner", required=True)
    p_claim.add_argument("--lease-ttl", type=int, help="T-353: необязательный lease TTL в секундах")
    p_claim.add_argument("--now", help="T-353: контролируемое UTC-время YYYY-MM-DDTHH:MM:SSZ")
    p_claim.set_defaults(func=cmd_claim)

    p_plan = sub.add_parser("plan", help="T-152: whole-list план задачи (items/revision/updated_at)")
    p_plan.add_argument("board")
    p_plan.add_argument("task")
    p_plan.add_argument("--todos", default=None, help="JSON-список [{content,status}]")
    p_plan.add_argument("--todos-file", default=None, help="файл с JSON-списком/объектом todos|items")
    p_plan.set_defaults(func=cmd_plan)

    p_finish = sub.add_parser("finish", help="закрыть задачу вердиктом")
    p_finish.add_argument("board")
    p_finish.add_argument("task")
    p_finish.add_argument("--owner", required=True)
    p_finish.add_argument("--result", required=True, help="JSON с verdict/evidence/limitations/reason/...")
    p_finish.set_defaults(func=cmd_finish)

    p_submit = sub.add_parser("submit", help="T-347: сдать evidence; НЕ принимать задачу")
    p_submit.add_argument("board")
    p_submit.add_argument("task")
    p_submit.add_argument("--owner", required=True, help="исполнитель (task.owner)")
    p_submit.add_argument("--result", required=True, help="JSON с verdict/evidence/limitations/reason/...")
    p_submit.set_defaults(func=cmd_submit)

    p_verify = sub.add_parser("verify", help="T-347: независимая проверка submitted (verifier != owner)")
    p_verify.add_argument("board")
    p_verify.add_argument("task")
    p_verify.add_argument("--verifier", required=True)
    p_verify.add_argument("--result", required=True, help="JSON: outcome PASS|FAIL|NEEDS_REVISION, evidence, note")
    p_verify.set_defaults(func=cmd_verify)

    p_accept = sub.add_parser("accept", help="T-347: принять verified (lead — рутина, owner — важное)")
    p_accept.add_argument("board")
    p_accept.add_argument("task")
    p_accept.add_argument("--by", required=True, choices=("lead", "owner"))
    p_accept.add_argument("--note", default=None)
    p_accept.set_defaults(func=cmd_accept)

    p_requeue = sub.add_parser("requeue", help="T-417/F-31: вернуть rejected-задачу в open (явная переочередь)")
    p_requeue.add_argument("board")
    p_requeue.add_argument("task")
    p_requeue.add_argument("--actor", required=True, help="кто явно переочередил (lead|owner)")
    p_requeue.add_argument("--note", default=None)
    p_requeue.add_argument("--now", default=None, help="контролируемое UTC-время YYYY-MM-DDTHH:MM:SSZ")
    p_requeue.set_defaults(func=cmd_requeue)

    p_stats = sub.add_parser("stats", help="сводка")
    p_stats.add_argument("board")
    p_stats.set_defaults(func=cmd_stats)

    p_import = sub.add_parser("import-legacy", help="T-102: импортировать активную legacy-очередь как blocked-триаж")
    p_import.add_argument("board")
    p_import.add_argument("--queue", required=True, help="legacy queue.json (не изменяется)")
    p_import.add_argument("--map", required=True, help="куда записать legacy-map.json")
    p_import.add_argument("--dry-run", action="store_true")
    p_import.set_defaults(func=cmd_import_legacy)

    p_questions = sub.add_parser("questions", help="T-103: вопросы к владельцу (не теряются)")
    p_questions.add_argument("board")
    p_questions.add_argument("--questions", help="questions.jsonl (по умолчанию рядом с board)")
    p_questions.add_argument("--sync", action="store_true", help="добавить вопросы для blocked-задач")
    p_questions.add_argument("--json", action="store_true")
    p_questions.set_defaults(func=cmd_questions)

    p_answer = sub.add_parser("answer", help="T-103: ответить на вопрос (запись сохраняется)")
    p_answer.add_argument("board")
    p_answer.add_argument("--question", required=True)
    p_answer.add_argument("--owner", required=True, help="кто отвечает")
    p_answer.add_argument("--answer", required=True)
    p_answer.add_argument("--questions")
    p_answer.set_defaults(func=cmd_answer)

    p_block = sub.add_parser("block", help="T-103: остановить активную задачу с вопросом")
    p_block.add_argument("board")
    p_block.add_argument("task")
    p_block.add_argument("--owner", required=True)
    p_block.add_argument("--question", required=True)
    p_block.add_argument("--question-owner", default="owner")
    p_block.add_argument("--questions")
    p_block.set_defaults(func=cmd_block)

    p_attempt = sub.add_parser("attempt", help="T-103: записать попытку; 3 одинаковых — stuck-guard")
    p_attempt.add_argument("board")
    p_attempt.add_argument("task")
    p_attempt.add_argument("--owner", required=True)
    p_attempt.add_argument("--outcome", required=True, choices=("FAIL", "UNKNOWN", "ABORTED", "PASS"))
    p_attempt.add_argument("--measure", help="число/значение измерения; одинаковое три раза = нет нового числа")
    p_attempt.add_argument("--note")
    p_attempt.add_argument("--question-owner", default="owner")
    p_attempt.add_argument("--questions")
    p_attempt.add_argument("--attempts")
    p_attempt.add_argument("--stuck")
    p_attempt.set_defaults(func=cmd_attempt)

    p_unblock = sub.add_parser("unblock", help="T-103: вернуть blocked-задачу в open после ответов")
    p_unblock.add_argument("board")
    p_unblock.add_argument("task")
    p_unblock.add_argument("--owner", required=True)
    p_unblock.add_argument("--questions")
    p_unblock.set_defaults(func=cmd_unblock)

    p_work = sub.add_parser("worklist", help="T-103: сгенерировать WORKLIST.md/AGENT_STATE.md")
    p_work.add_argument("board")
    p_work.add_argument("--questions")
    p_work.add_argument("--attempts")
    p_work.add_argument("--stuck")
    p_work.add_argument("--out-dir")
    p_work.add_argument("--sync", action="store_true")
    p_work.add_argument("--write", action="store_true")
    p_work.add_argument("--check", action="store_true")
    p_work.set_defaults(func=cmd_worklist)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
