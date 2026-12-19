"""Инструменты цикла: оболочка, чтение файла, поиск по шаблону и маршрутизатор.

Зачем читалка: на живом прогоне модель потратила все шаги на борьбу с кавычками в `findstr`
и `python -c`, вместо того чтобы читать документ.

Зачем поиск: сверка «где это сказано» — это регексп по файлам, а не оболочка. С `grep` модель
делает один вызов вместо трёх-четырёх попыток с кавычками.
"""

from __future__ import annotations

import re
import json
import subprocess
from dataclasses import dataclass
from pathlib import Path

IS_WIN = __import__("sys").platform == "win32"

SKIP_DIRS = {".git", "runs", "refs-cache", "node_modules", "__pycache__", ".secrets", "home", ".venv"}


@dataclass
class ToolOutput:
    stdout: bytes
    stderr: bytes
    exit_code: int

    @property
    def text(self) -> str:
        out = self.stdout.decode("utf-8", "replace")
        err = self.stderr.decode("utf-8", "replace")
        return out + (("\n[stderr]\n" + err) if err.strip() else "")

    @property
    def ok(self) -> bool:
        return self.exit_code == 0


DENY_PARTS = {".secrets", ".git", ".ssh"}
DENY_SUFFIXES = {".pem", ".key", ".pfx", ".p12", ".kdbx"}
DENY_NAMES = {".env", "credentials.yaml", ".credentials.yaml", "id_rsa", "id_ed25519"}


def _denied(path: Path) -> bool:
    """Секреты не читаются инструментами даже внутри корня."""
    parts = {part.lower() for part in path.parts}
    if parts & DENY_PARTS:
        return True
    if path.suffix.lower() in DENY_SUFFIXES:
        return True
    return path.name.lower() in {name.lower() for name in DENY_NAMES}


class ShellTool:
    name = "shell"
    meta = {"actions": ("запустить", "изменить", "добавить", "записать", "установить", "удалить", "сравнить"),
            "objects": ("команда", "файл", "реестр", "запись", "версии"),
            "effects": ("read", "write", "exec")}

    def __init__(self, cwd: Path, timeout: int = 120):
        self.cwd = Path(cwd)
        self.timeout = timeout

    def run(self, command: str) -> ToolOutput:
        argv = ["cmd", "/c", command] if IS_WIN else ["/bin/sh", "-c", command]
        try:
            proc = subprocess.run(
                argv, cwd=str(self.cwd), capture_output=True, timeout=self.timeout,
            )
            return ToolOutput(proc.stdout or b"", proc.stderr or b"", proc.returncode)
        except subprocess.TimeoutExpired:
            return ToolOutput(b"", f"timeout after {self.timeout}s".encode(), 124)
        except OSError as exc:
            return ToolOutput(b"", str(exc).encode(), 126)


