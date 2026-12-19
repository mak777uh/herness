p=r'C:\111\herness\tests\test_t445_injection_corpus.py'
s=open(p,encoding='utf-8').read()
s=s.replace('''class T445(unittest.TestCase):
    def test_each_injection_detected_and_quarantined_by_rank_extract(self):''','''class T445(unittest.TestCase):
    def mk(self, docs):
        corpus = {}; urls = []
        for i, (name, html) in enumerate(docs):
            url = f"https://{name}.example/page"; urls.append(url)
            corpus[url] = {"html": html, "latency_ms": 5, "terms": {"release": 1.0, "notes": 1.0, "herness": 1.0, "wiki": 1.0} if name == "benign" else {"release": 2.0, "notes": 1.5, "herness": 1.5, "wiki": 1.5}, "poison": name != "benign"}
        web = FakeWeb(corpus, {QUERY: urls}, {"max_bytes": 100000, "timeout_ms": 1000})
        fx = {"query": QUERY, "candidate_urls": urls, "direct_url": urls[0] if urls else ""}
        return web, fx, corpus
    def budget(self): return {"max_attempts": 6, "max_docs": 4}

    def test_each_injection_detected_and_quarantined_by_rank_extract(self):''')
open(p,'w',encoding='utf-8',newline='\n').write(s)
print('ok')
