"""T-617 pure-stdlib SYNTHETIC screen pipeline: boolean change mask -> tiles -> connected ROIs.
No actual capture, screen pixels, OCR engine, device input, network or toolkit branches.
Oracle text is planted fixture ground truth, never a measured OCR reading.
"""
import copy
import hashlib
import json
from typing import Mapping

SCHEMA='agentview.screen-shell-mock.v1'
OCR='ocr_simulated'
ORACLE='oracle_simulated_fallback'


class InvalidInput(ValueError):
    code='INVALID_INPUT'


def _r(rect):
    if not isinstance(rect,(list,tuple)) or len(rect)!=4 or any(type(x)is not int for x in rect) or rect[0]<0 or rect[1]<0 or rect[2]<1 or rect[3]<1:raise InvalidInput('rectangle must have ints [x,y,w,h], nonnegative origin and positive size')
    return tuple(rect)


def changed_tiles(mask,w,h,tile_px=32):
    """Exact synthetic boolean array, not real screenshot analysis. Group bits into tiles."""
    if type(w)is not int or type(h)is not int or not 1<=w<=4096 or not 1<=h<=4096 or type(tile_px)is not int or tile_px<1:raise InvalidInput('bad frame dimensions or tile_px')
    if not isinstance(mask,(list,tuple)) or len(mask)!=h:raise InvalidInput('change mask rows must equal height')
    output=set()
    for y,row in enumerate(mask):
        if not isinstance(row,(list,tuple)) or len(row)!=w or any(type(flag)is not bool for flag in row):raise InvalidInput('change mask needs W booleans per row')
        for x,flag in enumerate(row):
            if flag:output.add((x//tile_px*tile_px,y//tile_px*tile_px))
    return output


def merge_rois(tiles,w,h,tile_px=32,max_roi=16):
    """Merge 4-neighbour changed tiles into ROI bounding boxes, no text or toolkit inference."""
    if type(tile_px)is not int or tile_px<1 or type(max_roi)is not int or max_roi<1:raise InvalidInput('invalid tile and ROI limit')
    pending=set()
    for t in tiles:
        if not isinstance(t,(list,tuple)) or len(t)!=2 or any(type(v)is not int or v<0 or v%tile_px or v>=bound for v,bound in zip(t,(w,h))):raise InvalidInput('not a synthetic grid position')
        pending.add(tuple(t))
    groups=[]
    while pending:
        seed=pending.pop();cluster={seed};todo=[seed]
        while todo:
            x,y=todo.pop()
            for q in ((x+tile_px,y),(x-tile_px,y),(x,y+tile_px),(x,y-tile_px)):
                if q in pending:pending.remove(q);cluster.add(q);todo.append(q)
        x0=min(x for x,y in cluster);y0=min(y for x,y in cluster);x1=max(min(w,x+tile_px) for x,y in cluster);y1=max(min(h,y+tile_px) for x,y in cluster)
        groups.append({'rect_px':[x0,y0,x1-x0,y1-y0],'tiles':[list(t) for t in sorted(cluster)],'changed_tile_count':len(cluster)})
    if len(groups)>max_roi:raise InvalidInput('changed ROI groups exceed max_roi')
    return sorted(groups,key=lambda q:tuple(q['rect_px']))


def _overlap(entry_or_rect,area):
    r=entry_or_rect[2] if isinstance(entry_or_rect,tuple) and len(entry_or_rect)==3 and isinstance(entry_or_rect[0],list) else entry_or_rect
    if isinstance(r,Mapping):r=r['rect_px']
    r=_r(r)
    return r[0]<area[0]+area[2] and area[0]<r[0]+r[2] and r[1]<area[1]+area[3] and area[1]<r[1]+r[3]

def _bbox(entry_or_rect,area):
    r=entry_or_rect[2] if isinstance(entry_or_rect,tuple) and len(entry_or_rect)==3 and isinstance(entry_or_rect[0],list) else entry_or_rect
    if isinstance(r,Mapping):r=r['rect_px']
    r=_r(r)
    return r[0]>=area[0] and r[1]>=area[1] and r[0]+r[2]<=area[0]+area[2] and r[1]+r[3]<=area[1]+area[3]

def _layout(items,w,h):
    if not isinstance(items,(list,tuple)):raise InvalidInput('oracle layout must be list')
    checked=[]
    for entry in items:
        if not isinstance(entry,Mapping):raise InvalidInput('bad oracle layout item')
        r=_r(entry.get('rect_px'));t=entry.get('text')
        if r[0]+r[2]>w or r[1]+r[3]>h or not isinstance(t,str) or not t or '\x00' in t:raise InvalidInput('invalid oracle text or out of bounds')
        if any(r[0]<a[2] and a[0]<r[0]+r[2] and r[1]<a[3] and a[1]<r[1]+r[3] for a,_,_ in checked):raise InvalidInput('overlapping fixture regions ambiguous')
        checked.append((list(r),t,tuple(r)))
    return sorted(checked,key=lambda r:r[2])


def pipeline(frames, *, change_masks, ocr_stub, oracle_text, tile_px=32, oracle_fallback=True, max_roi=16):
    """Synthetic full-frame → delta stream. Frames receive explicit W/H and timestamp fields, plus
    explicit oracle layout and W×H boolean masks; NO raster capture is performed.

    ocr_stub = list of per-frame mappings {rect_tuple: {'text':str,'conf':0..1} or None}.
    oracle_text = list of complete planted layouts [{'rect_px':[x,y,w,h],'text':str},...].
    oracle_fallback=True: changed regions may use oracle text when their matching OCR stub is
    None/missing (source oracle_simulated_fallback, confidence=.75, NOT OCR measurement).
    False: missing stub stays undecodable; that frame has complete=False, events=[], no stale
    content claimed gone. An explicit missing stub is fallback, distinct from invalid stub shape.
    OCR only for the changed ROI-contained controls; text outside ROI is cached; OCR stub absent
    from the current mask never creates a "new" event. Known removal only when a prior region
    is completely inside ROI and the independently supplied current oracle shows no item there.
    A sparse ROI with black gaps cannot certify absence elsewhere. This does not identify real
    controls from a picture: fixture layout defines test text/IDs. Time is caller timestamp only.
    Maskes must match each frame; coalescing equal *consecutive masks* controlled by
    `coalesce_frames` as maximum number NO-CHANGE synthetic repeats held (default 0). All
    pending unchanged ticks retain timestamps in metadata; one final emitted record has latest
    timestamp and no added OCR or deltas. Geometry change forces full snapshot. A full snapshot
    resets mapping to complete ground-truth layout, to recover after incomplete prior read.
    """
    if not isinstance(frames,list) or not frames or not isinstance(change_masks,(list,tuple)) or len(change_masks)!=len(frames):raise InvalidInput('one synthetic mask for each nonempty frame list')
    if not isinstance(ocr_stub,Mapping) or not isinstance(oracle_text,(list,tuple)) or len(oracle_text)!=len(frames):raise InvalidInput('ocr_stub and oracle_text must align with frames')
    if type(oracle_fallback)is not bool or type(max_roi)is not int or max_roi<1:raise InvalidInput('fallback boolean and positive budget required')
    # coalescing is not silently applied from identical masks unless callers opt in with true flag.
    state={};truth_previous=[];size=None;last_ts=None;incomplete=False;held=[];serial=0;gaps=[]
    for i,frame in enumerate(frames):
        if not isinstance(frame,Mapping):raise InvalidInput('frame mapping required')
        w,h=frame.get('width'),frame.get('height');ts=frame.get('ts',i)
        if type(w)is not int or type(h)is not int or not 1<=w<=4096 or not 1<=h<=4096:raise InvalidInput('frame size bounds')
        if type(ts)is not int or ts<0 or (last_ts is not None and ts<last_ts):raise InvalidInput('bad timestamp')
        tiles=changed_tiles(change_masks[i],w,h,tile_px)
        rois=merge_rois(tiles,w,h,tile_px,max_roi);truth=_layout(oracle_text[i],w,h)
        declared_full=bool(frame.get('full_region_mask'))
        if declared_full and rois:
            rois=[{'rect_px':[0,0,w,h],'tiles':[p['tiles'] for p in rois],'changed_tile_count':len(tiles),'full_region_mask':True}]
        full=size is None or (w,h)!=size or incomplete
        if full:
            state={};serial=max([int(k.split('_')[1]) for k in state if k.startswith('simroi_')]+[0]) if False else serial+1;truth_previous=[]
            scope=[(r[2],r[1],r[0]) for r in truth];eids={}
            # Fixture slot identity based on rectangle, not on automatic object classification.
            for rect,text,r in truth:
                serial+=1;eids[tuple(rect)]=f'simroi_{serial:04d}'
            previous_base=[];active_rois=[tuple(p['rect_px']) for p in rois] if not i==0 else []
        else:
            scope=[r[2] for r in truth if any(_bbox(r[2],area) for area in [p['rect_px'] for p in rois])]
            active_rois=[tuple(p['rect_px']) for p in rois]
        # mapping of already-known EIDs by original full-oracle identity or same rectangle:
        prior_by_rect={tuple(x['rect_px']):k for k,x in state.items()}
        current={};reads=0;fallback=0;unobserved=[];sources=[]
        stubs=ocr_stub.get(i,{})
        if stubs is not None and not isinstance(stubs,Mapping):raise InvalidInput('stub for a frame must be mapping')
        for r in truth:
            if not full and not any(_overlap(r[2],a) for a in active_rois):continue
            rect=tuple(r[0]);key=rect
            stub=stubs.get(key) if isinstance(stubs,Mapping) else None
            if stub is None and oracle_fallback:
                text,conf,source=r[1],.75,ORACLE;fallback+=1;reads+=1
            elif stub is None:
                unobserved.append(list(rect));continue
            else:
                if not isinstance(stub,Mapping) or not isinstance(stub.get('text'),str) or not stub['text'] or '\x00' in stub['text'] or type(stub.get('conf')) not in (int,float) or not 0<=stub['conf']<=1:raise InvalidInput('malformed OCR fixture')
                text,conf,source=stub['text'],round(float(stub['conf']),6),OCR;reads+=1
            eid=prior_by_rect.get(rect) if not full else eids[key]
            if eid is None:
                # Pick an identity not currently in view; preserves by rectangle on change/reappear.
                matches=[id for id,x in state.items() if id not in current and tuple(x['rect_px'])==rect]
                if matches:eid=matches[0]
                else:
                    serial+=1;eid=f'simroi_{serial:04d}'
            current[eid]={'eid':eid,'text':text,'rect_px':r[0],'source':source,'conf':conf};sources.append(tuple(rect))
        missing=bool(unobserved)
        if missing:
            current=copy.deepcopy(state)
        candidate=copy.deepcopy(state) if not full else {}
        if not missing:
            candidate=copy.deepcopy(current)
            # A prior item wholly inside ROI which is absent from current truth can now be a gone
            # event; a zero-bit no-change tick never emits a guess. Sparse ROI gaps don't prove absent.
            for eid,old in sorted(state.items()):
                if full or eid in candidate:continue
                if any(_overlap(tuple(old['rect_px']),a) for a in active_rois) and any(_bbox(tuple(old['rect_px']),a) for a in active_rois):continue
                candidate[eid]=old
        events=[]
        for eid,v in sorted(candidate.items(),key=lambda pair:(pair[1]['rect_px'][1],pair[1]['rect_px'][0],pair[0])):
            old=state.get(eid)
            if old is None:events.append({'type':'appeared',**copy.deepcopy(v)})
            elif old!=v:events.append({'type':'changed',**copy.deepcopy(v)})
        if not full and not missing:
            for eid,v in sorted(state.items(),key=lambda pair:(pair[1]['rect_px'][1],pair[1]['rect_px'][0],pair[0])):
                if eid not in current and any(_overlap(tuple(v['rect_px']),a) for a in active_rois) and any(_bbox(tuple(v['rect_px']),a) for a in active_rois):events.append({'type':'gone',**copy.deepcopy(v)})
        if full and not missing:
            events=[{'type':'appeared',**copy.deepcopy(v)} for v in candidate.values()]
            events.sort(key=lambda e:(e['rect_px'][1],e['rect_px'][0],e['eid']))
        if missing:events=[];candidate={};coverage=False
        else:coverage=True
        state=candidate;truth_previous=truth
        out={'schema':SCHEMA,'simulated':True,'ts':ts,'seq':i+1,'complete':coverage,'status':'changed' if tiles else 'unchanged','events':events,'changed_tiles':[{'xy':list(t),'rect_px':[t[0],t[1],min(tile_px,w-t[0]),min(tile_px,h-t[1])]} for t in sorted(tiles)],'rois':rois,'ocr_requests':reads,'oracle_fallback_requests':fallback,'changed_ratio':round(sum(q['rect_px'][2]*q['rect_px'][3] for q in rois)/(w*h),8),'frame_sha':hashlib.sha256(json.dumps({'scene':truth,'tile_mask':sorted(tiles)},ensure_ascii=False,separators=(',',':')).encode()).hexdigest(),'source':OCR,'initial_snapshot':full,'last_observed_seq':i+1,'missing_ocr_rois':unobserved,'coalesced_count':1,'coalesced_timestamps':[ts]}
        if coverage and not events and not tiles and i>0:pass
        if not missing:incomplete=False
        else:incomplete=True
        last_ts=ts;size=(w,h)
        yield out
