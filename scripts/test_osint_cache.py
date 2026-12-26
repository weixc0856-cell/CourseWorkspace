from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from osint_cache import archive, lookup_cache, timestamp
from osint_plan import fingerprint
from test_osint_plan import report, run_plan


class CacheTests(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder=Path(tmp.name)
        self.db=sqlite3.connect(self.folder/"isolated.sqlite3")
        self.addCleanup(self.db.close)
        self.plan=run_plan(report({"A":["winter"]}),1)
        self.task=self.plan["tasks"][0]["id"]
        self.proof=self.folder/"license.txt"
        self.proof.write_bytes(b"fixture")
        self.now=timestamp("2026-01-01T00:00:00Z")
        self.row=dict(url="https://example.org/doc",title="Winter",boundary="illustration",
                      proof=dict(file="license.txt",sha256=sha256(b"fixture").hexdigest(),
                                 scope="fixture only",expires="2026-01-01T00:01:00Z"))
        self.response=dict(task_id=self.task,observed="2026-01-01T00:00:00Z",candidates=[self.row])
        self.batch=dict(plan_sha256=fingerprint(self.plan),responses=[self.response])

    def save(self):
        return archive(self.db,self.plan,self.batch,self.folder,self.now+20)

    def get(self,offset=0,plan=None):
        return lookup_cache(self.db,plan or self.plan,self.now+offset,120)["tasks"][0]

    def test_reuse_with_no_inherited_permission(self):
        self.assertEqual(self.save(),1)
        self.assertEqual(self.save(),0)
        self.proof.unlink()
        next_plan=dict(self.plan,lesson="next",timeline_sha256="b"*64)
        hit=self.get(plan=next_plan)
        item=hit["candidates"][0]
        self.assertTrue(item["review_scope_again"])
        self.assertTrue(item["human_review"])
        self.assertFalse(item["release"])
        self.assertEqual(item["proof_status"],"hash_match")
        self.assertEqual(item["boundary"],"illustration")

    def test_metrics_and_protection(self):
        self.save()
        next_plan=dict(self.plan,lesson="tulip-mania-v2")
        metrics=lookup_cache(self.db,next_plan,self.now,60)["metrics"]
        self.assertEqual(metrics["cross_lesson_hits"],1)
        self.assertEqual(metrics["cache_hit_ratio"],0.5)
        self.assertEqual(metrics["proof_checks"],{"hash_match":1})
        with self.assertRaisesRegex(ValueError,"protected"):
            archive(self.db,next_plan,self.batch,self.folder,self.now)

    def test_expiry(self):
        self.save()
        self.assertEqual(self.get(60)["candidates"][0]["proof_status"],"expired")
        self.assertEqual(self.get(120)["status"],"stale")
        self.assertFalse(self.get(120)["candidates"])
        self.assertEqual(self.get(plan=dict(self.plan,vocabulary_sha256="new"))["status"],"version_changed")

    def test_version_history_and_no_fallback(self):
        self.save()
        self.response["observed"]="2026-01-01T00:00:10Z"
        self.proof.write_bytes(b"second")
        self.row["proof"].update(sha256=sha256(b"second").hexdigest(),expires="2026-01-01T00:00:11Z")
        self.save()
        self.assertEqual(self.db.execute("select count(*) from permission_files").fetchone()[0],2)
        self.assertEqual(self.get(12)["candidates"][0]["proof_status"],"expired")

    def test_rollback(self):
        second=deepcopy(self.response)
        second["observed"]="2026-01-01T00:00:10Z"
        second["candidates"][0]["proof"]["sha256"]="bad"
        self.batch["responses"].append(second)
        with self.assertRaises(ValueError):
            self.save()
        self.assertEqual(self.get()["status"],"miss")
        self.assertEqual(self.db.execute("select count(*) from permission_files").fetchone()[0],0)

    def test_conflict_and_corruption(self):
        self.save()
        self.row["title"]="different"
        with self.assertRaises(ValueError):
            self.save()
        self.db.execute("update permission_files set body=?",(b"changed",))
        self.assertEqual(self.get()["candidates"][0]["proof_status"],"damaged")
        self.db.execute("update candidate_snapshots set stamp='broken'")
        with self.assertRaises(ValueError):
            self.get()

    def test_negative_cache(self):
        self.response["candidates"]=[]
        with self.assertRaises(ValueError):
            self.save()
        self.response.update(outcome="confirmed_empty",evidence=dict(
            adapter=self.plan["tasks"][0]["provider"]+"-search-v1",
            total=0,returned=0,partial=False,body_sha256="a"*64))
        self.save()
        self.assertEqual(self.get()["status"],"empty_hit")
        self.assertEqual(self.get(120)["status"],"stale")

    def test_reject_stale_or_deferred(self):
        self.response["task_id"]=self.plan["tasks"][1]["id"]
        with self.assertRaises(ValueError):
            self.save()
        self.batch["plan_sha256"]="other"
        with self.assertRaises(ValueError):
            self.save()

    def test_invalid_paths_and_clock(self):
        self.row["proof"]["file"]="../license.txt"
        with self.assertRaises(ValueError):
            self.save()
        with self.assertRaises(ValueError):
            timestamp("2026-01-01T00:00:00")


if __name__=="__main__":
    unittest.main()
