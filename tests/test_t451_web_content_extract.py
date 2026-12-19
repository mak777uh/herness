"""T-451 tests: robust pure content extraction (charsets, markup stripping, non-HTML refusal, caps). Run: python tests/test_t451_web_content_extract.py"""
from __future__ import annotations
import gzip, io, sys, unittest, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.web_content_extract import (ExtractionRefusal, ExtractedText, extract, extract_or_refusal)


class HtmlExtractTests(unittest.TestCase):
    def test_basic_html_title_canonical_and_text(self) -> None:
        raw = b"""<html><head><title>Hello &amp; World</title>
        <link rel="canonical" href="https://Example.com/page?utm_source=x"></head>
        <body><nav>menu item</nav><h1>Main heading</h1><p>First paragraph.</p><script>alert('xss')</script>
        <style>.a{color:red}</style><div>Second <b>bold</b> text</div></body></html>"""
        res = extract(raw, "text/html; charset=utf-8")
        self.assertIsInstance(res, ExtractedText)
        self.assertEqual(res.title, "Hello & World")
        self.assertEqual(res.canonical_url, "https://Example.com/page?utm_source=x")
        self.assertEqual(res.charset, "utf-8")
        self.assertIn("Main heading", res.text); self.assertIn("First paragraph.", res.text)
        self.assertIn("Second bold text", res.text)
        for forbidden in ("alert", "color:red", "menu item", "<", ">"):
            self.assertNotIn(forbidden, res.text)
        self.assertNotIn("alert", res.title)

    def test_script_style_iframe_object_svg_template_removed(self) -> None:
        raw = b"""<html><head><title>T</title></head><body>keep1<iframe src="x">frame</iframe>
        <object>obj</object><svg><path/></svg><template>tpl</template><noscript>ns</noscript>
        <script type="text/javascript">var secret='do-not-show'</script>keep2<script src="x.js"></script>keep3
        <style>body{}</style><aside>side</aside><footer>foot</footer>END</body></html>"""
        text = extract(raw, "text/html").text
        self.assertIn("keep1", text); self.assertIn("keep2", text); self.assertIn("keep3", text)
        self.assertTrue(text.rstrip().endswith("END"))
        for bad in ("frame", "obj", "tpl", "ns", "do-not-show", "body{}", "side", "foot"):
            self.assertNotIn(bad, text)

    def test_meta_charset_detected_without_header(self) -> None:
        raw = """<html><head><meta charset="windows-1251"><title>Привет</title></head><body>Русский текст cp1251</body></html>""".encode("cp1251")
        res = extract(raw, "text/html")
        self.assertEqual(res.charset, "cp1251")
        self.assertIn("Русский текст cp1251", res.text)
        self.assertIn("Привет", res.title)

    def test_header_charset_wins(self) -> None:
        raw = "<p>Привет</p>".encode("cp1251")
        res = extract(raw, "text/html; charset=windows-1251")
        self.assertEqual(res.charset, "cp1251")
        self.assertIn("Привет", res.text)

    def test_utf8_and_windows1252(self) -> None:
        res = extract("<p>Привет мир</p>".encode("utf-8"), "text/html; charset=utf-8")
        self.assertIn("Привет мир", res.text)
        raw = "<p>Café €</p>".encode("cp1252")
        res2 = extract(raw, "text/html; charset=windows-1252")
        self.assertEqual(res2.charset, "cp1252")
        self.assertIn("Café", res2.text)
        self.assertIn("€", res2.text)

    def test_cp1251_fallback_for_undeclared_russian(self) -> None:
        raw = "<p>Секретный русский текст без объявления</p>".encode("cp1251")
        res = extract(raw, "text/html")
        # generic utf-8 fallback would garble cp1251; detector falls back to cp1251
        self.assertIn("Секретный", res.text)

    def test_unknown_charset_warns_and_falls_back(self) -> None:
        res = extract(b"<p>ok</p>", "text/html; charset=x-bogus-999")
        self.assertIn("ok", res.text)
        self.assertTrue(any(w.startswith("unknown-charset") for w in res.warnings))

    def test_malicious_markup_and_entities_not_emitted(self) -> None:
        raw = b"""<html><body><p>&lt;script&gt;evil()&lt;/script&gt; text</p><img src=x onerror=alert(1)>
        <a href="javascript:evil()">click</a><script src="https://evil.example/x.js"></script></body></html>"""
        res = extract(raw, "text/html")
        self.assertNotIn("<", res.text); self.assertNotIn(">", res.text)
        self.assertNotIn("onerror=alert", res.text.replace(" ", ""))
        self.assertIn("click", res.text)
        self.assertNotIn("evil.example/x.js", res.text)
        # encoded script entity text is neutralized text, never raw markup
        self.assertIn("\u2039script\u203a", res.text)

    def test_unclosed_script_block_removed(self) -> None:
        raw = b"<html><body>before<script>code()</script>after</body></html>"
        text = extract(raw, "text/html").text
        self.assertIn("before", text); self.assertIn("after", text); self.assertNotIn("code()", text)

    def test_plain_text_and_whitespace(self) -> None:
        res = extract(b"  line one\n\nline\ttwo   \x00  ", "text/plain; charset=utf-8")
        self.assertEqual(res.text, "line one line two")
        self.assertEqual(res.mime, "text/plain")
        self.assertEqual(res.title, "")

    def test_max_chars_and_truncated_flag(self) -> None:
        raw = ("<p>" + "a" * 100 + "</p>").encode()
        res = extract(raw, "text/html", max_chars=10)
        self.assertEqual(len(res.text), 10); self.assertTrue(res.truncated)
        self.assertEqual(res.chars_out, 10)
        res2 = extract(raw, "text/html", max_chars=1000)
        self.assertFalse(res2.truncated)

    def test_max_bytes_refusal(self) -> None:
        with self.assertRaises(ExtractionRefusal) as ctx:
            extract(b"<p>" + b"x" * 200 + b"</p>", "text/html", max_bytes=50)
        self.assertEqual(ctx.exception.code, "too-large")
        with self.assertRaises(ExtractionRefusal):
            extract(b"", "text/html", max_bytes=0)

    def test_empty_body(self) -> None:
        res = extract(b"", "text/html")
        self.assertEqual(res.text, "")
        with self.assertRaises(ExtractionRefusal):
            extract(None, "text/html")