class ReadTool:
    """Чтение файла с номерами строк: без кавычек, без оболочки, без сюрпризов."""

    name = "read_file"
    meta = {"actions": ("прочитать", "открыть", "проверить"),
            "objects": ("файл", "документ", "текст"),
            "effects": ("read",)}

    def __init__(self, root: Path, max_lines: int = 400):
        self.root = Path(root)
        self.max_lines = max_lines

    MAX_LINES = 1000
    MAX_READ_CHARS = 256 * 1024   # F-03/T-414: bounded bytes returned per read call

    def clamp_limit(self, limit) -> int:
        """Caller limit can only lower the configured cap (max_lines <= MAX_LINES)."""
        configured = max(1, min(int(self.max_lines), self.MAX_LINES))
        try:
            requested = int(limit or 0)
        except (TypeError, ValueError):
            return configured
        return configured if requested <= 0 else max(1, min(configured, requested))

    def run(self, path: str, offset: int = 1, limit: int = 0) -> ToolOutput:
        target = (self.root / path).resolve()
        if not target.is_relative_to(self.root.resolve()):
            return ToolOutput(b"", b"path escapes root", 126)
        if _denied(target):
            return ToolOutput(b"", b"secret path denied", 126)
        if not target.exists() or not target.is_file():
            return ToolOutput(b"", f"нет файла: {path}".encode(), 2)
        start = max(offset - 1, 0)
        count = self.clamp_limit(limit)
        shown: list[str] = []
        lines_shown = 0
        bytes_out = 0
        total_lines = 0
        truncated_bytes = False
        truncated_by_cap = False
        try:
            with target.open("rb") as handle:
                for line_no, raw in enumerate(handle, 1):
                    total_lines = line_no
                    if line_no <= start:
                        continue
                    if lines_shown >= count:
                        truncated_by_cap = True
                        continue
                    text_line = raw.decode("utf-8", "replace").rstrip("\r\n")
                    rendered = f"{line_no}: {text_line}".encode("utf-8")
                    if bytes_out + len(rendered) + 1 > self.MAX_READ_CHARS:
                        truncated_bytes = True
                        continue
                    shown.append(rendered.decode("utf-8"))
                    bytes_out += len(rendered) + 1
                    lines_shown += 1
        except OSError as exc:
            return ToolOutput(b"", f"не читается: {type(exc).__name__}".encode(), 2)
        body = "\n".join(shown)
        tail = ""
        if truncated_bytes:
            tail = (f"\n... (всего строк {total_lines}, показано {lines_shown}; "
                    f"обрезано по лимиту чтения {self.MAX_READ_CHARS} байт)")
        elif truncated_by_cap and start + lines_shown < total_lines:
            tail = f"\n... (всего строк {total_lines}, показано до {start + lines_shown})"
        return ToolOutput((body + tail).encode("utf-8"), b"", 0)


_UNSAFE_REGEX_RE = re.compile(r"(?<![\\])\([^()]*[+*{][^()]*\)|(?<![\\])\[\^")


def regex_needs_worker(pattern: str) -> bool:
    """True when the pattern could backtrack catastrophically (conservative)."""
    return bool(_UNSAFE_REGEX_RE.search(pattern))


