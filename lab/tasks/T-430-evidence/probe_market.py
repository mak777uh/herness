import json, sys, urllib.request, datetime
out, = sys.argv[1:2]
urls = {
 "anthropic_text_editor_docs": "https://platform.claude.com/docs/en/agents-and-tools/tool-use/text-editor-tool.md",
 "openai_code_interpreter_docs": "https://developers.openai.com/api/docs/guides/tools-code-interpreter",
 "mcp_tools_spec": "https://modelcontextprotocol.io/specification/2025-11-25/server/tools",
 "aider_editblock_docs": "https://aider.chat/docs/more/edit-formats.html",
 "aider_repo_map_docs": "https://aider.chat/docs/repomap.html",
 "browser_use_github": "https://api.github.com/repos/browser-use/browser-use",
 "playwright_mcp_github": "https://api.github.com/repos/microsoft/playwright-mcp",
 "gemini_cli_github": "https://api.github.com/repos/google-gemini/gemini-cli",
 "serena_github": "https://api.github.com/repos/oraios/serena",
 "openhands_github": "https://api.github.com/repos/All-Hands-AI/OpenHands",
 "claude_code_best_practices": "https://www.anthropic.com/engineering/claude-code-best-practices",
}
res = {"fetched_at_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "sources": []}
for key, url in urls.items():
    rec = {"label": key, "url": url}
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "herness-triad-r0/0.1 (research; no secrets)", "Accept": "text/html,text/markdown,application/json"})
        with urllib.request.urlopen(req, timeout=10) as r:
            body = r.read(400_000); rec["http_status"] = r.status; rec["content_type"] = r.headers.get("Content-Type", ""); rec["bytes"] = len(body)
            if key.endswith("_github"):
                d = json.loads(body); rec["description"] = (d.get("description") or "")[:200]; rec["stars"] = d.get("stargazers_count"); rec["license"] = (d.get("license") or {}).get("spdx_id"); rec["language"] = d.get("language")
            else:
                txt = body.decode("utf-8", "replace")
                rec["contains"] = {k: (k in txt) for k in ("view", "create", "str_replace", "insert", "sandbox", "tools/call", "edit_file", "write_file", "search_replace", "run_command")}
    except Exception as e:
        rec["error"] = (type(e).__name__ + ": " + str(e)[:120])
    res["sources"].append(rec)
res["note"] = "Live metadata probe. External content untrusted; presence flags only, not endorsement."
open(out + r"\live-market-probe.json", "w", encoding="utf-8").write(json.dumps(res, indent=2, ensure_ascii=False))
for s in res["sources"]:
    print(s["label"], s.get("http_status"), s.get("error", ""), s.get("stars", ""), s.get("description", "")[:80], s.get("contains", ""))
