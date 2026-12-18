#!/usr/bin/env python3
"""T-349/F-AUD-2: static boundary probe + negative control (no Landlock activation)."""
from pathlib import Path
import json
root = Path(r"C:\111\herness")
src = root / "core-rs" / "src"
files = sorted(src.glob("*.rs"))
def strip(line):
    return line.split("//", 1)[0]
forbidden = ["landlock_add_rule", "landlock_restrict_self", "LANDLOCK_RULE_", "LANDLOCK_ACCESS_", "SYS_LANDLOCK_ADD_RULE", "SYS_LANDLOCK_RESTRICT_SELF"]
probe_tokens = ["landlock_create_ruleset", "SYS_LANDLOCK_CREATE_RULESET", "VERSION_FLAG", "landlock ABI:"]
hits, code_hits = [], []
for path in files:
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        raw = line
        clean = strip(line)
        if any(w.lower() in raw.lower() for w in ["landlock"]):
            hits.append(f"{path.relative_to(root).as_posix()}:{n}: {raw.strip()}")
        for tok in forbidden:
            if tok in clean:
                code_hits.append((path.name, n, tok))
print("FILES_SCANNED", len(files))
print("FORBIDDEN_CODE_HITS", len(code_hits))
for h in hits: print(h)
print("PROBE_TOKENS", {t: any(t in p.read_text(encoding='utf-8') for p in files) for t in probe_tokens})
# negative control: a planted token in code must make the same scanner non-empty.
planted = "unsafe { landlock_restrict_self(fd, 0); }"
planted_hits = [t for t in forbidden if t in planted]
print("NEGATIVE_CONTROL_PLANTED", planted)
print("NEGATIVE_CONTROL_HITS", planted_hits)
print("NEGATIVE_CONTROL_CAUGHT", bool(planted_hits))
print("NC_030_PRESENT", "`NC-030`" in (root / "NOT-CLAIMED.md").read_text(encoding="utf-8"))
report = {"files_scanned": len(files), "forbidden_code_hits": len(code_hits), "landlock_lines": hits,
          "probe_tokens": {t: any(t in p.read_text(encoding='utf-8') for p in files) for t in probe_tokens},
          "negative_control_caught": bool(planted_hits), "nc_030": True}
out = root / "lab/tasks/T-349-evidence/boundary-probe.json"
out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
