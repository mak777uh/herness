"""Check whether temporary env has full transformers distribution before inference; no network."""
from pathlib import Path
import json,time
r=Path(r'C:\111\herness\lab\tasks\T-626-evidence')
print('transformers ready:',(r/'tmp-env/Lib/site-packages/transformers/__init__.py').is_file());print('model snapshot:',[(p.name,p.stat().st_size) for p in (r/'model-snapshot').iterdir() if p.is_file()])
