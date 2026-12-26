import sqlite3
import subprocess
import tempfile
import unittest
from pathlib import Path

from clip_plan import plan
from media_review import digest
from reuse_priority import shortlist
from source_ranges import index, search


def ff(*args):
    return subprocess.check_output(["ffmpeg", "-v", "error", *args])


class CutTests(unittest.TestCase):
    def test_cache(self):
        notes = {k:dict(basis=b, kind=k, rights_url="fixture") for k,b in
                 zip(["text","book","video"], ["cc_by","public_domain","cc0"])}
        task = dict(status="hit", task_id="a", candidates=[
            dict(url=k,title=k) for k in [*notes,"unknown"]])
        items = shortlist(dict(tasks=[task,dict(task,status="stale")]),notes)
        self.assertEqual([x["kind"] for x in items],["book","video","text","unknown"])
        self.assertTrue(all(x["human_review"] and not x["release"] for x in items))

    def test_cut(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            f = root/"test.mkv"
            ff("-f","lavfi","-i","color=red:s=64x64:r=24:d=1",
               "-f","lavfi","-i","color=blue:s=64x64:r=24:d=1",
               "-filter_complex","[0:v][1:v]concat=n=2:v=1:a=0","-c:v","ffv1",str(f))
            proof = root/"proof"
            proof.write_bytes(b"synthetic only")
            db = sqlite3.connect(":memory:")
            self.addCleanup(db.close)
            asset = dict(file=f.name,sha256=digest(f),intervals=[[0,0,24],[1,24,48]])
            index(db,root,dict(errors=[],assets=[asset]),[
                dict(idx=i,start=i*24,end=i*24+24,source_in=i) for i in range(2)],24)
            meta = dict(lesson="fixture",timeline_sha256="fixture")
            upstream = dict(**meta,stage="segments",release=False,fps=24,
                            baseline=dict(errors=[]),segments=search(db,""))
            reviews = [dict(idx=i,sha=digest(f),tags=["color"],proof=proof.name,
                            proof_sha256=digest(proof),scope="internal_preview",
                            reviewed_range_s=[i,i+1],basis=b,title="test",author="test",
                            url="fixture",rights_url="fixture",conditions="fixture")
                       for i,b in enumerate(["cc_by","public_domain"])]
            job = dict(**meta,reviews=reviews,shots=[
                dict(id=i,frames=12,required=["color"]) for i in range(2)])
            result = plan(upstream,job,root)
            self.assertEqual([e["idx"] for e in result["edits"]],[1,0])
            filters = []
            for i,e in enumerate(result["edits"]):
                a,b = e["source_frames"]
                filters.append(f"[0:v]fps=24,trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS[v{i}]")
            filters.append("[v0][v1]concat=n=2:v=1:a=0,scale=1:1")
            pixels = ff("-i",str(f),"-filter_complex",";".join(filters),
                        "-pix_fmt","rgb24","-f","rawvideo","-")
            self.assertEqual(len(pixels),72)
            self.assertTrue(all(pixels[i*3+(2 if i<12 else 0)]>220 for i in range(24)))
            for key,value in [("scope",None),("reviewed_range_s",None),
                              ("reviewed_range_s",[0,.1]),("author","")]:
                bad = dict(job,reviews=[dict(reviews[0],**{key:value}),reviews[1]])
                self.assertEqual(plan(upstream,bad,root)["edits"],[])
            proof.write_bytes(b"changed")
            with self.assertRaises(ValueError):
                plan(upstream,job,root)


if __name__ == "__main__":
    unittest.main()
