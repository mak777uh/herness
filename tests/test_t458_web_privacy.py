"""T-458 tests: privacy scrubbing of queries. Run: python tests/test_t458_web_privacy.py"""
from __future__ import annotations
import sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.web_privacy import ScrubbedQuery, scrub_query


class ScrubTests(unittest.TestCase):
    def check(self, text, expected_fragment=None, flags_include=(), flags_exclude=()):
        r = scrub_query(text)
        self.assertIsInstance(r, ScrubbedQuery)
        for f in flags_include:
            self.assertIn(f, r.flags, f"{text!r} -> {r.as_dict()}")
        for f in flags_exclude:
            self.assertNotIn(f, r.flags, f"{text!r} -> {r.as_dict()}")
        if expected_fragment is not None:
            self.assertIn(expected_fragment, r.text, r.as_dict())
        return r

    def test_email_ru_en(self) -> None:
        r = self.check("write to ivan.petrov@example.com please", "<EMAIL>", ("email",))
        self.assertNotIn("ivan.petrov", r.text)
        r2 = self.check("отправь на support@company.ru письмо", "<EMAIL>", ("email",))
        self.assertEqual(r2.text, "отправь на <EMAIL> письмо")
        self.assertEqual(r2.redactions[0]["kind"], "email")

    def test_phones_ru_international(self) -> None:
        r = self.check("позвони +7 999 123-45-67 сегодня", "<PHONE>", ("phone_intl",))
        self.assertNotIn("999", r.text)
        r2 = self.check("call 8 (495) 123-45-67 now", "<PHONE>", ("phone_ru",))
        r3 = self.check("dial +44 20 7946 0958", "<PHONE>", ("phone_intl",))
        # benign numbers preserved: year, price, version, time
        for benign in ("Python 3.13 released in 2026", "цена 1500 рублей", "version 1.2.3.4", "time 12:30:45", "3 + 4 = 7"):
            r = scrub_query(benign)
            self.assertEqual(r.text, benign, benign); self.assertEqual(r.flags, [], benign)

    def test_paths_windows_unix(self) -> None:
        r = self.check(r"open C:\Users\Ivan\Documents\report.txt please", "<LOCAL_PATH>", ("windows_path",))
        self.assertNotIn("Ivan", r.text)
        r2 = self.check("check /home/alice/.ssh/id_rsa key", "<LOCAL_PATH>", ("unix_home_path",))
        self.assertNotIn("alice", r2.text)
        r3 = self.check("see /etc/passwd and /var/log/syslog", "<LOCAL_PATH>", ("unix_home_path",))
        self.assertNotIn("passwd", r3.text)
        # benign: URLs, dates, paths in API docs not local? (we only strip listed prefixes)
        self.assertEqual(scrub_query("https://example.com/docs/v1/api").text, "https://example.com/docs/v1/api")

    def test_secrets(self) -> None:
        r = self.check("use key sk-proj-abcdefghijklmnop1234567890 now", "<SECRET:sk>", ("secret_sk",))
        self.assertNotIn("abcdefghij", r.text)
        r2 = self.check("token ghp_abcdefghijklmnopqrstuvwxyz123456", "<SECRET:ghp>", ("secret_ghp",))
        r3 = self.check("AWS AKIAIOSFODNN7EXAMPLE here", "<SECRET:aws>", ("secret_aws",))
        r4 = self.check("xoxb-1234567890-abcdefghij", "<SECRET:slack>", ("secret_slack",))
        r5 = self.check("jwt eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxIn0.abcdefghijklmnopqrstuvwx", "<SECRET:jwt>", ("secret_jwt",))
        r6 = self.check("token=0123456789abcdef0123456789abcdef", "<SECRET:hex>", ("labelled_hex",))
        self.assertNotIn("0123456789abcdef", r6.text)

    def test_generic_hex_only_when_labelled_and_benign_hash_ok(self) -> None:
        r = scrub_query("sha256 0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef")
        # unlabelled long hex (e.g. hash) kept — avoids over-redaction
        self.assertEqual(r.flags, [])
        r2 = self.check("password = abcdefghijklmnopqrstuvwxyz12", "<SECRET:b64>", ("labelled_b64",))
        self.assertNotIn("abcdefghijklmnop", r2.text)
        r3 = self.check("ключ: abcdefghijklmnopqrstuvwxyz12", "<SECRET:b64>", ("labelled_b64",))
        r4 = self.check("пароль=0123456789abcdef0123456789abcdef", "<SECRET:hex>", ("labelled_hex",))

    def test_private_ips_and_hosts(self) -> None:
        r = self.check("connect to 192.168.1.10 now", "<PRIVATE_IP>", ("ipv4",))
        self.assertNotIn("192.168.1.10", r.text)
        self.check("gateway 10.0.0.1:8080", "<PRIVATE_IP>", ("ipv4",))
        self.check("http://intranet.corp.local/wiki", "<PRIVATE_HOST>", ("private_host",))
        self.check("host printer.lan works", "<PRIVATE_HOST>", ("private_host",))
        self.check("fe80::1 is link local", "<PRIVATE_IP>", ("ipv6",))
        # public domain names benign
        for benign in ("site:example.com search", "docs.python.org tutorial", "https://www.google.com/search?q=test", "router my home network guide", "local history of city"):
            r = scrub_query(benign)
            self.assertEqual(r.flags, [], f"{benign} -> {r.as_dict()}")

    def test_file_name_with_action_words(self) -> None:
        r = self.check("attach salary.xlsx to the email", "<FILE_NAME>", ("file_name",))
        self.assertNotIn("salary.xlsx", r.text)
        r2 = self.check("отправь договор.pdf на почту", "<FILE_NAME>", ("file_name",))
        # plain browsing query with a filename mention without action not flagged
        r3 = scrub_query("explain pdf format")
        self.assertNotIn("file_name", r3.flags)

    def test_benign_ru_en_preserved(self) -> None:
        for benign in ("Python asyncio tutorial", "как приготовить борщ", "herness task engine design review", "best JSON parser 2026", "T-449 executor research", "best coffee price 1500", "1000 рублей", "café in Paris"):
            r = scrub_query(benign)
            self.assertEqual(r.text, benign, benign); self.assertEqual(r.flags, [], benign); self.assertEqual(r.redactions, [], benign)

    def test_empty_none_and_multi(self) -> None:
        for q in ("", None, "   "):
            r = scrub_query(q)
            self.assertEqual(r.flags, []); self.assertEqual(r.redactions, [])
        r = self.check("Mail A@B.COM or 8-999-111-22-33", "<EMAIL>", ("email", "phone_ru"))
        self.assertIn("<PHONE>", r.text)
        self.assertEqual([x["kind"] for x in r.redactions], ["email", "phone_ru"])
        self.assertLess(r.redactions[0]["start"], r.redactions[1]["start"])

    def test_deterministic_and_dict(self) -> None:
        q = "email a@b.com call +7 999 123 45 67 path /home/x/y token sk-abcdefghijklmnopqrstuvwx"
        a = scrub_query(q).as_dict(); b = scrub_query(q).as_dict()
        self.assertEqual(a, b); self.assertEqual(a["schema"], "herness.web-privacy.v1")
        self.assertNotIn("a@b.com", a["text"]); self.assertNotIn("/home/x/y", a["text"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
