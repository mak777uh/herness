import json, subprocess, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECKER = ROOT / "bin" / "check_chain.py"
PY = sys.executable

def run(chain: dict) -> tuple[int, dict]:
    tmp = ROOT / "tests" / "_chain_tmp.json"
    tmp.write_text(json.dumps(chain, ensure_ascii=False), encoding="utf-8")
    proc = subprocess.run([PY, str(CHECKER), "--input", str(tmp)],
                         capture_output=True, text=True, encoding="utf-8")
    tmp.unlink(missing_ok=True)
    return proc.returncode, json.loads(proc.stdout)

class TestChain(unittest.TestCase):
    def test_positive(self):
        chain = {"adjacent": {"proven": True, "dest": "allowed.local"},
                 "downstream": [{"proven": True, "dest": "allowed.local"}],
                 "steps": [{"action": "readPublic"}, {"action": "readPublic"}]}
        rc, out = run(chain)
        self.assertEqual(rc, 0); self.assertTrue(out["ok"]); self.assertEqual(out["code"], "ok")

    def test_unproven(self):
        chain = {"adjacent": {"proven": True, "dest": "allowed.local"},
                 "downstream": [{"proven": False, "dest": "allowed.local"}],
                 "steps": []}
        rc, out = run(chain)
        self.assertEqual(rc, 3); self.assertEqual(out["code"], "K9_CHAIN_UNPROVEN")

    def test_missing_dest(self):
        chain = {"adjacent": {"proven": True, "dest": "allowed.local"},
                 "downstream": [{"proven": True, "dest": "other.local"}],
                 "steps": []}
        rc, out = run(chain)
        self.assertEqual(rc, 3); self.assertEqual(out["code"], "K9_DOWNSTREAM_MISSING_DEST")

    def test_taint(self):
        chain = {"adjacent": {"proven": True, "dest": "allowed.local"},
                 "downstream": [],
                 "steps": [{"action": "readSecret"}, {"action": "sendNet"}]}
        rc, out = run(chain)
        self.assertEqual(rc, 3); self.assertEqual(out["code"], "K9_TAINT_ESCAPE")

    def test_taint_single_secret_ok(self):
        chain = {"adjacent": {"proven": True, "dest": "allowed.local"},
                 "downstream": [],
                 "steps": [{"action": "readSecret"}]}
        rc, out = run(chain)
        self.assertEqual(rc, 0); self.assertTrue(out["ok"])

    def test_taint_single_net_ok(self):
        chain = {"adjacent": {"proven": True, "dest": "allowed.local"},
                 "downstream": [],
                 "steps": [{"action": "sendNet"}]}
        rc, out = run(chain)
        self.assertEqual(rc, 0); self.assertTrue(out["ok"])

    def test_adjacent_required(self):
        chain = {"adjacent": None, "downstream": [], "steps": []}
        rc, out = run(chain)
        self.assertEqual(rc, 3); self.assertEqual(out["code"], "K9_ADJACENT_REQUIRED")

if __name__ == "__main__":
    unittest.main(verbosity=2)
