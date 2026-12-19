import json, sys, urllib.request, urllib.parse, datetime, time, xml.etree.ElementTree as ET
out, = sys.argv[1:2]
titles = {
 "ractive": "Direct Instruction Tuning Optimizing",
 "selfrag": "Self-RAG Learning to Retrieve Generate and Critique",
 "react": "ReAct Synergizing Reasoning and Acting",
 "toolformer": "Toolformer Language Models Can Teach Themselves",
 "swebench": "SWE-bench Can Language Models Resolve Real-World GitHub Issues",
 "agentless": "Agentless Demystifying LLM-based Software Engineering Agents",
 "mempalace": "Benchmarking Memory Systems in Large Language Models",
 "bincode": "BingCode Incremental Patch Editing",
 "patchdiff": "PatchDiff Cost-Aware Patch Verification",
}
res = {"fetched_at_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "queries": []}
for key, t in titles.items():
    # arXiv API: ti:"..." exact phrase search; URL-encode
    q = 'ti:"%s"' % t.replace('"', '')
    url = "https://export.arxiv.org/api/query?search_query=" + urllib.parse.quote(q) + "&max_results=2"
    rec = {"label": "arxiv:" + key, "url": url}
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "herness-triad-r0/0.1 (research; no secrets)"})
        with urllib.request.urlopen(req, timeout=10) as r:
            body = r.read(600_000); rec["http_status"] = r.status
        ns = {"a": "http://www.w3.org/2005/Atom"}
        root = ET.fromstring(body)
        rec["titles"] = [{"id": e.findtext("a:id", "", ns), "title": " ".join(e.findtext("a:title", "", ns).split()), "published": e.findtext("a:published", "", ns), "authors": [a.findtext("a:name", "", ns) for a in e.findall("a:author", ns)][:4]} for e in root.findall("a:entry", ns)]
    except Exception as e:
        rec["error"] = type(e).__name__
    res["queries"].append(rec)
    time.sleep(3.2)  # arXiv API politeness: 1 request / 3 s
res["note"] = "Metadata only; not read in full; arXiv title search returns approximate matches. Unverified."
open(out + r"\live-science-probe.json", "w", encoding="utf-8").write(json.dumps(res, indent=2, ensure_ascii=False))
for q in res["queries"]:
    print(q["label"], q.get("http_status"), q.get("error", ""), [(x["id"].split("/abs/")[-1], x["title"][:90], x["published"][:10]) for x in q.get("titles", [])][:2])
