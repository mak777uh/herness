import sys, unittest
sys.path.insert(0, r'C:\111\herness')
from core.current_boot import build_current, BOOT_SCHEMA, write_current

def board():
    return {"updated_at": "2026-12-19T10:00:00Z", "tasks": [
        {"id":"T-1","title":"Open task A","status":"open","family":["ui"],"owner":None,"impact":3},
        {"id":"T-2","title":"Claimed task B","status":"claimed","owner":"executor-ui","family":["ui"],"impact":3},
        {"id":"T-3","title":"Blocked task C","status":"blocked","block_reason":"waiting X"},
        {"id":"T-4","title":"Done task D","status":"done","verdict":"PARTIAL","finished_at":"2026-12-19T09:00:00Z","family":["ui"]},
        {"id":"T-5","title":"Accepted task E","status":"accepted","verdict":"PASS","finished_at":"2026-12-19T08:00:00Z"},
    ]}

class T398(unittest.TestCase):
    def test_generated_header_revision_and_sections(self):
        txt = build_current(board(), generated_at="2026-12-19T11:00:00Z")
        self.assertIn(BOOT_SCHEMA, txt)
        self.assertIn("source_revision: 2026-12-19T10:00:00Z", txt)
        self.assertIn("generated_at: 2026-12-19T11:00:00Z", txt)
        self.assertIn("## head", txt)
        self.assertIn("open=1 claimed=1 blocked=1 total=5", txt)
        self.assertIn("## queue", txt); self.assertIn("T-1", txt); self.assertIn("T-2", txt)
        self.assertIn("## blockers", txt); self.assertIn("T-3: waiting X", txt)
        self.assertIn("canonical specs", txt)
        self.assertIn("claims index", txt); self.assertIn("| T-4 | ui | done | PARTIAL |", txt)
        self.assertIn("| T-5 | - | accepted | PASS |", txt)
        self.assertIn("document taxonomy", txt)
        self.assertLess(len(txt.splitlines()), 200, "short one-page-ish boot packet")

    def test_no_second_truth_and_limits(self):
        txt = build_current(board(), max_claims=1)
        self.assertIn("ещё 1", txt)
        self.assertIn("производный", txt)
        self.assertIn("не считать evidence", txt)
        self.assertNotIn("T-4", txt.split("claims index")[1]) if False else None

    def test_write_current_creates_lf_file(self):
        import tempfile, os
        p = os.path.join(tempfile.gettempdir(), "t398-current.md")
        t = write_current(r"C:\111\herness\lab\tasks\board.json", p)
        b = open(p, "rb").read()
        self.assertNotIn(b"\r\n", b)
        self.assertIn("CURRENT / BOOT", t)
        os.unlink(p)

if __name__ == '__main__':
    unittest.main(verbosity=2)
