p=r'C:\111\herness\core\task_protocol.py'
s=open(p,encoding='utf-8').read()
def rep(old,new,cnt=1):
    global s
    assert s.count(old)==cnt,(old[:60],s.count(old))
    s=s.replace(old,new)
# constants + policy timestamp next to UI_IMPACT_POLICY_AT
old="UI_IMPACT_POLICY_AT = datetime(2026, 12, 18, 15, 55, tzinfo=timezone.utc)"
assert s.count(old)==1
s=s.replace(old,old+"""

# T-359 (D-141 Two-contour): agent-native impact classification, separate from ui_impact.
# Agent-facing surface = stable JSON schema/ids, CLI/API exit codes, context pack, reasons/limits.
# Additive & backward-compatible: legacy records without agent_impact read as "legacy" if created before
# AGENT_IMPACT_POLICY_AT, otherwise "unknown" (fail-closed for advance/close until explicitly classified).
AGENT_IMPACTS = ("legacy", "unknown", "yes", "no")
AGENT_IMPACT_POLICY_AT = datetime(2026, 12, 19, 0, 0, tzinfo=timezone.utc)


def _created_before_agent_policy(value: object) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        created = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return False
    if created.tzinfo is None:
        return False
    return created.astimezone(timezone.utc) < AGENT_IMPACT_POLICY_AT""")

# dataclass fields after ui_evidence
old="    ui_evidence: str | None = None\n    # T-347 staged independent acceptance"
assert s.count(old)==1
s=s.replace(old,"    ui_evidence: str | None = None\n    # T-359 D-141 agent-native impact gate (separate from ui_impact).\n    agent_impact: str = \"unknown\"\n    agent_note: str | None = None\n    agent_evidence: list[str] | None = None\n    # T-347 staged independent acceptance")

# validation after ui_evidence text check
old="""        if self.ui_evidence is not None:
            _text(self.ui_evidence, f"{self.id}.ui_evidence")"""
assert s.count(old)==1
s=s.replace(old,old+"""
        # T-359: independent agent_impact gate (does not disturb ui_impact rules).
        if self.agent_impact not in AGENT_IMPACTS:
            raise TaskProtocolError(f"{self.id}.agent_impact: неизвестное значение {self.agent_impact!r}")
        if self.agent_impact == "legacy" and not _created_before_agent_policy(self.created_at):
            raise TaskProtocolError(f"{self.id}: agent_impact=legacy разрешён только задачам до T-359")
        if self.agent_note is not None:
            _text(self.agent_note, f"{self.id}.agent_note")
        if self.agent_evidence is not None:
            if not isinstance(self.agent_evidence, list) or any(not isinstance(x, str) or not x.strip() for x in self.agent_evidence):
                raise TaskProtocolError(f"{self.id}.agent_evidence: ожидался список непустых строк")
        if self.agent_impact in ("yes", "no") and not self.agent_note:
            raise TaskProtocolError(f"{self.id}: agent_impact={self.agent_impact} требует agent_note (причина/контракт)")
        if self.agent_impact == "no":
            low = (self.agent_note or "").lower()
            if not any(w in low for w in ("ui-only", "только ui", "human-only", "не влияет", "agent_impact=no", "no agent", "no change")):
                raise TaskProtocolError(f"{self.id}: agent_impact=no требует agent_note с причиной (напр. ui-only/не влияет)")
            if any(w in low for w in ("agent_impact=yes", "api changed", "schema", "cli", "exit code", "context pack", "protocol")):
                raise TaskProtocolError(f"{self.id}: подозрение на agent_impact=no при упоминании agent-surface ({low[:80]})")
        if self.agent_impact == "unknown" and self.status in (
                "claimed", "running", "review", "done", "submitted", "verified",
                "accepted", "rejected", "needs_revision"):
            raise TaskProtocolError(
                f"{self.id}: agent_impact=unknown запрещает статус {self.status} "
                "(D-141: нужен явный yes/no + agent_note до next/claim/finish)"
            )
        if (self.status in ("done", "submitted", "verified", "accepted")
                and self.agent_impact == "yes" and self.verdict in ("PASS", "PARTIAL")):
            if not self.agent_evidence:
                raise TaskProtocolError(f"{self.id}: agent_impact=yes требует agent_evidence (contract+schema/positive+negative тесты) при закрытии")""")

# as_dict: add keys only if not legacy-default (byte compat)
old="""        if self.ui_evidence is not None:
            result["ui_evidence"] = self.ui_evidence"""
assert s.count(old)==1
s=s.replace(old,old+"""
        if self.agent_impact not in ("legacy", "unknown") or self.agent_note is not None or self.agent_evidence is not None:
            result["agent_impact"] = self.agent_impact
            if self.agent_note is not None:
                result["agent_note"] = self.agent_note
            if self.agent_evidence is not None:
                result["agent_evidence"] = list(self.agent_evidence)""")

# from_dict: parse agent fields
old="""            ui_impact=ui_impact,
            ui_note=_optional_text(data.get("ui_note"), "task.ui_note") if data.get("ui_note") is not None else None,
            ui_evidence=_optional_text(data.get("ui_evidence"), "task.ui_evidence") if data.get("ui_evidence") is not None else None,"""
assert s.count(old)==1
s=s.replace(old,old+"""
            agent_impact=data.get("agent_impact", "legacy" if _created_before_agent_policy(created_at) else "unknown") if isinstance(data.get("agent_impact", "legacy" if _created_before_agent_policy(created_at) else "unknown"), str) else "unknown",
            agent_note=_optional_text(data.get("agent_note"), "task.agent_note") if data.get("agent_note") is not None else None,
            agent_evidence=list(data.get("agent_evidence")) if isinstance(data.get("agent_evidence"), list) else None,""")
open(p,'w',encoding='utf-8',newline='\n').write(s)
print("agent_impact patched")
