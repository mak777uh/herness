"""Регистрирует tests/test_t428_ww.py в tests/test-manifest.json (идемпотентно)."""
import json
from pathlib import Path
p = Path(r"C:\111\herness\tests\test-manifest.json")
raw = p.read_text(encoding="utf-8")
m = json.loads(raw)
entry_id = "test_t428_ww.py"
if not any(e["id"] == entry_id for e in m["python"]):
    entry = {"id": entry_id, "path": "tests/test_t428_ww.py", "runner": "custom-main", "minimum_checks": 42}
    # append after last python entry
    m["python"].append(entry)
    # Сохраняем однопробельную indent-схему файла (indent=1), как в исходнике.
    text = json.dumps(m, ensure_ascii=False, indent=1)
    if not text.endswith("\n"):
        text += "\n"
    p.write_text(text, encoding="utf-8")
    print("registered", entry_id)
else:
    print("already registered", entry_id)
print("python suites:", len(m["python"]))
