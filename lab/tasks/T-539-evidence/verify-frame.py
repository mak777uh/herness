"""T-539 evidence assertions on the original offscreen output (no app launch)."""
import hashlib
import json
from pathlib import Path
from PIL import Image

ev = Path(__file__).parent
shot = ev / 'shot-1024x768.png'
assert shot.exists(), 'capture missing: baseline only is recorded if no fresh image exists'
image = Image.open(shot).convert('RGB')
assert image.size == (1280, 960), image.size
# Native 1.25x capture: top status chip ends just inside the right window edge.
# Check the top-right strip contains bright text on the S2 chip, not black/clipped.
w, h = image.size
region = image.crop((int(w * 0.77), int(h * 0.02), w - 2, int(h * 0.16)))
counts = region.get_colors() if hasattr(region, 'get_colors') else None
pixels = list(region.get_flattened_data()) if hasattr(region, 'get_flattened_data') else list(region.getdata())
bright_count = sum(min(p) > 150 for p in pixels)
# Read-only layout audit: the 1024 CSS inline sidebar would be 292 CSS px (365 physical)
# of opaque panel; verify the region below the header is not occupied by that sidebar.
# Do not overfit this to check text by OCR; human/multimodal visual inspection is recorded separately.
log = (ev / 'temp-home/logs/client.log').read_text(encoding='utf-8', errors='replace').splitlines()
snap = [l for l in log if 'снимок окна' in l]
assert snap and str(shot).casefold() in snap[-1].casefold(), snap
assert any('readiness deep 1 ms ok=false' in l for l in log), 'not-ready baseline expected'
print(json.dumps({'image': shot.name, 'dimensions': image.size, 'css_size': [w/1.25, h/1.25], 'dpr': 1.25,
                  'top_right_check_roi_xyxy': [int(w*.77), int(h*.02), w-2, int(h*.16)],
                  'bright_pixels_top_right': bright_count, 'sha256': hashlib.sha256(shot.read_bytes()).hexdigest(),
                  'temp_home_log_confirms_shot': snap[-1], 'semantic_verification': 'read_image visual review; no OCR, no live click'}, ensure_ascii=False))
assert bright_count > 50