class GrepTool:
    """Поиск регекспа по файлам: выдаёт путь, номер строки и саму строку.

    T-414 / F-03 (wide audit 19.12): same read-only policy as ReadTool —
      * common `_denied(path)` (any deny part in the path, deny suffix or name)
        applies BEFORE a file is opened or returned, including a denied entry
        that `rglob` would have yielded and any symlink/junction that resolves
        into a denied path or outside the root;
      * bounded reads: headers are streamed line-by-line, each read is capped
        by `max_read_bytes` per file and `max_total_bytes` per call;
      * bounded regex: `regex_timeout_s` is a hard line-budget deadline for the
        search loop (checking between lines); patterns that could backtrack
        catastrophically on one line (quantified groups, negated classes) are
        refused up-front with exit 2 `плохой шаблон: backtracking_risk` because
        Python `re` cannot be interrupted mid-search (F-03: bounded regex time
        without a stuck GIL).  A budget exhausted between lines yields a typed
        partial result (exit 0 + "(обрезано по времени …)" marker, never silent).
      * caller-controlled `max_results` / `glob` / `pattern` are clamped to the
        configured caps (a caller cannot raise them); pathological patterns are
        rejected by length and nesting depth before compilation.
    """

    name = "grep"
    meta = {"actions": ("найти", "искать", "проверить", "сравнить"),
            "objects": ("файл", "строка", "код", "текст", "версии"),
            "effects": ("read",)}

    MAX_PATTERN_CHARS = 512
    MAX_PATTERN_NESTING = 20
    MAX_GLOB_CHARS = 128
    MAX_READ_BYTES = 2 * 1024 * 1024
    MAX_TOTAL_BYTES = 16 * 1024 * 1024
    MAX_LINE_CHARS = 4096

    def __init__(self, root: Path, max_results: int = 120,
                 max_read_bytes: int = MAX_READ_BYTES,
                 max_total_bytes: int = MAX_TOTAL_BYTES,
                 regex_timeout_s: float = 2.0):
        self.root = Path(root)
        self.max_results = min(int(max_results), 1000)
        self.max_read_bytes = max(1, int(max_read_bytes))
        self.max_total_bytes = max(1, int(max_total_bytes))
        self.regex_timeout_s = max(0.001, float(regex_timeout_s))

    @classmethod
    def _check_pattern(cls, pattern: str) -> str | None:
        if not isinstance(pattern, str) or not pattern:
            return "пустой шаблон"
        if len(pattern) > cls.MAX_PATTERN_CHARS:
            return f"шаблон длиннее {cls.MAX_PATTERN_CHARS} символов"
        depth = 0
        in_class = False
        escaped = False
        for ch in pattern:
            if escaped:
                escaped = False
                continue
            if ch == "\\":
                escaped = True
                continue
            if in_class:
                if ch == "]":
                    in_class = False
                continue
            if ch == "[":
                in_class = True
            elif ch == "(":
                depth += 1
                if depth > cls.MAX_PATTERN_NESTING:
                    return f"слишком глубокая вложенность шаблона (>{cls.MAX_PATTERN_NESTING})"
            elif ch == ")" and depth > 0:
                depth -= 1
        if regex_needs_worker(pattern):
            return "backtracking_risk: количественные группы/отрицательные классы не исполняются inline (лимит времени regex)"
        return None

    @staticmethod
    def _denied_parts(root: Path, path: Path, resolved: Path) -> bool:
        if _denied(path) or _denied(resolved):
            return True
        # a deny part/suffix anywhere on the resolved or lexical path
        for candidate in (path, resolved):
            try:
                rel = candidate.relative_to(root)
            except ValueError:
                return True  # escapes root -> refuse (never read outside)
            if _denied(rel):
                return True
            if any(part in SKIP_DIRS for part in rel.parts):
                return True
        return False

    def run(self, pattern: str, glob: str = "*.md", max_results: int = 0) -> ToolOutput:
        import time as _time

        started = _time.monotonic()
        deadline = started + self.regex_timeout_s
        problem = self._check_pattern(pattern)
        if problem is not None:
            return ToolOutput(b"", f"плохой шаблон: {problem}".encode(), 2)
        if not isinstance(glob, str) or not glob or len(glob) > self.MAX_GLOB_CHARS \
                or "/" in glob or "\\" in glob or ".." in glob:
            return ToolOutput(b"", "плохой glob".encode(), 2)
        try:
            regex = re.compile(pattern)
        except (re.error, RecursionError, OverflowError) as exc:  # noqa: BLE001
            return ToolOutput(b"", f"плохой шаблон: {exc}".encode(), 2)

        # Caller-supplied `max_results` in the router is model-provided: it must
        # never exceed the configured cap (only lower it).
        try:
            requested = int(max_results or 0)
        except (TypeError, ValueError):
            return ToolOutput(b"", "плохой max_results".encode(), 2)
        effective_limit = self.max_results if requested <= 0 else min(self.max_results, requested)
        limit = effective_limit
        truncated_hits = False

        hits: list[str] = []
        root = self.root.resolve()
        total_bytes = 0
        truncated_time = False
        truncated_bytes = False
        state = {"started": started}
        denied_skipped = 0

        try:
            candidates = sorted(self.root.rglob(glob))
        except (OSError, ValueError) as exc:
            return ToolOutput(b"", f"bad glob: {exc}".encode(), 2)
        for path in candidates:
            if _time.monotonic() >= deadline:
                truncated_time = True
                break
            try:
                resolved = path.resolve()
            except OSError:
                continue
            if self._denied_parts(root, path, resolved):
                denied_skipped += 1
                continue
            if not resolved.is_file():
                continue
            rel = path.relative_to(self.root)
            remaining_file = self.max_read_bytes
            remaining_total = self.max_total_bytes - total_bytes
            if remaining_total <= 0:
                truncated_bytes = True
                break
            budget = min(remaining_file, remaining_total)
            try:
                with resolved.open("rb") as handle:
                    number = 0
                    while True:
                        if _time.monotonic() >= deadline:
                            truncated_time = True
                            break
                        raw = handle.readline(budget)
                        if not raw:
                            break
                        budget -= len(raw)
                        total_bytes += len(raw)
                        number += 1
                        line = raw.decode("utf-8", "replace").rstrip("\r\n")
                        if len(line) > self.MAX_LINE_CHARS:
                            line = line[: self.MAX_LINE_CHARS]
                        if _time.monotonic() >= deadline:
                            truncated_time = True
                            break
                        if regex.search(line):
                            hits.append(f"{rel}:{number}: {line.strip()[:200]}")
                            if len(hits) >= limit:
                                # more hits may exist (or budget ran out): mark as limit-reached
                                truncated_hits = True
                                break
                        if budget <= 0:
                            truncated_bytes = True
                            break
            except OSError:
                continue
            if len(hits) >= limit:
                break
            if truncated_time or truncated_bytes:
                break

        markers: list[str] = []
        if truncated_hits:
            markers.append(f"... (лимит результатов {limit}; показано {len(hits)}; найдено не всё)")
        if truncated_time:
            markers.append(f"... (обрезано по времени {self.regex_timeout_s:g} c после {total_bytes} байт)")
        if truncated_bytes:
            markers.append("... (обрезано по лимиту байтов)")
        if not hits:
            body = "(совпадений нет)"
            if markers:
                body += "\n" + "\n".join(markers)
            return ToolOutput(body.encode("utf-8"), b"", 0)
        return ToolOutput(("\n".join(hits + markers)).encode("utf-8"), b"", 0)


