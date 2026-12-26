import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from media_review import digest
from osint_search import batch, canonical, proof_status, rank, usable_local


def row(key, **fields):
    return dict(origin="fixture",id=key,**fields)


class OfflineSearch(unittest.TestCase):
    def test_duplicate_traces(self):
        records=[row("f",sha="a",url="https://EXAMPLE.com/doc?utm_source=x"),
                 row("b",sha="a",boundary="Not a sale"),
                 row("m",url="https://example.com/doc",title="Haarlem",rights="unknown")]
        hits=rank(records,["haarlem"])
        self.assertEqual(len(hits),1)
        self.assertEqual(len(hits[0]["sources"]),3)
        self.assertIn("check_permission_record",hits[0]["issues"])
        self.assertFalse(hits[0]["release"])

    def test_distinct_provenance(self):
        self.assertNotEqual(canonical("https://x/a#page=3"),canonical("https://x/a#page=5"))
        self.assertNotEqual(canonical("https://x/?v=1"),canonical("https://x/?v=2"))
        self.assertFalse(canonical("local:AI"))

    def test_ranking(self):
        records=[row("a",url="https://x/winter",sha="aaa"),
                 row("b",file="winter.mp4",sha="bbb"),
                 row("c",title="winter",generated=True,sha="ccc"),
                 row("d",title="winter")]
        hits=rank(records,["WINTER"])
        self.assertEqual([h["sources"][0]["id"] for h in hits],list("badc"))
        self.assertFalse(usable_local(hits[-1]))
        self.assertEqual([h["key"] for h in hits],[h["key"] for h in rank(records[::-1],["winter"])])

    def test_conflicting_hash(self):
        url="https://x/film"
        hits=rank([row("a",url=url,sha="1"),row("b",url=url,sha="2"),
                   row("c",url=url)],["film"])
        self.assertEqual(len(hits),3)
        self.assertTrue(all("conflicting_files" in h["issues"] and not usable_local(h) for h in hits))

    def test_rights(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            f=root/"proof.txt"
            f.write_text("test")
            proof=dict(file=f.name,sha256=digest(f))
            self.assertEqual(proof_status(root,proof),"hash_match")
            f.write_text("changed")
            self.assertEqual(proof_status(root,proof),"mismatch")
            with self.assertRaises(ValueError):
                proof_status(root,dict(file="../other.txt",sha256="x"))

    def test_batch_isolation(self):
        records=[row("a",title="flower",sha="a"),row("b",title="clock",sha="b")]
        requests=[dict(id="1",terms=["flower","clock"]),dict(id="2",terms=["missing"])]
        results=batch(records,requests,1)
        self.assertEqual(results["1"]["total"],2)
        self.assertEqual(len(results["1"]["candidates"]),1)
        self.assertIn("no_single_local_match",results["1"]["gaps"])
        self.assertEqual(results["2"]["missing_local_terms"],["missing"])
        with self.assertRaises(ValueError):
            batch(records,requests*2,1)

    def test_empty(self):
        self.assertEqual(rank([row("a")],["never"]),[])
        with self.assertRaises(ValueError):
            rank([],[" "])


if __name__=="__main__":
    unittest.main()
