import unittest
from core.subagent_tree import SubagentTree, FakeTransport, TreeError
class T(unittest.TestCase):
    def setUp(self):
        self.tr=FakeTransport(); self.t=SubagentTree(self.tr); self.t.create("root",parent=None); self.t.create("kid",parent="root")
    def test_ancestry_and_descendants(self):
        self.t.create("g",parent="kid"); self.assertEqual(self.t.descendants("root"),["kid","g"]); self.assertEqual(self.t.nodes["g"].root,"root")
        with self.assertRaises(TreeError): self.t.create("kid",parent="root")
        with self.assertRaises(TreeError): self.t.create("x",parent="nope")
    def test_cross_tree_and_offline_sender_rejected(self):
        self.t.create("root2",parent=None)
        with self.assertRaises(TreeError) as c: self.t.send_message("root2","kid","hi")
        self.assertEqual(c.exception.code,"cross-tree")
        with self.assertRaises(TreeError): self.t.send_message("kid","root","hi")  # kid absent sender
    def test_running_steer_absent_resume_idle_result(self):
        self.t.set_status("root","running")
        self.assertEqual(self.t.send_message("root","kid","a"),"resume")
        self.t.set_status("kid","running"); self.assertEqual(self.t.send_message("root","kid","b"),"steer")
        self.t.set_status("kid","idle"); self.assertEqual(self.t.send_message("root","kid","c"),"result")
        self.assertEqual([d.kind for d in self.tr.log],["resume","steer","result"])
    def test_external_and_oneshot_rejected(self):
        self.t.set_status("root","running"); self.t.create("ext",parent="root",external=True); self.t.create("one",parent="root",continuable=False)
        for target,code in (("ext","external-reject"),("one","not-continuable")):
            with self.assertRaises(TreeError) as c: self.t.send_message("root",target,"x")
            self.assertEqual(c.exception.code,code)
    def test_external_cannot_spawn_and_bad_status(self):
        self.t.set_status("root","running"); self.t.create("ext",parent="root",external=True)
        with self.assertRaises(TreeError) as c: self.t.create("x",parent="ext")
        self.assertEqual(c.exception.code,"external-spawn")
        with self.assertRaises(TreeError): self.t.set_status("kid","weird")
if __name__=="__main__": unittest.main()
