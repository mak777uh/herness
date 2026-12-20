"""T-587 synthetic event/plan/recovery research. In-memory graph, T-566 fact history, no OS runtime/action or polling."""
from __future__ import annotations
import copy, hashlib, json, re
try:
    from core.agentview_task import Fact, TaskLedger, TaskContractError
except ImportError:
    from agentview_task import Fact, TaskLedger, TaskContractError


class ProjectionError(ValueError):
    def __init__(self, code: str, detail: str = ""):
        self.code = code
        super().__init__(code + (": " + detail if detail else ""))


def _json_default(value):
    if hasattr(value, "to_dict"):
        return value.to_dict()
    raise TypeError("fixture requires serializable values")


def canon(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":"), default=_json_default)


def digest(value):
    return hashlib.sha256(canon(value).encode("utf-8")).hexdigest()


def _body(cp):
    return {k: v for k, v in cp.items() if k != "digest"}


class Projection:
    """Deterministic fixture only. restore() validates known record; it cannot assert external side effects undone."""

    def __init__(self, nodes, ledger_id="fixture-r3", monotonic=True):
        self.nodes = {}
        for row in nodes:
            ident = row["id"]
            if ident in self.nodes:
                raise ProjectionError("DUPLICATE_NODE")
            state = row.get("initial", "verified")
            if state not in {"planned", "verified", "invalidated", "reopened"}:
                raise ProjectionError("NODE_STATE_INVALID")
            self.nodes[ident] = {"id": ident, "action": row["action"], "dependencies": list(row["dependencies"]), "requires": list(row["requires"]), "state": state, "last_event": None, "reason": ""}
        self.dependencies = [{"from": p, "to": nid} for nid, n in self.nodes.items() for p in n["dependencies"]]
        self.topo()
        self.ledger = TaskLedger(ledger_id); self.monotonic = monotonic
        self.watermark = 0; self.watermark_time = "2026-12-20T00:00:00Z"
        self.journal = []; self.journal_revision = 0; self.log("init", {"synthetic": True})
        self.last = {}; self.last_checkpoint_digest = None; self.recovery_gate = None

    def topo(self):
        adj = {k: [] for k in self.nodes}; count = dict.fromkeys(self.nodes, 0)
        for e in self.dependencies:
            if e["from"] not in self.nodes or e["from"] == e["to"]:
                raise ProjectionError("DEPENDENCY_INVALID")
            adj[e["from"]].append(e["to"]); count[e["to"]] += 1
        ready = [k for k in self.nodes if count[k] == 0]; result = []
        while ready:
            n = ready.pop(0); result.append(n)
            for child in adj[n]:
                count[child] -= 1
                if count[child] == 0:
                    ready.append(child)
        if len(result) != len(self.nodes):
            raise ProjectionError("PLAN_CYCLE")
        return result

    def affecting(self, key):
        found = {k for k, n in self.nodes.items() if key in n["requires"]}; changed = True
        while changed:
            changed = False
            for e in self.dependencies:
                if e["from"] in found and e["to"] not in found:
                    found.add(e["to"]); changed = True
        return [k for k in self.topo() if k in found]

    def log(self, kind, data, event_id=None):
        self.journal_revision += 1
        self.journal.append({"kind": kind, "event_id": event_id, "journal_revision": self.journal_revision, "at": self.watermark_time, "data": copy.deepcopy(data)})

    def checkpoint(self, at, *, restored_from=None):
        # Temporal order is part of the ledger's integrity history, not just its fact count.
        if not isinstance(at, str) or at < self.watermark_time:
            raise ProjectionError("CHECKPOINT_TIME_REGRESSED")
        body = {"at": at, "ledger": self.ledger.to_dict(), "nodes": copy.deepcopy(self.nodes), "dependencies": copy.deepcopy(self.dependencies), "watermark": self.watermark, "watermark_time": self.watermark_time, "journal_revision": self.journal_revision, "restored_from": restored_from}
        return {**body, "digest": digest(body)}

    def snapshot(self, at):
        return {"checkpoint": self.checkpoint(at), "ledger": copy.deepcopy(self.ledger.to_dict())}

    @classmethod
    def from_snapshot(cls, snapshot, *, restore=False):
        """Create a fresh synthetic projection from the persisted fixture substrate. No OS state restoration."""
        cp=copy.deepcopy(snapshot["checkpoint"])
        rows=[{"id":k,"action":n["action"],"dependencies":n["dependencies"],"requires":n["requires"],"initial":n["state"]} for k,n in cp["nodes"].items()]
        fresh=cls(rows, ledger_id=cp["ledger"]["ledger_id"])
        for key,value in cp["nodes"].items():
            fresh.nodes[key]["last_event"]=value["last_event"];fresh.nodes[key]["reason"]=value["reason"]
        fresh.watermark=cp["watermark"];fresh.watermark_time=cp["watermark_time"]
        fresh.journal_revision=cp["journal_revision"]
        fresh.journal=[]
        fresh.last_checkpoint_digest=cp["digest"]
        if restore:
            fresh.restore(snapshot)
        return fresh

    def restore(self, snapshot):
        """Recover only from a validated matching prebuilt fixture substrate; no real rollback or effect reconciliation."""
        if not isinstance(snapshot, dict) or not isinstance(snapshot.get("checkpoint"), dict):
            raise ProjectionError("CHECKPOINT_SCHEMA")
        cp = snapshot["checkpoint"]
        try:
            ledger = TaskLedger.from_dict(snapshot["ledger"])
            # Integrity = self-consistent digest + matching ledger substrate +
            # caller's checkpoint selection. Node/plan state is ADOPTED from the
            # checkpoint below — requiring it to already equal self.nodes would
            # make recovery impossible on a fresh projection.
            yes = (cp["digest"] == digest(_body(cp)) and cp["ledger"] == ledger.to_dict() and cp["journal_revision"] >= ledger.revision and self.last_checkpoint_digest == cp["digest"])
        except (KeyError, TypeError, TaskContractError):
            raise ProjectionError("CHECKPOINT_SCHEMA") from None
        if not yes:
            raise ProjectionError("CHECKPOINT_INTEGRITY_OR_SELECTION_MISMATCH")
        if snapshot.get("uncertain_dispatch"):
            self.recovery_gate = "fresh_reobservation_required"
        if snapshot.get("unaccounted_tail"):
            raise ProjectionError("RECOVERY_UNKNOWN_TAIL")
        if snapshot.get("uncertain_dispatch") and snapshot.get("reconciled") is not True:
            raise ProjectionError("RECOVERY_RECHECK_REQUIRED")
        if snapshot.get("unaccounted_tail") or (snapshot.get("uncertain_dispatch") and snapshot.get("reconciled") is not True):
            raise ProjectionError("RECOVERY_GATE_UNEXPECTED")
        # Substrate with real prior history must match the checkpoint's; a
        # fresh projection (journal_revision <= 1, init only) adopts it fully.
        if cp.get("journal_revision") is not None and self.journal_revision > 1 and cp["journal_revision"] != self.journal_revision:
            raise ProjectionError("CHECKPOINT_SUBSTRATE_HISTORY_MISMATCH")
        self.nodes = copy.deepcopy(cp["nodes"])
        self.dependencies = copy.deepcopy(cp["dependencies"])
        self.watermark = cp["watermark"]
        self.ledger = ledger
        self.journal_revision = cp["journal_revision"]
        self.watermark_time = cp["watermark_time"]
        self.journal = []; self.recovery_gate = None
        recovered = self.checkpoint(self.watermark_time, restored_from=cp["digest"])
        self.log("recovery_checkpoint", {"previous": cp["digest"]})
        return recovered

    def ingest(self, event):
        old = copy.deepcopy(self.__dict__); oldledger = TaskLedger.from_dict(self.ledger.to_dict())
        try:
            if not isinstance(event, dict) or event.get("schema") != "av.event.r3.synthetic.v0":
                raise ProjectionError("EVENT_SCHEMA_INVALID")
            key, typ, ts = event.get("event_id"), event.get("type"), event.get("at")
            if not isinstance(key, str) or not key: raise ProjectionError("EVENT_ID_INVALID")
            if not isinstance(ts, str) or not re.match(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$", ts): raise ProjectionError("EVENT_TIME_INVALID")
            if self.monotonic and ts < self.watermark_time: raise ProjectionError("EVENT_TIME_REGRESSED")
            if any(j["event_id"] == key for j in self.journal):
                return {"status": "duplicate_ignored", "event_id": key, "invalidated": [], "reopened": []}
            if self.recovery_gate: raise ProjectionError("RECOVERY_RECHECK_REQUIRED")
            invalidated, reopened, conflict = [], [], None
            if typ == "fact_observed":
                fact = Fact.from_dict(event["fact"]); fkey = fact.subject + "." + fact.predicate
                if fact.valid_until <= ts: raise ProjectionError("FACT_ALREADY_EXPIRED")
                prev = self.ledger.latest(fact.subject, fact.predicate)
                # T-591 semantics: first observation establishes divergence
                # (prev None → changed); a same-value recheck with a new
                # evidence ref confirms rather than invalidates.
                changed = prev is None or prev.value != fact.value
                before = len(self.ledger.conflicts); fact = self.ledger.append(fact)
                conflict = self.ledger.conflicts[-1] if len(self.ledger.conflicts) > before else None
                if changed or conflict:
                    for n in self.affecting(fkey):
                        nd = self.nodes[n]
                        if nd["state"] in {"verified", "planned"}:
                            st = "reopened" if n in {e["to"] for e in self.dependencies} else "invalidated"
                            (reopened if st == "reopened" else invalidated).append(n)
                            nd["state"] = st
                        nd["reason"] = ("source_changed" if changed else "") + ("+conflict" if conflict else ""); nd["last_event"] = key
            elif typ == "invalidate_fact":
                prev = next((f for f in self.ledger.facts() if f.fact_id == event.get("fact_id")), None)
                if prev is None: raise ProjectionError("FACT_UNKNOWN")
                self.ledger.invalidate(prev.fact_id, now=ts, reason=event.get("reason", "external_change"))
                for n in self.affecting(prev.subject + "." + prev.predicate):
                    nd = self.nodes[n]
                    if nd["state"] != "invalidated":
                        nd["state"] = "invalidated"; nd["reason"] = "source_invalidated"; nd["last_event"] = key; invalidated.append(n)
            elif typ == "plan_attempt":
                n, child = event.get("node_id"), event.get("child_node")
                if n not in self.nodes or child not in self.nodes: raise ProjectionError("NODE_INVALID")
                if self.nodes[n]["state"] == "invalidated": raise ProjectionError("STALE_PLAN_DISPATCH_BLOCKED")
                if self.nodes[n]["state"] != "verified": raise ProjectionError("NODE_NOT_VERIFIED")
                for x in [n, child] + [e["to"] for e in self.dependencies if e["from"] == child]:
                    if self.nodes[x]["state"] != "reopened":
                        self.nodes[x]["state"] = "reopened"; reopened.append(x)
                    self.nodes[x]["last_event"] = key; self.nodes[x]["reason"] = "synthetic_fixture_state_changed"
            elif typ == "checkpoint":
                cp = self.checkpoint(ts); self.last_checkpoint_digest = cp["digest"]
                self.watermark += 1; self.watermark_time = ts; self.log("checkpoint", {"digest": cp["digest"]}, key)
                return {"status": "applied", "event_id": key, "watermark": self.watermark, "invalidated": [], "reopened": []}
            elif typ == "uncertain_dispatch":
                self.recovery_gate = "fresh_reobservation_required"
                self.log("unknown_effect", {"receipt": "absent", "dispatch": "sent", "retry": "not_allowed_blindly"}, key)
                self.watermark += 1; self.watermark_time = ts
                return {"status": "RECOVERY_RECHECK_REQUIRED", "event_id": key, "invalidated": [], "reopened": []}
            else: raise ProjectionError("EVENT_UNSUPPORTED")
            self.watermark += 1; self.watermark_time = ts
            result = {"status": "applied", "event_id": key, "watermark": self.watermark, "invalidated": invalidated, "reopened": reopened, "conflict_present": bool(conflict), "ledger_revision": self.ledger.revision}
            self.last = result; self.log("event_" + typ, result, key); return result
        except (ProjectionError, TaskContractError, KeyError, TypeError, ValueError) as exc:
            self.ledger = oldledger; self.__dict__.clear(); self.__dict__.update(old)
            raise ProjectionError(getattr(exc, "code", "EVENT_INVALID"), str(exc)) from exc


def write_jsonl(path, records):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(canon(r) + "\n" for r in records), encoding="utf-8", newline="\n")


def read_jsonl(path):
    try:
        return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    except (ValueError, UnicodeError, OSError) as exc:
        raise ProjectionError("JOURNAL_CORRUPT", str(exc)) from exc
