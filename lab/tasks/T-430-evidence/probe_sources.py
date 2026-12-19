import json, sys, urllib.request, urllib.parse, datetime
out, = sys.argv[1:2]
res = {"fetched_at_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "queries": []}
def get(url, timeout=8):
    req = urllib.request.Request(url, headers={"User-Agent": "herness-triad-r0/0.1 (research; no secrets)"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read(400_000)
def q(label, url, extract):
    rec = {"label": label, "url": url}
    try:
        st, body = get(url)
        rec["http_status"] = st
        rec["bytes"] = len(body)
        rec.update(extract(body))
    except Exception as e:
        rec["error"] = f"{type(e).__name__}: {str(e)[:160]}"
    res["queries"].append(rec)
def arxiv(title):
    import xml.etree.ElementTree as ET
    def f(body):
        root = ET.fromstring(body)
        ns = {"a": "http://www.w3.org/2005/Atom"}
        ents = root.findall("a:entry", ns)
        recs = []
        for e in ents[:3]:
            recs.append({"id": e.findtext("a:id", "", ns), "title": " ".join(e.findtext("a:title", "", ns).split()), "published": e.findtext("a:published", "", ns), "authors": [a.findtext("a:name", "", ns) for a in e.findall("a:author", ns)][:4]})
        return {"titles": recs}
    return f
def oa(body):
    d = json.loads(body)
    return {"returned": len(d.get("results", []))}
q("arxiv:ractive", "https://export.arxiv.org/api/query?search_query=ti:direct%20instruction%20tuning%20optimizing&max_results=3", arxiv("r"))
q("arxiv:self-rag", "https://export.arxiv.org/api/query?search_query=ti:self-rag%20learning%20to%20retrieve&max_results=3", arxiv("s"))
q("openalex:test-time-scaling", "https://api.openalex.org/works?search=test-time%20scaling%20compute-optimal%20search&per-page=3&select=id,doi,title,publication_year", oa)
q("openalex:SWE-bench", "https://api.openalex.org/works?search=SWE-bench%20resolving%20real-world%20github%20issues&per-page=3&select=id,doi,title,publication_year", oa)
q("crossref:bincode", "https://api.crossref.org/works?query.bibliographic=bincode%20automatic%20incremental%20code%20editing&rows=2&select=DOI,title,published", lambda b: {"titles": [{"doi": i.get("DOI"), "title": i.get("title", [""])[0][:140], "published": i.get("published")} for i in json.loads(b).get("message", {}).get("items", [])]})
res["note"] = "Metadata-only live probe. Results are external, unverified by reading full text; do not treat as scientific evidence of superiority."
open(out + r"\live-sources-probe.json", "w", encoding="utf-8").write(json.dumps(res, indent=2, ensure_ascii=False))
print(json.dumps(res, ensure_ascii=False, indent=1))
