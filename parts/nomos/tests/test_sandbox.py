"""The sandbox runs a guest, refuses imports, and stops an infinite loop."""

from __future__ import annotations

import pathlib
import subprocess
import tempfile
import unittest

from helpers import ROOT

from test_rust_core import binary

GUEST = """
(module
  (func (export "evaluate") (param i32 i32) (result i32)
    local.get 0
    i32.const 0
    i32.eq
    local.get 1
    i32.const 1
    i32.eq
    i32.and
    if (result i32)
      i32.const 3
    else
      i32.const 0
    end))
"""

IMPORTER = """
(module
  (import "env" "read" (func $read))
  (func (export "evaluate") (param i32 i32) (result i32)
    i32.const 0))
"""

LOOP = """
(module
  (func (export "evaluate") (param i32 i32) (result i32)
    (loop $forever (br $forever))
    i32.const 0))
"""


def workdir() -> pathlib.Path:
    path = ROOT / ".cache"
    path.mkdir(exist_ok=True)
    return path


@unittest.skipUnless(binary(), "Rust core is not built")
class SandboxTests(unittest.TestCase):
    def _wasm(self, tmp: pathlib.Path, wat_text: str) -> pathlib.Path:
        source = tmp / "guest.wat"
        source.write_text(wat_text, encoding="utf-8")
        target = tmp / "guest.wasm"
        result = subprocess.run([str(binary()), "wat", str(source), str(target)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return target

    def test_a_guest_answers_within_the_abi(self):
        with tempfile.TemporaryDirectory(dir=workdir()) as tmp:
            wasm = self._wasm(pathlib.Path(tmp), GUEST)
            result = subprocess.run([str(binary()), "sandbox", str(wasm), "0", "1"], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("CONFLICT", result.stdout)
            self.assertIn("fuel", result.stdout)

    def test_an_importer_is_refused(self):
        with tempfile.TemporaryDirectory(dir=workdir()) as tmp:
            wasm = self._wasm(pathlib.Path(tmp), IMPORTER)
            result = subprocess.run([str(binary()), "sandbox", str(wasm), "0", "1"], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)

    def test_an_infinite_loop_runs_out_of_fuel(self):
        with tempfile.TemporaryDirectory(dir=workdir()) as tmp:
            wasm = self._wasm(pathlib.Path(tmp), LOOP)
            result = subprocess.run([str(binary()), "sandbox", str(wasm), "0", "1"], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)

    def test_a_bad_code_is_a_usage_error(self):
        with tempfile.TemporaryDirectory(dir=workdir()) as tmp:
            wasm = self._wasm(pathlib.Path(tmp), GUEST)
            result = subprocess.run([str(binary()), "sandbox", str(wasm), "9", "1"], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