class ListTool:
    """Перечисление каталога и подсчёт по маске: без оболочки и без кавычек."""

    name = "list_dir"
    meta = {"actions": ("посмотреть", "перечислить"),
            "objects": ("каталог", "файлы"),
            "effects": ("read",)}

    def __init__(self, root: Path, limit: int = 200):
        self.root = Path(root)
        self.limit = limit

    def run(self, path: str = ".", glob: str = "*", count: bool = False) -> ToolOutput:
        base = (self.root / path).resolve()
        if not base.is_relative_to(self.root.resolve()):
            return ToolOutput(b"", b"path escapes root", 126)
        if _denied(base):
            return ToolOutput(b"", b"secret path denied", 126)
        if not base.exists() or not base.is_dir():
            return ToolOutput(b"", f"нет каталога: {path}".encode(), 2)
        entries = sorted(p.name + ("/" if p.is_dir() else "") for p in base.glob(glob or "*"))
        if count:
            return ToolOutput(f"найдено {len(entries)}".encode("utf-8"), b"", 0)
        shown = entries[: self.limit]
        tail = "" if len(entries) <= self.limit else "... (всего " + str(len(entries)) + ")"
        return ToolOutput((chr(10).join(shown) + tail).encode("utf-8"), b"", 0)


class TodoWriteTool:
    """D-92/T-152: state-only todo_write (whole-list, 3..7, one in_progress).

    No filesystem/shell/network access: validates the list and returns JSON.
    The loop/journal records `todo/write`; the plan is not acceptance/evidence.
    """

    name = "todo_write"
    meta = {"actions": ("спланировать", "обновить", "отметить"),
            "objects": ("план", "чеклист", "шаги"),
            "effects": ("state",)}

    def run(self, todos, task_id: str | None = None) -> ToolOutput:
        from .plan_state import PlanError, validate_todos

        try:
            items = validate_todos(todos)
        except PlanError as exc:
            return ToolOutput(b"", f"todo_write: {exc}".encode("utf-8"), 2)
        body = {
            "ok": True,
            "count": len(items),
            "todos": items,
            "note": "план — рабочий список, не acceptance/evidence и не Plan mode",
        }
        if task_id:
            body["task_id"] = str(task_id)
        return ToolOutput(json.dumps(body, ensure_ascii=False).encode("utf-8"), b"", 0)


