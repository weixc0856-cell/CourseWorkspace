import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from media_review import digest
from source_ranges import index, search, triage


class SourceTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.lesson = Path(tmp.name)
        self.timeline = self.lesson/"shots.json"
        self.timeline.write_bytes(b"[]")
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.report = dict(errors=[],assets=[dict(file="film.mp4",sha256="a"*64,
                           intervals=[[6,0,48],[9,48,120]])])
        self.shots = [dict(idx=6,start=0,end=48,source_in=1),
                      dict(idx=9,start=48,end=120,source_in=3)]
        self.lead = dict(shot="EP02-006",source_id="s",review="metadata_only")
        self.mapping = dict(lesson=self.lesson.name, timeline_sha256=digest(self.timeline),
                            rows=[dict(shot="EP02-006",source_id="s",timeline_ids=[9],basis="test")])

    def check_queue(self, mapping=None):
        return triage([self.lead], self.lesson, self.report, self.timeline, mapping)[0]

    def test_guard(self):
        from source_ranges import guard
        slug="tulip-mania-v2"
        path=self.lesson/f"build/economic-stories/{slug}/distribution-v6/review-only/baseline.json"
        with self.assertRaises(FileNotFoundError):
            guard(self.lesson,slug)
        self.assertFalse(path.exists())
        path.parent.mkdir(parents=True)
        path.write_text('{"shots.json":"invalid"}')
        with self.assertRaises(ValueError):
            guard(self.lesson,slug)
        self.assertEqual(path.read_text(),'{"shots.json":"invalid"}')
        self.assertIsNone(guard(self.lesson,"fixture"))

    def test_curve_and_hold(self):
        self.shots[0]["timing"] = dict(curve=[[0,0.5],[12,1.5],[36,1]],hold_frames=12)
        self.shots[1]["timing"] = dict(rate=0.5,hold_frames=24)
        index(self.db,self.lesson,self.report,self.shots,24,lambda p:5)
        a,b = search(self.db,"")
        self.assertEqual((a["out_s"],a["status"]),(2.75,"computed"))
        self.assertEqual((b["out_s"],b["status"]),(4,"computed"))

    def test_curve_limits(self):
        from source_timing import consumed
        for bad in [dict(rate=0),dict(rate=True),dict(rate=1,hold_frames=24),
                    dict(curve=[[0,1],[24,1]],hold_frames=2),
                    dict(curve=[[1,1],[24,1]]),dict(curve=[[0,1],[0,1],[24,1]]),
                    dict(rate=1,curve=[]),dict(rate=float("nan")),dict(hold_frames=2)]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                consumed(24,24,bad)
        self.assertEqual(consumed(24,24,dict(rate=1)),1)

    def test_conflicting_out(self):
        self.shots[0].update(timing=dict(rate=1),source_out=2)
        with self.assertRaisesRegex(ValueError,"conflicting"):
            index(self.db,self.lesson,self.report,self.shots,24,lambda p:5)

    def test_timed_overflow(self):
        self.shots[1]["timing"]=dict(rate=1)
        with self.assertRaisesRegex(ValueError,"exceeds source"):
            index(self.db,self.lesson,self.report,self.shots,24,lambda p:5)

    def test_cache_refresh_and_rollback(self):
        import json
        from segment_cache import cached_segments
        cache = self.lesson/"cache.sqlite3"
        calls = []
        def run(fps=24, tool="probe1", query=""):
            return cached_segments(cache,self.lesson,self.report,self.timeline,fps,tool,query,
                                   lambda p: calls.append(p) or 5)
        def write():
            self.timeline.write_text(json.dumps(self.shots),encoding="utf8")
        write()
        self.assertFalse(run()[1])
        rows,hit=run(query="nonmatch")
        self.assertEqual((rows,hit,len(calls)),([],True,1))
        self.assertFalse(run(fps=48)[1])
        self.assertFalse(run(fps=48,tool="probe2")[1])
        self.report["assets"][0]["sha256"]="b"*64
        self.assertFalse(run(fps=48,tool="probe2")[1])
        self.shots[1]["source_in"]=1
        write()
        self.assertFalse(run(fps=48,tool="probe2")[1])
        self.shots[1]["source_in"]=10
        write()
        with self.assertRaises(ValueError):
            run(fps=48,tool="probe2")
        self.shots[1]["source_in"]=1
        write()
        self.assertTrue(run(fps=48,tool="probe2")[1])
        db=sqlite3.connect(cache)
        with db:
            db.execute("delete from segments where idx=6")
        db.close()
        self.assertFalse(run(fps=48,tool="probe2")[1])

    def test_index(self):
        visited=[]
        index(self.db,self.lesson,self.report,self.shots,24,lambda p: visited.append(p) or 5)
        self.assertEqual(len(visited),1)
        a,b=search(self.db,"FILM")
        self.assertEqual((a["out_s"],a["status"]),(3,"estimate_1x"))
        self.assertEqual((b["out_s"],b["status"]),(None,"check_retime"))
        self.assertEqual(search(self.db,"' OR 1=1 --"),[])
        self.assertEqual(self.db.execute("SELECT count(*) FROM main.sqlite_master").fetchone()[0],0)

    def test_declared(self):
        self.shots[1]["source_out"]=4.7
        self.shots[0].pop("source_in")
        index(self.db,self.lesson,self.report,self.shots,24,lambda p:5)
        self.assertEqual([x["status"] for x in search(self.db,"")],["missing_in","declared"])

    def test_overflow(self):
        self.shots[1]["source_out"]=6
        with self.assertRaises(ValueError):
            index(self.db,self.lesson,self.report,self.shots,24,lambda p:5)

    def test_no_numeric_guess(self):
        self.assertIn("no_mapping",self.check_queue()["issues"])
        self.assertEqual(self.check_queue(self.mapping)["mapping"]["timeline_ids"],[9])
        self.assertFalse(self.lead["release"])

    def test_stale_mapping(self):
        self.timeline.write_bytes(b"[1]")
        with self.assertRaises(ValueError):
            self.check_queue(self.mapping)

    def test_unknown_target(self):
        self.mapping["rows"][0]["timeline_ids"]=[7]
        with self.assertRaises(ValueError):
            self.check_queue(self.mapping)

    def test_receipt(self):
        self.lead.update(in_seconds=0,out_seconds=1,review="candidate",rights="review only",
                         permission_record=dict(file="shots.json",sha256="bad"))
        self.assertIn("receipt_mismatch",self.check_queue(self.mapping)["issues"])
        self.lead["permission_record"]["sha256"]=digest(self.timeline)
        row=self.check_queue(self.mapping)
        self.assertTrue(row["human_review"])
        self.assertFalse(row["release"])

    def test_escape(self):
        self.lead["permission_record"]=dict(file="../unrelated",sha256="bad")
        with self.assertRaises(ValueError):
            self.check_queue()


if __name__=="__main__":
    unittest.main()
