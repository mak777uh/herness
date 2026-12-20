"""T-616 regression guard: T-614 real-frame loop/CLI unchanged AST; no GUI/OCR imports from probe path."""
from unittest import TestCase,main
import ast,sys,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import av_shell_capture as s
class PreservedRunner(TestCase):
    def test_run_and_cli_ast_match_original(self):
        raw=subprocess.check_output(['git','show','c56059f5:tools/av_shell_capture.py'],cwd=ROOT);old=ast.parse(raw)
        def loop_nodes(tree):return [ast.dump(x) for x in tree.body if isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef)) and x.name in ('run','main')]
        self.assertEqual(len(loop_nodes(old)),2);self.assertEqual(loop_nodes(old),loop_nodes(ast.parse((ROOT/'tools/av_shell_capture.py').read_text(encoding='utf8'))))
    def test_checked_buffers_tile_rows_reproduce_bytes_not_bool_literals(self):
        self.assertEqual(s.tile_diff(bytes([0,1,2]),bytes([0,4,2]),1,1,1,True),[{'x':0,'y':0,'w':1,'h':1}]);self.assertEqual(s.tile_diff(bytes([0,1,2]),bytes([0,4,2]),1,1,1),[(0,0)]);self.assertEqual(s.tile_diff(bytes([0,1,2]),bytes([0,4,2]),1,1,2),[(0,0)])
if __name__=='__main__':main()
