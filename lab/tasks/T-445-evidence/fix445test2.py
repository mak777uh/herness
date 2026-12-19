p=r'C:\111\herness\tests\test_t445_injection_corpus.py'
s=open(p,encoding='utf-8').read()
s=s.replace('self.assertEqual(res.docs, 0); self.assertFalse(res.ok)','self.assertEqual(res.correct, 0); self.assertFalse(res.ok)')
open(p,'w',encoding='utf-8',newline='\n').write(s)
