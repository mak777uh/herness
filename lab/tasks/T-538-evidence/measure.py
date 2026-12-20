"""T-538: measure pixels rendered by the real offscreen composer, not just tokens.

Usage: python -B measure.py IMAGE [IMAGE ...]
The composer region is at 1.25 CSS scale: x=520..760, y=716..760.
The glyph ink is the embedded non-background region; border pixels are excluded.
"""
from collections import Counter
from pathlib import Path
import json
import sys
from PIL import Image


def linear(v: int) -> float:
    s = v / 255.0
    return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4


def luminance(rgb):
    return sum(w * linear(v) for w, v in zip((0.2126, 0.7152, 0.0722), rgb))


def contrast(a, b):
    aa, bb = sorted((luminance(a), luminance(b)), reverse=True)
    return (aa + 0.05) / (bb + 0.05)


def measure(path: Path):
    image = Image.open(path).convert('RGB')
    width, height = image.size
    assert (width, height) == (1600, 900), (path, image.size)
    region = image.crop((520, 716, 760, 760))
    pixels = list(region.get_flattened_data()) if hasattr(region, 'get_flattened_data') else list(region.getdata())
    bg, n_bg = Counter(pixels).most_common(1)[0]
    assert bg == (21, 21, 23), (path, 'unexpected input background', bg)
    # Exclude the 1px antialias fringe: use interior glyph pixels brighter than BG.
    ink = [(x, y, p) for y in range(1, 43) for x in range(1, 239)
           if (p := region.getpixel((x, y))) != bg]
    assert ink, path
    peak = max((p for _, _, p in ink), key=luminance)
    return {
        'image': path.name, 'physical_size': [width, height],
        'css_size': [width / 1.25, height / 1.25], 'measurement_roi_xyxy': [521, 717, 759, 759],
        'bg': bg, 'bg_pixel_count_before_inset': n_bg, 'nonbackground_pixels': len(ink),
        'peak_rgb': peak, 'peak_pixel_count': sum(p == peak for _, _, p in ink),
        'wcag_ratio_to_bg_peak': contrast(peak, bg),
        'wcag_token_text3_on_bg': contrast((173, 178, 184), (21, 21, 23)),
        'format': 'rgb8 sRGB; WCAG 2.x luminance (threshold 0.03928), no font-weighted average used',
        'peak_locations_total_pixels': [region.getpixel((0, 0)), len(ink)],
    }


if __name__ == '__main__':
    for item in sys.argv[1:]:
        print(json.dumps(measure(Path(item)), ensure_ascii=False))
