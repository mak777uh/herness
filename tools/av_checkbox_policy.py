"""T-655 pure stdlib test-local OCR postprocessing and checkbox state. Check graphics ≠ universally T/F; unknown is expected.
State threshold solely luminance of known ink-capture region calibrated from this fixture. Does no GUI/OCR/capture IO.
"""
from __future__ import annotations
import math,re
LABEL='Auto-export';LEAD_TOKENS=frozenset({'t','f','it','true','false'})
# Measured full-frame coordinates in own 400x140 Tk fixture captured with PrintWindow. Checkmark belongs right of initial18px ROI.
STATE_INDICATOR_BOX=(28,38,33,45)  # x0,y0,x1,y1; all safely inside actual checked ink area not glyph border


def normalize(text):
 """Whitespace collapse only, not Unicode quote folding or typo repair."""
 return ' '.join(str(text).replace('\r',' ').replace('\n',' ').replace('\t',' ').split())


def strip_leading_glyph(text,expected=LABEL):
 m=normalize(text);parts=m.split()
 if parts and parts[0].lower() in LEAD_TOKENS:return ' '.join(parts[1:])
 return m


def suffix_match(text,expected=LABEL):
 return bool(expected) and normalize(strip_leading_glyph(text,expected)).lower()==normalize(expected).lower()


def literal_match(text,expected=LABEL):
 return bool(expected) and normalize(text).lower()==normalize(expected).lower()


def state_from_ink_count(samples):
 """Calibrated own off-white Tk checkbox with dark ink only; observed0 dark = empty,>=8 = checked. Require full calibrated area.
 Mean-luma threshold rejected on ON151. No general theme/color claim. Partial samples cannot be 'OFF' because unseen dark pixels might exist.
 """
 if not samples or type(samples) in (str,bytes) or not 10<=len(samples)<=100 or any(type(y) is not int or not 0<=y<=255 for y in samples):return 'UNKNOWN'
 dark=[y for y in samples if y<128]
 if not dark:return 'OFF'
 if len(dark)>=8:return 'ON'
 # 1..7 dark px: the measured ON signature is anti-aliased check ink — varied tones incl. mid
 # values (0<y<128). A uniform pure-black partial may be an artifact/occlusion, not confirmed ink.
 if len(set(dark))>1 and any(0<y<128 for y in dark):return 'ON'
 return 'UNKNOWN'


def state_from_indicator_image(img,box=STATE_INDICATOR_BOX):
 """PIL image must be own captured source; calibrate center region inside empty/checked glyph. Not arbitrary UI detection."""
 import numpy as np
 l=np.asarray(img.convert('L'),dtype=np.int16)
 if l.ndim!=2 or l.size<100 or l.shape[0]>600 or l.shape[1]>800:raise ValueError('unexpected region shape for authorized Checkbutton')
 lx,ty,rx,by=box
 if not (0<=lx<rx<=l.shape[1] and 0<=ty<by<=l.shape[0]):raise ValueError('indicator box outside image')
 return state_from_ink_count(l[ty:by,lx:rx].ravel().tolist())


def state_tokens(text):
 """Advisory OCR state token for comparison only; indicators can render check, X, filled square etc. Never safety authority."""
 parts=normalize(text).split()
 if not parts:return 'UNKNOWN'
 to=parts[0].lower();return 'OFF' if to in ('t','f','it') else 'UNKNOWN'
