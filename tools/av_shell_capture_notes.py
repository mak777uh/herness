"""Read-only check of own T-614 captured files and raw OCR failure evidence. No GUI/action calls."""
from __future__ import annotations
import json,hashlib,sys
from pathlib import Path
E=Path(__file__).resolve().parents[1]/'lab/tasks/T-614-evidence/live4'

def records():return [json.loads(s) for s in (E/'events.jsonl').read_text(encoding='utf-8').splitlines()]
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda:stream.read(1048576),b''):h.update(chunk)
    return h.hexdigest()
def summary():
    d=json.loads((E/'summary.json').read_text(encoding='utf-8'));assert d['native_sha256']=='babb405f4366b480d02cd8ff2bac8d497170f6c1711ce6f3d5d8bf0fb7fa6ed9';assert d['eng_sha256']=='7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2';return d
