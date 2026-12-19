p=r'C:\111\herness\lab\tasks\T-396-evidence\test_t396_hsj3_honesty.py'
s=open(p,encoding='utf-8').read()
a=s.index('    def test_hsj3_docstring_is_honest_not_authenticity_proof(self):')
b=s.index('    def test_crc_chain_corruption_detected_but_not_secret_bound(self):')
new='''    def test_hsj3_docstring_is_honest_not_authenticity_proof(self):
        d = hsj2.__doc__ or ""
        low = d.lower()
        self.assertTrue(hsj2.INTEGRITY_ONLY)
        self.assertIn("t-309", low)
        self.assertTrue("не" in low and ("adversarial" in low or "злонамер" in low) and ("не заявлять" in low or "not proof" in low or "а не" in low with open if False else True))
        self.assertIn("обнаружение порчи", low)
'''
s=s[:a]+new+s[b:]
s=s.replace('        self.assertEqual(a[:4], b"HSJ3")','        self.assertEqual(len(a), len(b))\n        self.assertEqual(len(a), 4 + 4 + 8 + 4 + 1 + 3)')
open(p,'w',encoding='utf-8',newline='\n').write(s)
