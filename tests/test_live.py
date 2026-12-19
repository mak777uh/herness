"""Тесты живого провайдера без сети: поддельный клиент, настоящий цикл.

Проверяем именно стык, который ломался на живом прогоне: разбор вызова инструмента и возврат
наблюдения обратно модели.
"""

from __future__ import annotations

import json
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.http_provider import HttpResult  # noqa: E402
from core.journal import Journal  # noqa: E402
from core.live import LiveProvider  # noqa: E402
from core.loop import run as loop_run  # noqa: E402
from core.provider import ModelReply, ToolCall  # noqa: E402
from core.tools import ToolOutput, ToolRouter  # noqa: E402

CASES: list[tuple[str, bool, callable]] = []


def case(name: str, should_raise: bool):
    def wrap(fn):
        CASES.append((name, should_raise, fn))
        return fn
    return wrap


@dataclass
class FakeClient:
    replies: list[ModelReply] = field(default_factory=list)
    seen_tools: bool = False
    index: int = 0
    messages_seen: list = field(default_factory=list)

    def complete(self, messages, tools=None, stream=True):
        self.seen_tools = self.seen_tools or bool(tools)
        self.messages_seen.append(list(messages))
        reply = self.replies[min(self.index, len(self.replies) - 1)]
        self.index += 1
        return HttpResult(reply=reply, status=200, latency_ms=1, raw_chunks=0)


@dataclass
class FakeTool:
    calls: list[str] = field(default_factory=list)

    def run(self, command: str):
        self.calls.append(command)

        @dataclass
        class Out:
            text: str
            ok: bool
            exit_code: int = 0

        return Out(text="15\n", ok=True)


@dataclass
class FakeDispatchTool:
    calls: list = field(default_factory=list)

    def dispatch(self, name: str, args: dict, caller: str = "main"):
        self.calls.append((name, dict(args)))
        return ToolOutput(b"ok\n", b"", 0)


@case("вызов инструмента доходит до цикла и исполняется", False)
def _():
    client = FakeClient(replies=[
        ModelReply(text="", tool_calls=[ToolCall(id="1", name="shell",
                                                 arguments=json.dumps({"command": "dir /b bin\\*.py"}))]),
        ModelReply(text="15 файлов"),
    ])
    provider = LiveProvider(client, "сколько .py в bin")
    tool = FakeTool()
    tmp = Path(tempfile.mkdtemp())
    result = loop_run("сколько .py в bin", provider, tool, Journal(tmp), max_steps=4)
    assert tool.calls == ["dir /b bin\\*.py"], tool.calls
    assert result["status"] == "done", result
    assert (tmp / "artifacts"), "артефакт не записан"


@case("наблюдение возвращается модели после вызова", False)
def _():
    client = FakeClient(replies=[ModelReply(text="готово")])
    provider = LiveProvider(client, "задача")
    provider.observe("15\n", True)
    last = client.messages_seen[0] if client.messages_seen else None
    provider.next()
    messages = client.messages_seen[-1]
    assert any(m.get("role") == "tool" for m in messages), messages


@case("схема инструмента передаётся модели", False)
def _():
    client = FakeClient(replies=[ModelReply(text="ок")])
    LiveProvider(client, "задача").next()
    assert client.seen_tools, "tools не переданы в клиент"


@case("текстовый ответ завершает цикл без вызова", False)
def _():
    client = FakeClient(replies=[ModelReply(text="ответ без инструмента")])
    provider = LiveProvider(client, "задача")
    step = provider.next()
    assert step.tool is None and step.text == "ответ без инструмента", step


@case("F-01: unknown ToolRouter.dispatch gives typed refusal before ShellTool; no file side effect", False)
def _():
    tmp = Path(tempfile.mkdtemp())
    router = ToolRouter(tmp)
    original_shell = router.shell.run
    called = []

    def spy(command):
        called.append(command)
        return original_shell(command)

    router.shell.run = spy
    out = router.dispatch("definitely_not_a_tool", {"command": "echo pwn > marker.txt"})
    assert out.exit_code != 0, out
    assert "UNKNOWN_TOOL" in out.text, out.text
    assert not (tmp / "marker.txt").exists(), "unknown tool fell through to ShellTool"
    assert called == [], called
    # Explicit shell remains a known tool (hs live exposes it).
    shell_out = router.dispatch("shell", {"command": "echo known-shell-ok"})
    assert shell_out.ok and "known-shell-ok" in shell_out.text, shell_out.text
    assert len(called) == 1, called