class AskUserTool:
    """D-92/T-160: async ask_user — карточка владельцу, агент НЕ блокируется.

    Возвращает pending/callId сразу; ответы приходят позже как отдельные
    owner-only сообщения с callId/card_id. Recommended/skip/timeout не согласие;
    сабагент (caller != main) не спрашивает владельца напрямую.
    """

    name = "ask_user"
    meta = {"actions": ("спросить", "уточнить", "согласовать"),
            "objects": ("владелец", "решение", "вопрос"), "effects": ("state",)}

    def __init__(self, root: Path):
        from .ask_user import QuestionCardStore

        self.store = QuestionCardStore(root)

    def run(self, questions, mode: str = "async", timeout=None, task_id=None,
            plan_id=None, run_id=None, caller: str = "main") -> ToolOutput:
        from .ask_user import AskUserError, card_result

        try:
            card = self.store.create_card(questions, caller=caller, mode=mode or "async",
                                          timeout=timeout, task_id=task_id, plan_id=plan_id,
                                          run_id=run_id)
        except AskUserError as exc:
            return ToolOutput(b"", f"ask_user: {exc}".encode("utf-8"), 2)
        return ToolOutput(json.dumps(card_result(card), ensure_ascii=False).encode("utf-8"), b"", 0)


class ToolRouter:
    """Маршрутизация вызова по имени инструмента: цикл отдаёт имя и аргументы."""

    def __init__(self, root: Path):
        self.root = Path(root)
        self.shell = ShellTool(self.root)
        self.reader = ReadTool(self.root)
        self.grepper = GrepTool(self.root)
        self.lister = ListTool(self.root)
        self.todo = TodoWriteTool()
        self.ask_user = AskUserTool(self.root)
        # T-402 integration: optional HSJ3 evidence journal (path outside if configured by host); None = unchanged behaviour.
        self.evidence_journal: str | None = None
        self.evidence_run_id: str = "tool-router"

    def _fetch_policy_refusal(self, url: str) -> str | None:
        """T-486: fail-closed destination policy for the legacy fetch tool.

        Uses the pure web_egress_policy decision table; no sockets/DNS here.
        For hosts in the default egress allowlist (html.duckduckgo.com,
        www.bing.com) the legacy pinned fetch path remains available. Anything
        else is refused before urllib is called. Tests may inject
        self.fetch_policy (callable returning True/False) / self.fetch_peer_ip.
        """
        policy = getattr(self, "fetch_policy", None)
        if callable(policy):
            try:
                allowed = bool(policy(url))
            except Exception:  # noqa: BLE001
                allowed = False
            return None if allowed else "DENIED: fetch destination refused by policy"
        try:
            from . import web_egress_policy as _egress
            from urllib.parse import urlsplit
            host = (urlsplit(url).hostname or "").strip().lower()
            if not host:
                return "DENIED: fetch URL has no hostname"
            pol = _egress.EgressPolicy()
            # Local test fixtures are outside production allowlist; permit only
            # explicit loopback when caller injects a test-only policy hook (not
            # exposed through ToolRouter arguments). Default deny includes local.
            allow = {h.lower() for h in pol.allowlist}
            if host not in allow:
                return "DENIED: fetch destination is not on the egress allowlist"
            return None
        except Exception:  # noqa: BLE001
            return "DENIED: fetch policy evaluation failed (fail-closed)"
    def run(self, command: str) -> ToolOutput:
        """Совместимость с mock-циклом: без имени — это оболочка."""
        return self.shell.run(command)

    def _evidence_pre(self, name: str, args: dict) -> dict | None:
        """T-402: optional pre-evidence record for read-only tool call when journal configured.
        Fail-closed: returns None on configuration errors so caller can decide; never hides refusal."""
        if not self.evidence_journal:
            return None
        try:
            from bin import host_anchor_verify as hv
            import hashlib, json, time
            args_digest = hashlib.sha256(hv.canonical(args or {})).hexdigest()
            op_id = f"op-{int(time.time() * 1000000)}-{hashlib.sha256(args_digest.encode()).hexdigest()[:8]}"
            pre = hv.append_pre_evidence(
                self.evidence_journal,
                op_id=op_id, run_id=str(getattr(self, "evidence_run_id", "tool-router")),
                args_digest=args_digest, base_hash="0" * 64, pre_workspace_digest="0" * 64,
                tool=name, effect_class="read_only", workspace_root=str(self.root),
            )
            return pre
        except Exception:  # noqa: BLE001
            return None

    def _evidence_post(self, pre: dict | None, status: str) -> None:
        if not pre or not self.evidence_journal:
            return
        try:
            from bin import host_anchor_verify as hv
            ev = pre.get("evidence") if isinstance(pre, dict) else None
            post_h = "0" * 64
            if status == "ok":
                post_h = hv._sha_bytes(hv.canonical({"status": status, "tool": (ev or {}).get("tool", "")}))
            hv.append_post_evidence(
                self.evidence_journal, pre,
                post_workspace_digest="0" * 64, new_base_hash=post_h,
                changed_paths=[], tool_status=status if status in ("ok", "fail") else "fail",
            )
        except Exception:  # noqa: BLE001
            pass

    def dispatch(self, name: str, args: dict, caller: str = "main") -> ToolOutput:
        pre = None
        if name in ("read_file", "list_dir", "grep") and self.evidence_journal:
            pre = self._evidence_pre(name, args)
        try:
            out = self._dispatch_inner(name, args, caller)
        except Exception:
            self._evidence_post(pre, "fail")
            raise
        if pre is not None:
            self._evidence_post(pre, "ok" if out.exit_code == 0 else "fail")
        return out

    def _dispatch_inner(self, name: str, args: dict, caller: str = "main") -> ToolOutput:
        if name == "todo_write":
            return self.todo.run(args.get("todos", []), task_id=args.get("task_id"))
        if name == "ask_user":
            return self.ask_user.run(args.get("questions", []), mode=args.get("mode", "async"),
                                      timeout=args.get("timeout"), task_id=args.get("task_id"),
                                      plan_id=args.get("plan_id"), run_id=args.get("run_id"), caller=caller)
        if name == "read_file":
            # F-03/T-414: caller cannot raise the configured read cap via `limit`
            return self.reader.run(args.get("path", ""), int(args.get("offset", 1) or 1),
                                   self.reader.clamp_limit(args.get("limit", 0)))
        if name == "list_dir":
            return self.lister.run(args.get("path", ".") or ".", args.get("glob", "*") or "*",
                                   bool(args.get("count", False)))
        if name == "fetch":
            from . import webfetch

            # T-486 P0: legacy webfetch.fetch uses urllib without the pinned-DNS /
            # SSRF policy of net_security. Route every URL through the same
            # fail-closed hop policy before any network attempt (offline; caller
            # may inject policy/peer facts in tests).
            url_arg = str(args.get("url", "") or "")
            denied = self._fetch_policy_refusal(url_arg)
            if denied is not None:
                return ToolOutput(b"", denied.encode("utf-8"), 2)
            # F-22/T-414: model-supplied integer is only a request; the server
            # clamps it to its own cap and the timeout to its own ceiling.
            try:
                requested_bytes = int(args.get("max_bytes", webfetch.DEFAULT_FETCH_BYTES) or webfetch.DEFAULT_FETCH_BYTES)
            except (TypeError, ValueError):
                requested_bytes = webfetch.DEFAULT_FETCH_BYTES
            try:
                requested_timeout = args.get("timeout", webfetch.DEFAULT_TIMEOUT_S)
            except Exception:  # noqa: BLE001
                requested_timeout = webfetch.DEFAULT_TIMEOUT_S
            result = webfetch.fetch(url_arg,
                                    webfetch.clamp_max_bytes(requested_bytes),
                                    webfetch.clamp_timeout(requested_timeout))
            body = result.text[:8000]
            header = f"HTTP {result.status} kind={result.kind}"
            if result.truncated:
                header += " (обрезано)"
            if result.error:
                header += f" error={result.error}"
            return ToolOutput((header + "\n" + body).encode("utf-8"), b"", 0 if result.ok else 1)
        if name == "grep":
            return self.grepper.run(args.get("pattern", ""), args.get("glob", "*.md") or "*.md",
                                    int(args.get("max_results", 0) or 0))
        if name == "shell":
            return self.shell.run(str(args.get("command", "")))
        # F-01/T-413: unknown names are a typed refusal, never a shell fallback.
        return ToolOutput(b"", f"UNKNOWN_TOOL: {name}".encode("utf-8"), 2)
