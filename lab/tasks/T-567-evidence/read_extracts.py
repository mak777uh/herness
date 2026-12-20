"""Print exact primary source lines/abstract context for manual claim checking. No code executed."""
import re, html
from pathlib import Path
root=Path(__file__).resolve().parent/'excerpts'
queries={
 'deepseek-ocr-arxiv': ['When the number', 'In production'],
 'deepseek-ocr-readme': ['512×512','640×640','1024×1024','1280×1280','2026/01/27','2025/10/20','DeepSeek-OCR2'],
 'omniparser-v2-blog': ['V2 takes this capability','In particular','60%','39.6','Published February','V2 is trained'],
 'dmi-arxiv': ['Submitted on','Abstract:', 'access, state, and observation','policy-mechanism'],
 'dmi-readme': ['prebuilt core English','OSWorld-Windows','falls back'],
 'hcu-readme': ['open-source Model Context','up to 64 actions','Before it sends any input'],
 'hcu-code-readme': ['MCP stdio CLI','Computer Use MCP','Python SDK','Published'],
 'ufo2-readme': ['Version .{0,4}v2.0.0','hybrid UIA + vision','hybrid control detection','Windows UIA, Win32','Windows', 'Native APIs'],
 'playwright-mcp-readme': ['structured accessibility snapshots','Deterministic tool application','Uses Playwright'],
 'windows-use-readme': ['UI Automation API','use_accessibility=True','supports task'],
 'devspace-dsh-api-noauth':[r'"path":"skills"', r'"path":"AGENTS.md"',r'"path":"packages"'],
}
for name,patterns in queries.items():
    data=(root/(name+'.txt')).read_text(encoding='utf-8',errors='replace')
    print('==',name)
    for pat in patterns:
        m=re.search(pat,data,re.I)
        if m:
            a=max(0,m.start()-120);b=min(len(data),m.end()+320)
            print(pat, ' :: ',html.unescape(data[a:b]).replace('\n',' ')[:480])
        else: print('no-hit',pat)
for name in ('stateact-arxiv','osworld2-arxiv','hcu-arxiv','screenspot-pro-arxiv','osworld-arxiv','waa-readme','androidworld-readme','webarena-readme','screenspot-arxiv','llmlingua-arxiv','llmlingua-readme','agentoccam-arxiv','agentoccam-readme','osgenesis-arxiv','appagent-readme','skillweaver-readme','dsh-api','dsh-master-head','playwright-mcp-package-at-release','windows-mcp-project','osgenesis-api'):
    data=(root/(name+'.txt')).read_text(encoding='utf-8',errors='replace')
    m=re.search(r'\"abstract\"\s*:\s*\"(.*?)\"', data) if name.endswith('-arxiv') else None
    print('==',name)
    if m:
        abstract=html.unescape(m.group(1).replace('\\n',' '))
        print(abstract[:230]); print(abstract[-235:]);
        for s in re.split(r'(?<=[.!?])\s+',abstract):
            if re.search(r'\b(108|116|369|812|1,581|18\.9|48\.1|20x|20×|60%|72\.37|80\.86|28 of|1\.1%|26\.9|54\.8|61\.6|390|participants|28 tasks|25/28)\b',s): print('N:',s[:430])
    else:
        for pat in (r'Version \*\*v2\.0\.0\*\*',r'v2 Blog|V2 .{0,60}faster',r'0\.0\.88|version',r'0\.9\.1',r'node.{0,30}20',r'"license"',r'"default_branch"|"description"|"pushed_at"|"created_at"',r'"sha":\s*"[0-9a-f]{40}"',r'1581|benchmark|hand-crafted|116|task|web',r'reverse task synthesis|step-wise|human supervision',r'0\.0\.88|1\.67',r'policy|accessibility|browser|screen'):
            matches=list(re.finditer(pat,data,re.I))
            for m in matches[:2]:print(pat, ' :: ', data[max(0,m.start()-40):m.end()+240].replace('\n',' ')[:350])
