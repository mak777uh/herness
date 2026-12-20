"""Read-only public raw GETs for T-567; save textual primary sources and exact local hashes in a manifest. No downloaded code executed."""
import hashlib
import json
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "lab/tasks/T-567-evidence/excerpts"
RAW = "https://raw.githubusercontent.com/"
API = "https://api.github.com/repos/"
S = [
    ("omniparser-readme", RAW+"microsoft/OmniParser/master/README.md", None),
    ("av-client-dsh-readme", "docs/nexus/AGENT-VIEW-SPEC-0.2-DIGEST.md", None),
    ("av-client-fabric", "docs/nexus/AGENTVIEW-FABRIC-SPEC-R0.md", None),
    ("av-client-r3", "docs/nexus/AGENTVIEW-R3-OUTCOME-FIRST-SPEC.md", None),
    ("dsh-api", API+"deepseek-ai/deepseek-harness", None),
    ("dsh-master-head", API+"deepseek-ai/deepseek-harness/commits/master", None),
    ("dsh-computer-use-doc", RAW+"deepseek-ai/deepseek-harness/master/docs/user/guide/computer-use.md", None),
    ("dsh-computer-use-mcp-doc", RAW+"deepseek-ai/deepseek-harness/master/docs/user/guide/computer-use-mcp.md", None),
    ("dsh-win-cua-readme", RAW+"deepseek-ai/deepseek-harness/master/packages/computer-use/cua-windows/README.md", None),
    ("deepseek-ocr-arxiv", "https://arxiv.org/abs/2510.18234", None),
    ("deepseek-ocr-readme", RAW+"deepseek-ai/DeepSeek-OCR/main/README.md", None),
    ("omniparser-readme", RAW+"microsoft/OmniParser/master/README.md", None),
    ("omniparser-arxiv", "https://arxiv.org/abs/2408.00203", None),
    ("omniparser-v2-blog", "https://www.microsoft.com/en-us/research/articles/omniparser-v2-turning-any-llm-into-a-computer-use-agent/", None),
    ("omniparser-eval", RAW+"microsoft/OmniParser/master/docs/Evaluation.md", None),
    ("omniparser-omnitool", RAW+"microsoft/OmniParser/master/omnitool/readme.md", None),
    ("omniparser-server", RAW+"microsoft/OmniParser/master/omnitool/omniparserserver/omniparserserver.py", None),
    ("playwright-mcp-package-at-release", RAW+"microsoft/playwright-mcp/8725bb0ab6791d126c60561ba9c78b2782fe7779/package.json", None),
    ("playwright-mcp-commit", API+"microsoft/playwright-mcp/commits/main?per_page=1", None),
    ("playwright-mcp-readme", RAW+"microsoft/playwright-mcp/main/README.md", None),
    ("playwright-mcp-tree", API+"microsoft/playwright-mcp/git/trees/fac80d12cc1dccd8557d95b69f36e6076943cd6b?recursive=1", None),
    ("ufo2-readme", RAW+"microsoft/UFO/main/ufo/README.md", None),
    ("ufo2-arxiv", "https://arxiv.org/abs/2504.14603", None),
    ("ufo2-uv-lock", RAW+"microsoft/UFO/main/uv.lock", "icon title = \"", 10000),
    ("windows-mcp-readme", RAW+"CursorTouch/Windows-MCP/b4733e65edf49b401cb3dd507e6a8ef1daa4284d/README.md", None),
    ("windows-mcp-project", RAW+"CursorTouch/Windows-MCP/b4733e65edf49b401cb3dd507e6a8ef1daa4284d/pyproject.toml", None),
    ("windows-mcp-commit", API+"CursorTouch/Windows-MCP/commits/main?per_page=1", None),
    ("windows-use-readme", RAW+"CursorTouch/Windows-Use/main/README.md", None),
    ("appagent-readme", RAW+"mnotgod96/AppAgent/main/README.md", None),
    ("appagent-license", RAW+"mnotgod96/AppAgent/main/assets/license.txt", None),
    ("skillweaver-readme", RAW+"OSU-NLP-Group/SkillWeaver/main/README.md", None),
    ("osgenesis-readme", RAW+"OS-Copilot/OS-Genesis/main/README.md", None),
    ("osgenesis-api", API+"OS-Copilot/OS-Genesis", None),
    ("osgenesis-arxiv", "https://arxiv.org/abs/2412.19723", None),
    ("agentoccam-readme", RAW+"amazon-science/AgentOccam/main/README.md", None),
    ("agentoccam-license", RAW+"amazon-science/AgentOccam/main/LICENSE", None),
    ("agentoccam-arxiv", "https://arxiv.org/abs/2410.13825", None),
    ("hcu-readme", RAW+"microsoft/Hybrid-Computer-Use/main/README.md", None),
    ("hcu-code-readme", RAW+"microsoft/Hybrid-Computer-Use/main/docs/CODE.md", None),
    ("hcu-api", API+"microsoft/Hybrid-Computer-Use", None),
    ("hcu-arxiv", "https://arxiv.org/abs/2610.41432", None),
    ("dmi-readme", RAW+"dmi-interface/DMI/main/README.md", None),
    ("dmi-api", API+"dmi-interface/DMI", None),
    ("dmi-arxiv", "https://arxiv.org/abs/2510.04607", None),
    ("stateact-arxiv", "https://arxiv.org/abs/2607.22798", None),
    ("osworld-arxiv", "https://arxiv.org/abs/2404.07972", None),
    ("osworld-readme", RAW+"xlang-ai/OSWorld/main/README.md", None),
    ("osworld2-arxiv", "https://arxiv.org/abs/2606.29537", None),
    ("waa-readme", RAW+"microsoft/WindowsAgentArena/main/README.md", None),
    ("waa-arxiv", "https://arxiv.org/abs/2409.08264", None),
    ("waa-api", API+"microsoft/WindowsAgentArena", None),
    ("androidworld-readme", RAW+"google-research/android_world/main/README.md", None),
    ("androidworld-arxiv", "https://arxiv.org/abs/2405.14573", None),
    ("webarena-readme", RAW+"web-arena-x/webarena/main/README.md", None),
    ("webarena-arxiv", "https://arxiv.org/abs/2307.13854", None),
    ("screenspot-pro-arxiv", "https://arxiv.org/abs/2504.07981", None),
    ("screenspot-arxiv", "https://arxiv.org/abs/2408.08152", None),
    ("llmlingua-arxiv", "https://arxiv.org/abs/2310.05736", None),
    ("llmlingua-readme", RAW+"microsoft/LLMLingua/main/README.md", None),
    ("osworld-api", API+"xlang-ai/OSWorld", None),
    ("androidworld-api", API+"google-research/android_world", None),
    ("osworld-arxiv", "https://arxiv.org/abs/2404.07972", None),
    ("dsh-cua-mcp-package", RAW+"deepseek-ai/deepseek-harness/master/packages/computer-use/cua-mcp/package.json", None),
    ("dsh-license", RAW+"deepseek-ai/deepseek-harness/master/LICENSE", None),
    ("hcu-license", RAW+"microsoft/Hybrid-Computer-Use/main/LICENSE", None),
    ("ufo-license", RAW+"microsoft/UFO/main/LICENSE", None),
    ("skillweaver-license", RAW+"OSU-NLP-Group/SkillWeaver/main/LICENSE", None),
    ("omniparser-license", RAW+"microsoft/OmniParser/master/LICENSE", None),
    ("playwright-mcp-license", RAW+"microsoft/playwright-mcp/8725bb0ab6791d126c60561ba9c78b2782fe7779/LICENSE", None),
    ("deepseek-ocr-license", RAW+"deepseek-ai/DeepSeek-OCR/main/LICENSE", None),
    ("llmlingua-license", RAW+"microsoft/LLMLingua/main/LICENSE", None),
    ("mcp-claude-docs", "https://code.claude.com/docs/en/mcp", "tool reference|references|ref=", 20000),
    ("devspace-dsh-api-noauth", "https://api.github.com/repos/deepseek-ai/deepseek-harness/contents?ref=9e7a0955611d0ce6ad198b8b750cbb90ee1d120b", None),
]
OUT.mkdir(parents=True, exist_ok=True)
manifest=[]
for item in S:
    name,url,match,*limit=item
    def cache_record(extra=None):
        if OUT.joinpath(name+".txt").exists():
            blob=OUT.joinpath(name+".txt").read_bytes()
            old=next((x for x in json.loads((ROOT/"lab/tasks/T-567-evidence/sources.json").read_text(encoding="utf-8")) if x["id"]==name),None)
            if (old and (old.get("status")==200 or (old.get("status")==207 and extra and extra.get("status")==200)) and old.get("saved_excerpt_sha256")==hashlib.sha256(blob).hexdigest()):
                record=dict(old)
                if extra: record.update(extra)
                manifest.append(record); print(name,"cached same digest",len(blob),flush=True); return True
        return False
    if name.startswith("av-client"):
        cache_record({"date":None,"status":"SNAPSHOT-UNPINNED","file":"docs/nexus/"+name.split("-client-")[1] if False else url,"saved_byte_length":len((ROOT/url).read_bytes()),"raw_sha256":hashlib.sha256((ROOT/url).read_bytes()).hexdigest(),"saved_excerpt_sha256":hashlib.sha256((ROOT/url).read_bytes()).hexdigest(),"transformed":False}); continue
    try:
        req=Request(url,headers={"User-Agent":"T-567-read-only-source-check", "Accept":"application/vnd.github+json" if "api.github.com" in url else "*/*"})
        with urlopen(req, timeout=14) as r:
            status=r.status; data=r.read(); ctype=r.headers.get("Content-Type")
        if match:
            text=data.decode("utf-8",errors="replace")
            matched=[]
            for line in text.splitlines():
                if line.lower().startswith(match) or "references appear in /mcp" in line.lower() or "claude for desktop" in line.lower() and ("tool reference" in line.lower() or "-mcp" in line.lower()):
                    matched.extend(line[max(0,i-60):i+350] for i in [0] if False)
                    matched.append(line[:500])
            if limit:
                matched=matched[:int(limit[0])]
            data=("\n".join(matched)+"\n").encode("utf-8")
        if cache_record({"url":url,"date":"2026-12-20","status":status}): continue
        stem=OUT/(name+".txt"); stem.write_bytes(data)
        row={"id":name,"url":url,"date":"2026-12-20","status":status,"content_type":ctype,"file":str(stem.relative_to(ROOT)).replace("\\","/"),"saved_byte_length":len(data),"raw_sha256":hashlib.sha256(data).hexdigest(),"transformed":bool(match),"saved_excerpt_sha256":hashlib.sha256(stem.read_bytes()).hexdigest()}
        manifest.append(row); print(name,status,len(data),flush=True)
    except Exception as e:
        manifest.append({"id":name,"url":url,"date":"2026-12-20","error":repr(e)}); print(name,"ERROR",repr(e)[:140],flush=True)
(ROOT/"lab/tasks/T-567-evidence/sources.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print("done",sum("status" in x for x in manifest),len(manifest))
