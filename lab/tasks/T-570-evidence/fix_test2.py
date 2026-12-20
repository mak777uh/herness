p=r'C:\111\herness\lab\tasks\T-570-evidence\test_t570.py'
s=open(p,encoding='utf-8').read()
i=s.index('        for k in ("task_contract"')
j=s.index('if __name__')
s=s[:i]+'''        for key in ("task_contract", "task_state_ledger", "finish_gate", "agent_view"):
            self.assertIn(key, data)
        self.assertTrue(data["finish_gate"]["independent"])
        self.assertFalse(data["finish_gate"]["declared_by_agent"])
        for lm in re.finditer(r"(?<!\\\\)\\]\\(([^)\\n]+)\\)", s):
            target = lm.group(1).split("#")[0]
            if target.startswith("http"):
                continue
            self.assertTrue((p.parent / target).exists(), target)
        self.assertTrue((ROOT / "lab/tasks/T-569-evidence").is_dir())
'''+s[j:]
open(p,'w',encoding='utf-8',newline='\n').write(s)