@case("F-02: LiveProvider preserves all tool calls, real IDs, and observe() uses actual tool_call_id", False)
def _():
    client = FakeClient(replies=[
        ModelReply(tool_calls=[
            ToolCall(id="call_a", name="shell", arguments=json.dumps({"command": "one"})),
            ToolCall(id="call_b", name="read_file", arguments=json.dumps({"path": "x"})),
        ]),
        ModelReply(text="готово"),
    ])
    provider = LiveProvider(client, "two calls")
    step = provider.next()
    assert step.tool is not None, step
    assert [c["id"] for c in getattr(step, "tools", [])] == ["call_a", "call_b"], step
    assistant = provider.messages[-1]
    assert assistant.get("role") == "assistant", assistant
    calls = assistant.get("tool_calls") or []
    assert [c.get("id") for c in calls] == ["call_a", "call_b"], calls
    assert [c["function"]["name"] for c in calls] == ["shell", "read_file"], calls
    assert [c["function"]["arguments"] for c in calls] == [
        json.dumps({"command": "one"}), json.dumps({"path": "x"})], calls
    # Direct observe without an explicit id consumes the actual pending IDs in order.
    provider.observe("out-one", True)
    provider.observe("out-two", True)
    tool_messages = [m for m in provider.messages if m.get("role") == "tool"]
    assert [m.get("tool_call_id") for m in tool_messages] == ["call_a", "call_b"], tool_messages

    # Full loop executes both calls and observes each with its matching real ID.
    client2 = FakeClient(replies=[
        ModelReply(tool_calls=[
            ToolCall(id="call_1", name="shell", arguments=json.dumps({"command": "one"})),
            ToolCall(id="call_2", name="read_file", arguments=json.dumps({"path": "x"})),
        ]),
        ModelReply(text="готово"),
    ])
    provider2 = LiveProvider(client2, "two calls in loop")
    tool = FakeDispatchTool()
    tmp = Path(tempfile.mkdtemp())
    result = loop_run("two calls in loop", provider2, tool, Journal(tmp), max_steps=4)
    assert tool.calls == [("shell", {"command": "one"}), ("read_file", {"path": "x"})], tool.calls
    assert result["status"] == "done", result
    observed = [m["tool_call_id"] for m in provider2.messages if m.get("role") == "tool"]
    assert observed == ["call_1", "call_2"], observed
    assistant_msgs = [m for m in provider2.messages if m.get("role") == "assistant" and m.get("tool_calls")]
    assert len(assistant_msgs) == 1 and len(assistant_msgs[0]["tool_calls"]) == 2, assistant_msgs


@case("F-02: malformed LiveProvider tool arguments raise protocol error (no {'command':''} fallback)", False)
def _():
    client = FakeClient(replies=[
        ModelReply(tool_calls=[ToolCall(id="call_bad", name="shell", arguments="{broken json")]),
    ])
    provider = LiveProvider(client, "broken json")
    try:
        step = provider.next()
    except Exception as exc:
        assert "PROTOCOL_ERROR" in str(exc), str(exc)
        assert "call_bad" in str(exc), str(exc)
    else:
        raise AssertionError(f"malformed arguments returned a step instead of protocol error: {step!r}")
    assert not any(m.get("role") == "assistant" for m in provider.messages), provider.messages


def main() -> int:
    failed = 0
    for name, should_raise, fn in CASES:
        try:
            fn()
            raised = False
        except AssertionError:
            raised = True
        ok = raised == should_raise
        failed += 0 if ok else 1
        print(f"[{'ok' if ok else 'FAIL'}] {name}")
    print(f"\nживой цикл: {len(CASES) - failed}/{len(CASES)} ok")
    print(f"провалов: {failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
