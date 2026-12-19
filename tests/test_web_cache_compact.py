import unittest, tempfile, json, datetime as dt
from pathlib import Path
from core import web_cache as wc
NOW=dt.datetime(2026,12,20,0,0,0,tzinfo=dt.timezone.utc)
def rec(q, ttl, at):
    return wc.make_record(q,"ru","bing",results_json=[{"u":"x"}],fetched_at=at,ttl_seconds=ttl)
class T(unittest.TestCase):
    def test_compact_keeps_newest_valid_and_drops_expired_corrupt(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"c.jsonl"
            old=NOW-dt.timedelta(days=2); fresh=NOW-dt.timedelta(minutes=1)
            wc.append(p, rec("q1",60,old)); wc.append(p, rec("q1",3600,fresh)); wc.append(p, rec("q2",60,old))
            with open(p,"a",encoding="utf-8") as fh: fh.write("not-json\n")
            r=wc.compact(p,now=NOW)
            self.assertEqual(r["dropped_corrupt"],1); self.assertEqual(r["dropped_expired"],1); self.assertEqual(r["after"],1)
            self.assertEqual(len(p.read_text(encoding="utf-8").splitlines()),1)
            r2=wc.compact(p,now=NOW); self.assertEqual(r2["after"],1); self.assertEqual(r2["dropped_corrupt"],0)
    def test_keep_stale_and_missing_file(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"c.jsonl"
            self.assertEqual(wc.compact(p,now=NOW)["after"],0)
            old=NOW-dt.timedelta(days=2); wc.append(p,rec("q",60,old))
            self.assertEqual(wc.compact(p,now=NOW,keep_stale=True)["after"],1)
if __name__=="__main__": unittest.main()
