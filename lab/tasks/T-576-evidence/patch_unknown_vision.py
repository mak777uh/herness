from pathlib import Path
p=Path(__file__).resolve().parents[3]/'tools/av_token_cost.py'
s=p.read_text(encoding='utf-8')
def r(a,b):
    global s
    assert s.count(a)==1,(a[:80],s.count(a));s=s.replace(a,b)
q='''    vision_full = vision_cost(n, full_frame, vision)
    assert vision_full is not None
    a0 = Episode(n=n, first=vision_full, each=vision_full, overhead=overhead, tool_calls=tool_calls, retries=retries, resync_count=resync_count, resync_each=n * (t_full if vision is None else vision) if resync_count and vision is not None else None)
    a1_full = Episode(n=n, first=t_view + t_full, each=t_delta + t_full, overhead=overhead, tool_calls=tool_calls, retries=retries, resync_count=resync_count, resync_each=n * t_full if resync_count else None)
    # Only allow a named sensitivity mode with direct base text tokens when resync is unset.
    try:
        a0t = a0.tpd()
    except ValueError:
        a0t = None
    try:
        a1t = a1_full.tpd()
    except ValueError:
        a1t = None
    return {"N": n, "A0_vision_per_frame_estimate": vision, "A0_total_estimate": vision_full if vision is not None else None, "A0_average_per_decision_estimate": a0t, "A1_full_a0_text_only_total": a1_full.view_tokens, "A1_full_a0_text_only_tpd": a1t, "A1_L1_plus_delta_no_frame_raw_total": n * t_view + max(n - 1, 0) * t_delta, "A1_L1_plus_delta_no_frame_tpd": t_view + max(n - 1, 0) * t_delta / n, "inputs_unmeasured": True}'''
z='''    assert type(full_frame) is int and full_frame >= 0
    assert type(t_full) is int and t_full >= 0
    if type(t_delta) is not int or t_delta < 0 or type(t_view) is not int or t_view < 0:
        raise ValueError("text token assumptions must be non-negative integers")
    a0t = a1t = a0_total = None
    r0 = r1 = "UNKNOWN"
    if vision is not None and not (resync_count and resync_each is None):
        # Whole-vision branch is a hypothetical frame+text workload, NOT a rendering model of our snapshot.
        per_frame = tc_vision = (vision if vision is not None and type(vision) is int and vision >= 0 else None)
        if vision is not None and (type(vision) is not int or vision < 0):
            raise ValueError("vision estimate must be non-negative integer")
        if vision is not None:
            visible = per_frame + full_frame
            a0_total = n * visible + overhead + tool_calls + retries + resync_count * n * per_frame
            a0t = a0_total / n
            r0 = "SYNTHETIC_VISION_ESTIMATE"
    if not (resync_count and resync_each is None):
        resync_cost = n * t_full if resync_count else 0
        a1t = t_full + t_delta + t_view + (overhead + tool_calls + retries + resync_cost) / n
        r1 = "ESTIMATE_FULL_FRAME_COST_INCLUDED"
    raw = n * t_view + max(n - 1, 0) * t_delta
    return {"N": n, "A0_vision_per_frame_estimate": vision, "A0_total_estimate": a0_total, "A0_average_per_decision_estimate": a0t, "A0_status": r0, "A1_full_a0_text_only_total": None if a1t is None else a1t * n, "A1_full_a0_text_only_tpd": a1t, "A1_text_status": r1, "A1_L1_plus_delta_no_frame_raw_total": raw, "A1_L1_plus_delta_no_frame_tpd": raw / n, "inputs_unmeasured": True}'''
r(q,z)
# Input CLI example explicitly marks t_full as assumption when generating full-frame scenario; text-only outputs never measurement.
p.write_text(s,encoding='utf-8',newline='\n')
compile(s,str(p),'exec')
print('unknown and full-frame cost sensitivity implemented')
