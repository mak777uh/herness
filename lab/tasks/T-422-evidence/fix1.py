p=r'C:\111\herness\bin\lead_cycle.py'
s=open(p,encoding='utf-8').read()
old='''    fresh_ok = [e for e in fresh if e.get("ok")]
    if fresh_fail:
        status = "fail"
    elif fresh_ok:
        status = "ok"
    elif any_fail:
        status = "stale_fail"
    else:
        status = "stale"'''
assert s.count(old)==1
new='''    fresh_ok = [e for e in fresh if e.get("ok")]
    unreadable_fresh = [e for e in fresh if not e.get("ok") and e.get("reason") == "unreadable"]
    if fresh_fail:
        status = "fail"
    elif fresh_ok and not unreadable_fresh:
        status = "ok"
    elif unreadable_fresh:
        # битый/нечитаемый result.json рядом со старым PASS — не доказательство зелёного прогона
        status = "fail"
    elif any_fail:
        status = "stale_fail"
    else:
        status = "stale"'''
s=s.replace(old,new)
# unreadable chosen must be surfaced
old2='''    pool_sorted = sorted(pool, key=lambda e: (1 if e.get("ok") else 0, e.get("mtime", 0.0), e.get("ident", {}).get("path", "")))
    chosen = pool_sorted[-1] if pool_sorted and all(e.get("ok") for e in pool_sorted) else pool_sorted[0]'''
assert s.count(old2)==1
new2='''    # mtime для битых/нечитаемых неизвестен — берём их первыми по пути, свежесть оцениваем по каталогу результата
    for e in evaluated:
        if e.get("reason") == "unreadable":
            try:
                e["mtime"] = Path(e["ident"].get("path", "")).stat().st_mtime
                e["fresh"] = max(0.0, (now - e["mtime"]) / 3600.0) <= E2E_FRESH_HOURS
                e["age_h"] = max(0.0, (now - e["mtime"]) / 3600.0)
            except OSError:
                e["fresh"] = False
    fresh = [e for e in evaluated if e.get("fresh")]
    pool = fresh if fresh else evaluated
    pool_sorted = sorted(pool, key=lambda e: (1 if e.get("ok") else 0, e.get("mtime", 0.0), e.get("ident", {}).get("path", "")))
    chosen = pool_sorted[-1] if pool_sorted and all(e.get("ok") for e in pool_sorted) else pool_sorted[0]'''
s=s.replace(old2,new2)
old3='''    return 0 if result["ok"] else 1'''
assert s.count(old3)==1
new3='''    # T-422: зелёный только при отсутствии fail и warn (DEGRADED не выдаём за готово)
    return 0 if result.get("green", result["ok"]) else 1'''
s=s.replace(old3,new3)
open(p,'w',encoding='utf-8',newline='\n').write(s)
print("ok")
