"""T-633 bounded own-window attention experiment: comparisons use actual authorized own frames in RAM only.
No full screen or foreign window images are saved by this module; exact text samples are solely from own controlled glyphs.
Pure policy functions are importable offline; live capture belongs to av_attention_live.py.
"""
from __future__ import annotations
import math,statistics,time

SCREEN=(1920,1080);TARGET=(0,0,704,256);TICK=(0,0,704,256)
# Whole 32px cells for this fixture. TARGET is aligned; clock tick region has larger footprint for its larger own label.
TARGET_TILES={(x,y) for y in range(TARGET[1],TARGET[3],32) for x in range(TARGET[0],TARGET[2],32)}
TIME_TILES={(x,y) for y in range(TICK[1],TICK[3],32) for x in range(TICK[0],TICK[2],32)}

def changed_tiles(previous,current,shape=SCREEN,tile=32):
    """Actual RGB numpy arrays; if arrays unavailable pure stdlib rectangular test path. RGB delta once globally and shared; no sampling/scaling."""
    if previous is None or current is None:return []
    import numpy as np
    if not isinstance(previous,np.ndarray) or not isinstance(current,np.ndarray) or previous.dtype!=np.uint8 or current.dtype!=np.uint8 or previous.ndim!=3 or current.ndim!=3 or previous.shape!=current.shape or previous.ndim!=3 or previous.shape[2]!=3 or tuple(previous.shape[:2])!=tuple(shape):
        raise ValueError('matching RGB uint8 arrays and known desktop bounds required')
    if not isinstance(tile,int) or tile<1:raise ValueError('tile positive integer required')
    out=[];h,w=shape
    for y in range(0,h,tile):
        for x in range(0,w,tile):
            if not np.array_equal(previous[y:y+tile,x:x+tile],current[y:y+tile,x:x+tile]):out.append((x,y))
    return out

def box_of(tiles,tile=32,shape=SCREEN):
    if not tiles:return None
    w,h=shape
    if not all(isinstance(a,int) and isinstance(b,int) and not isinstance(a,bool) and not isinstance(b,bool) and a>=0 and b>=0 and a%tile==0 and b%tile==0 and a<w and b<h for a,b in tiles):raise ValueError('tiles must be in-bounds aligned integer cell origins')
    return [min(x for x,y in tiles),min(y for x,y in tiles),min(w,max(x for x,y in tiles)+tile),min(h,max(y for x,y in tiles)+tile)]

def _ordered_cover(box):
    """Return in-bounds rectangle; min/max cover returned from tiles is valid, uniform lattice spacing is not a claim about full content."""
    if box is None:return None
    l,t,r,b=box
    if len(box)!=4 or not all(isinstance(q,int) and not isinstance(q,bool) for q in box) or not(0<=l<r<=SCREEN[0] and 0<=t<b<=SCREEN[1]):raise ValueError('invalid static rectangle')
    return (l,t,r,b)

def inside(cell,region):
    x,y=cell;l,t,r,b=region;return x>=l and y>=t and x+32<=r and y+32<=b

def overlaps(cell,region):
    x,y=cell;l,t,r,b=region;return x<r and x+32>l and y<b and y+32>t

def policy_A(tiles):
    """Global diff, no ownership filter. Propose every changed cell ROI; batching means 1 invocation if any motion."""
    return sorted(tiles)

def policy_B(tiles,target=TARGET):
    """Clipped fixed application ROI: validate aligned lattice, ignore irrelevant cells, batch within clipped own area."""
    target=_ordered_cover(target)
    if not all(isinstance(cell,tuple) and len(cell)==2 and all(isinstance(v,int) and not isinstance(v,bool) and v>=0 and v%32==0 for v in cell) for cell in tiles):raise ValueError('B requires nonnegative aligned integer tile origins')
    return [cell for cell in sorted(set(tiles)) if inside(cell,target)]

def policy_C(tiles,target=TARGET,tick=TICK,known_fallback=None):
    """Coarse classify each candidate via static masks from authorized tracked regions. No invented recognition.
    Target labels target; background tick known mask is rejected. Unknown motion (including target overlapping background) routes to guarded
    known_fallback only if its area was registered authorized. None means unknown ignored, not falsely called background. No OCR on background.
    """
    target=_ordered_cover(target);tick=_ordered_cover(tick);known_fallback=_ordered_cover(known_fallback);out={'target':[],'background':[],'unknown':[],'expanded':[]};seen=set()
    for cell in sorted(set(tiles)):
        if not(0<=cell[0]<SCREEN[0] and 0<=cell[1]<SCREEN[1]):raise ValueError('tile origin outside screen')
        labels=[]
        if overlaps(cell,target):labels.append('target')
        if overlaps(cell,tick):labels.append('background');out['expanded'].append(cell)
        if known_fallback is not None and overlaps(cell,known_fallback):labels.append('target')
        if not labels:labels=['unknown']
        # Overlap unresolved: a cell containing both authorized target and background is NOT proven background-only.
        if 'background' in labels and 'target' in labels:out['unknown'].append(cell)
        elif labels==['background']:out['background'].append(cell)
        elif labels==['target']:out['target'].append(cell)
        else:out['unknown'].append(cell)
    return out


def latency(values):
    if not values:return {'n':0,'p50_ms':None,'p95_ms':None,'max_ms':None}
    v=sorted(values);return {'n':len(v),'p50_ms':v[(len(v)-1)//2],'p95_ms':v[math.ceil(.95*len(v))-1],'max_ms':v[-1]}

def clipped_roi_png_rect(box,region):
    """Mask region for authorized pixels cropped for OCR or diagnostic evidence (pad down for fractional row/col; never serialize screen)."""
    if box is None:return None
    box=_ordered_cover(box);region=_ordered_cover(region);l,t,r,b=max(box[0],region[0]),max(box[1],region[1]),min(box[2],region[2]),min(box[3],region[3]);return [l,t,r,b] if r>l and b>t else None

def normalize_text(s):return ' '.join(s.split())

def numeric_only(image):
    """Diagnostic, only generated own test pattern allowed. No general desktop image is allowed to call this."""
    import numpy as np
    im=np.asarray(image,dtype=np.float32);return (float(im.mean()),float(im.std()),int(np.sum(im[...,0]>im[...,2]+25)),int(np.sum(im[...,2]>im[...,0]+25)))


def _vocab_key(s):
    """T-643: canonical key for vocabulary matching — whitespace-collapsed, case-folded (lower), trailing punctuation stripped on BOTH sides."""
    return normalize_text(str(s if s is not None else '')).casefold().strip('.,:;!?|')


def target_score(s,own_allowed_vocab):
    """Score only own expected vocabulary; never claim perfect arbitrary text; count exact normalized positive matches; partial returned raw for review.

    T-643: normalization applied to both the recognised text and every vocabulary entry
    (whitespace collapse + case-fold + trailing punctuation strip), so entries like
    'Export saved.' and 'Waiting for export...' match after OCR strips punctuation/case.
    """
    s=normalize_text(s);ok=_vocab_key(s) in {_vocab_key(v) for v in (own_allowed_vocab or ())};return {'raw':s,'vocabulary_match':ok}
