"""T-498 lead slice: pure subagent tree model per DSH subagent.md ideas (fake transport only).

No DSH/network; models ancestry, continuable vs one-shot/external, send admission,
steer vs cold-resume, durable listDescendants. In-memory runtime ownership mirrors
real DSH semantics at a design level.
"""
from __future__ import annotations
from dataclasses import dataclass, field

class TreeError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message); self.code = code; self.message = message

@dataclass
class Node:
    session_id: str
    parent: str | None
    root: str
    continuable: bool = True
    external: bool = False
    status: str = "absent"          # running | idle | absent | closed
    children: list[str] = field(default_factory=list)

@dataclass
class Delivery:
    kind: str                       # result | steer | resume
    target: str
    note: str = ""

class FakeTransport:
    """Deterministic delivery recorder: records steer/cold-resume/result routing."""
    def __init__(self): self.log: list[Delivery] = []
    def deliver(self, d: Delivery): self.log.append(d)

class SubagentTree:
    def __init__(self, transport: FakeTransport | None = None):
        self.nodes: dict[str, Node] = {}
        self.transport = transport or FakeTransport()

    def create(self, session_id: str, *, parent: str | None, root: str | None = None,
               continuable: bool = True, external: bool = False) -> Node:
        if not session_id or session_id in self.nodes: raise TreeError("bad-id", "duplicate/empty session")
        if parent is not None and parent not in self.nodes: raise TreeError("no-parent", "parent not found")
        if parent is None:
            root = session_id
        else:
            root = self.nodes[parent].root
            if self.nodes[parent].external: raise TreeError("external-spawn", "external cannot spawn from external node")
            self.nodes[parent].children.append(session_id)
        n = Node(session_id, parent, root, continuable=continuable, external=external)
        self.nodes[session_id] = n
        return n

    def set_status(self, session_id: str, status: str) -> None:
        if session_id not in self.nodes: raise TreeError("no-node", session_id)
        if status not in ("running","idle","absent","closed"): raise TreeError("bad-status", status)
        self.nodes[session_id].status = status

    def descendants(self, session_id: str) -> list[str]:
        if session_id not in self.nodes: raise TreeError("no-node", session_id)
        out=[]; stack=list(self.nodes[session_id].children)
        while stack:
            cur=stack.pop(0); out.append(cur); stack.extend(self.nodes[cur].children)
        return out

    def send_message(self, sender: str, target: str, text: str):
        """DSH rules: exact live sender/target in same root; external reject follow-ups;
        running => steer, idle => normal delivery?, absent continuable => cold-resume."""
        if sender not in self.nodes or target not in self.nodes: raise TreeError("no-node", "sender/target missing")
        s, t = self.nodes[sender], self.nodes[target]
        if s.root != t.root: raise TreeError("cross-tree", "different root trees")
        if s.status in ("absent","closed"): raise TreeError("sender-offline", s.status)
        if t.external: raise TreeError("external-reject", "external executions reject follow-ups")
        if not t.continuable: raise TreeError("not-continuable", "one-shot cannot be resumed")
        if t.status == "running":
            self.transport.deliver(Delivery("steer", target, text)); return "steer"
        if t.status == "idle":
            self.transport.deliver(Delivery("result", target, text)); return "result"
        if t.status == "absent":
            self.transport.deliver(Delivery("resume", target, text)); return "resume"
        raise TreeError("target-closed", "target closed")
