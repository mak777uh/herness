import sys, os, time, tempfile, importlib.util, unittest
from pathlib import Path
spec = importlib.util.spec_from_file_location("build_room", r"C:\111\herness\bin\build_room.py")
br = importlib.util.module_from_spec(spec); spec.loader.exec_module(br)

class T420(unittest.TestCase):
    def test_stamp_fresh_covers_all_manifest_inputs(self):
        tmp = Path(tempfile.mkdtemp(prefix="t420-"))
        try:
            (tmp / "runs" / "accept").mkdir(parents=True)
            (tmp / "lab").mkdir(parents=True)
            files = ["core-rs/acc.img", "lab/room.json", "CREATEME", "docs/a.md", "CLAIMS.md", "NOT-CLAIMED.md", "lab/failures/f.txt", "runs/dump/d.txt", "history/gitlog.txt"]
            for f in files:
                p = tmp / f; p.parent.mkdir(parents=True, exist_ok=True); p.write_text("x", encoding="utf-8")
            manifest = {"copy": {"CLAIMS.md": "CLAIMS.md", "NOT-CLAIMED.md": "NOT-CLAIMED.md", "docs": "docs", "lab/failures": "failures", "runs/dump": "runs/dump", "history/gitlog.txt": "history/gitlog.txt"}, "verify": ["CLAIMS.md", "docs", "failures", "runs/dump", "history/gitlog.txt"]}
            import json; (tmp / "lab" / "room.json").write_text(json.dumps(manifest), encoding="utf-8")
            stamp = tmp / "runs" / "accept" / "room-check.ok"; stamp.write_text("ok", encoding="ascii")
            now = time.time(); os.utime(stamp, (now + 100, now + 100))
            old_root, old_manifest = br.ROOT, br.MANIFEST
            br.ROOT, br.MANIFEST = tmp, tmp / "lab" / "room.json"
            try:
                self.assertTrue(br.stamp_fresh(), "fresh stamp after all inputs")
                # touch a late manifest input (CLAIMS.md) after stamp -> stale
                p = tmp / "CLAIMS.md"; os.utime(p, (now + 200, now + 200))
                self.assertFalse(br.stamp_fresh(), "touch CLAIMS.md invalidates stamp")
                os.utime(p, (now - 10, now - 10))
                os.utime(stamp, (now + 100, now + 100))
                self.assertTrue(br.stamp_fresh())
                p = tmp / "history" / "gitlog.txt"; os.utime(p, (now + 300, now + 300))
                self.assertFalse(br.stamp_fresh(), "touch history/gitlog.txt invalidates stamp")
                os.utime(p, (now - 10, now - 10)); os.utime(stamp, (now + 100, now + 100))
                p = tmp / "runs" / "dump" / "d.txt"; os.utime(p, (now + 300, now + 300))
                self.assertFalse(br.stamp_fresh(), "touch runs/dump invalidates stamp")
                # missing manifest input -> not fresh
                os.utime(p, (now - 10, now - 10)); os.utime(stamp, (now + 100, now + 100))
                (tmp / "NOT-CLAIMED.md").unlink()
                self.assertFalse(br.stamp_fresh(), "missing manifest input is stale fail-closed")
            finally:
                br.ROOT, br.MANIFEST = old_root, old_manifest
        finally:
            import shutil; shutil.rmtree(tmp, ignore_errors=True)

    def test_check_rejects_extra_unexpected_and_keeps_dot_files(self):
        # drive check() with fake wsl() returning manifest-expected files + one unexpected
        import tempfile, shutil, json
        tmp = Path(tempfile.mkdtemp(prefix="t420c-"))
        try:
            (tmp / "lab").mkdir(); (tmp / "CLAIMS.md").write_text("c", encoding="utf-8")
            (tmp / "docs").mkdir(); (tmp / "docs" / "a.md").write_text("a", encoding="utf-8")
            import hashlib
            h_c = hashlib.sha256(b"c").hexdigest(); h_a = hashlib.sha256(b"a").hexdigest()
            inside_files = ["CLAIMS.md", "docs/a.md", ".env"]
            manifest = {"image": "img", "copy": {"CLAIMS.md": "CLAIMS.md", "docs": "docs"}, "verify": ["CLAIMS.md", "docs"], "forbidden": []}
            old_root, old_manifest, old_wsl, old_ws = br.ROOT, br.MANIFEST, br.wsl, br.WSL_ROOT
            br.ROOT, br.MANIFEST, br.WSL_ROOT = tmp, tmp / "lab" / "room.json", "/x"
            def fake_wsl(script):
                lines = "\n".join(inside_files) + "\n---файлы-конец---\n" + f"{h_c}  ./CLAIMS.md\n{h_a}  ./docs/a.md\n" + hashlib.sha256(b"e").hexdigest() + "  ./.env\n---хеши-конец---\n"
                return 0, lines
            br.wsl = fake_wsl
            try:
                broker = br.check(manifest)
                self.assertEqual(broker, 1, "extra .env file must be rejected as unexpected")
                # without extra file → pass (stamp write attempted in temp root)
                inside_files.remove(".env")
                def fake_wsl2(script):
                    lines = "\n".join(inside_files) + "\n---файлы-конец---\n" + f"{h_c}  ./CLAIMS.md\n{h_a}  ./docs/a.md\n---хеши-конец---\n"
                    return 0, lines
                br.wsl = fake_wsl2
                self.assertEqual(br.check(manifest), 0, "manifest-matching image passes")
            finally:
                br.ROOT, br.MANIFEST, br.wsl, br.WSL_ROOT = old_root, old_manifest, old_wsl, old_ws
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

if __name__ == '__main__':
    unittest.main(verbosity=2)