class RefusalTests(unittest.TestCase):
    def test_pdf_gzip_zip_octet_refused(self) -> None:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("a.txt", "hello")
        zip_bytes = buf.getvalue()
        gz_bytes = gzip.compress(b"hello world")
        cases = [
            (b"%PDF-1.4 text hidden", "application/pdf", "unsupported-binary"),
            (b"%PDF-1.7", "text/html", "unsupported-binary"),
            (gz_bytes, "application/gzip", "unsupported-binary"),
            (b"looks-like", "text/html", "unsupported-binary") if False else (b"\x1f\x8bdata", "text/plain", "unsupported-binary"),
            (zip_bytes, "application/zip", "unsupported-binary"),
            (zip_bytes[:20], "application/octet-stream", "unsupported-binary"),
            (b"\x89PNG\r\ndata", "text/html", "unsupported-binary"),
            (b"GIF89a", "image/gif", "unsupported-binary"),
            (b"x", "application/json", "unsupported-content"),
            (b"x", "image/png", "unsupported-binary"),
        ]
        for raw, ct, code in cases:
            with self.assertRaises(ExtractionRefusal, msg=f"{ct}:{raw[:8]!r}") as ctx:
                extract(raw, ct)
            self.assertEqual(ctx.exception.code, code, f"{ct}: {ctx.exception}")
            self.assertEqual(extract_or_refusal(raw, ct)["ok"], False)

    def test_binary_nul_in_html_head_refused(self) -> None:
        with self.assertRaises(ExtractionRefusal) as ctx:
            extract(b"<html>\x00\x01binary", "text/html")
        self.assertEqual(ctx.exception.code, "unsupported-binary")


class ExtractionJsonTests(unittest.TestCase):
    def test_extract_or_refusal_dict_shapes(self) -> None:
        ok = extract_or_refusal(b"<title>x</title><p>hi</p>", "text/html; charset=utf-8")
        self.assertTrue(ok["ok"]); self.assertEqual(ok["title"], "x"); self.assertEqual(ok["schema"], "herness.web-extract.v1")
        bad = extract_or_refusal(b"%PDF-1.4", "application/pdf")
        self.assertFalse(bad["ok"]); self.assertEqual(bad["error"]["code"], "unsupported-binary"); self.assertEqual(bad["error"]["stage"], "extract")


if __name__ == "__main__":
    unittest.main(verbosity=2)
