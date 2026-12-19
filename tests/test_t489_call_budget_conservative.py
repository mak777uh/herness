import unittest
from core.web_call_budget import CallBudget, CallController, RetryPolicy, Refusal
class T489(unittest.TestCase):
    def test_exception_after_send_keeps_slot(self):
        c=CallController(["bing"], budget=CallBudget(tokens_per_sec=100, burst=10, clock=lambda:0.0), retry=RetryPolicy(max_attempts=1), clock=lambda:0.0, sleep=lambda s:None)
        def invoke(p): raise TimeoutError("after send")
        with self.assertRaises(Refusal): c.call("a","web",invoke)
        self.assertEqual(c.budget.snapshot("a","web")["total_calls"],1)
    def test_explicit_no_contact_refund(self):
        c=CallController(["bing"], budget=CallBudget(tokens_per_sec=100, burst=10, clock=lambda:0.0), retry=RetryPolicy(max_attempts=1), clock=lambda:0.0, sleep=lambda s:None)
        def invoke(p):
            e=Refusal("provider_unavailable","preflight refused",provider=p); e.detail="no-contact"; raise e
        with self.assertRaises(Refusal): c.call("a","web",invoke)
        self.assertEqual(c.budget.snapshot("a","web")["total_calls"],0)
if __name__=="__main__": unittest.main()
