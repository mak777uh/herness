import sys, unittest
sys.path.insert(0, r'C:\111\herness\bin')
import hsj2

class T396(unittest.TestCase):
    def test_hsj3_docstring_is_honest_not_authenticity_proof(self):
        d = (hsj2.__doc__ or "").lower()
        self.assertTrue(hsj2.INTEGRITY_ONLY)
        self.assertIn("t-309", d)
        self.assertIn("не", d)
        self.assertIn("обнаружение порчи", d)
        self.assertTrue("adversarial" in d or "злонамер" in d)
    def test_crc_chain_corruption_detected_and_format(self):
        a = hsj2.frame(1, hsj2.DATA, b"abc")
        b = hsj2.frame(1, hsj2.DATA, b"abd")
        self.assertNotEqual(a, b)
        self.assertEqual(len(a), 4 + 8 + 4 + 1 + 3)

if __name__ == '__main__':
    unittest.main(verbosity=2)
