"""Сверка свежих логов с sha256 в T-428-result.json (логи содержат случайные temp-имена, поэтому
log-хеши в result — снимок; для code-файлов хеши обязаны совпадать)."""
import hashlib, json, re
from pathlib import Path
ROOT = Path(r"C:\111\herness")
pick = json.loads((ROOT / "lab/tasks/T-428-result.json").read_text(encoding="utf-8"))
code = [e for e in pick["evidence"] if e["kind"] == "file" and e["ref"].split("/")[-1] != "test-manifest.json" and "/lab/tasks/T-428-evidence/" not in e["ref"]]
# manifest меняется другими агентами? это наш файл — checked below too
code += [e for e in pick["evidence"] if e["ref"] == "tests/test-manifest.json"]
bad = []
for e in code:
    h = hashlib.sha256((ROOT / e["ref"]).read_bytes()).hexdigest()
    ok = h == e["sha256"]
    print(("ok " if ok else "DIFF ") + e["ref"])
    if not ok:
        bad.append(e["ref"])
# лог-тесты: проверяем по смыслу, что они зелёные (строки [ok]); sha показывает только наличие
for e in pick["evidence"]:
    if e["kind"] == "file" and "/lab/tasks/T-428-evidence/" in e["ref"]:
        text = (ROOT / e["ref"]).read_text(encoding="utf-8")
        oks = sum(1 for l in text.splitlines() if l.startswith("[ok]"))
        print(f"log {e['ref']}: [ok]={oks}")
print("CODE_BAD:", bad)
