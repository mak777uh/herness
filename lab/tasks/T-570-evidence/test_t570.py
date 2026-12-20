import json, re, unittest
from pathlib import Path
ROOT = Path(r"C:\111\herness")
class T570(unittest.TestCase):
    def test_doc_contract_ledger_gate_agentview_and_links(self):
        p = ROOT / "docs/nexus/AGENT-VIEW-TASK-CONTRACT-PLAIN-RU.md"; s = p.read_text(encoding="utf-8")
        for need in ("Task Contract", "Task State Ledger", "Finish Gate", "AgentView", "вспомогательный", "Открыть файл", "design-only NOT wired", "не подключено к runtime" if "не подключено к runtime" in s else "Не подключено к runtime", "live", "observed", "inferred", "unknown", "canvas", "AGENTVIEW-R3-OUTCOME-FIRST-SPEC.md", "AGENTVIEW-FABRIC-SPEC-R0.md", "AUDIT-01.md", "AUDIT-02-VERIFIED.md", "T-569-PLAIN-RU.md"):
            self.assertIn(need, s, need)
        m = re.search(r"```json\n(.*?)```", s, re.S)
        self.assertIsNotNone(m)
        data = json.loads(m.group(1))
        for key in ("task_contract", "task_state_ledger", "finish_gate", "agent_view"):
            self.assertIn(key, data)
        self.assertTrue(data["finish_gate"]["independent"])
        self.assertFalse(data["finish_gate"]["declared_by_agent"])
        for lm in re.finditer(r"(?<!\\)\]\(([^)\n]+)\)", s):
            target = lm.group(1).split("#")[0]
            if target.startswith("http"):
                continue
            self.assertTrue((p.parent / target).exists(), target)
        self.assertTrue((ROOT / "lab/tasks/T-569-evidence").is_dir())
if __name__ == "__main__":
    unittest.main(verbosity=2)
