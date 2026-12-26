import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from media_review import baseline, digest, inventory, leads, observations


class Review(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.file = self.root / "sample.jpg"
        self.file.write_bytes(b"example")
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute("create table provenance(active,kind,path,detail)")
        data = dict(file="sample.jpg", sha256=digest(self.file), source="local:AI")
        self.db.execute("insert into provenance values(1,'asset',?,?)",
                        ("lessons/"+self.root.name+"/assets.json", json.dumps(data)))
        (self.root/"assets.json").write_text(json.dumps([data]))

    def test_missing_baseline(self):
        path = self.root/"missing.json"
        with self.assertRaises(FileNotFoundError):
            baseline(self.root, path)
        self.assertFalse(path.exists())

    def test_changed_source(self):
        self.file.write_bytes(b"other")
        result = inventory(self.db,self.root,None)
        self.assertTrue(result["errors"])
        with self.assertRaises(ValueError):
            leads(result,[])

    def test_stale_catalog(self):
        (self.root/"assets.json").write_text("[]")
        with self.assertRaises(ValueError):
            inventory(self.db,self.root,None)

    def test_registry_and_split(self):
        shots = self.root/"shots.json"
        shots.write_text(json.dumps([dict(idx=28,src="sample.jpg",start=20,end=80)]))
        entry = dict(shots=[28],url="",sha256=digest(self.file))
        (self.root/"registry.json").write_text(json.dumps({"sample.jpg":entry}))
        result = inventory(self.db,self.root,shots)
        path = self.root/"notes.csv"
        path.write_text("shot,file,frames_exclusive,review\n28,sample.jpg,20–30,AI\n28,sample.jpg,60–80,AI\n",encoding="utf8")
        observations(result,path)
        self.assertEqual(len(result["assets"][0]["observations"]),2)
        self.assertEqual(result["assets"][0]["intervals"],[[28,20,80]])
        self.assertTrue(result["assets"][0]["generated_marker"])

    def test_lead_only(self):
        row = dict(shot="x",url="https://example.org",review="metadata_only",source_id="k",look_for="market")
        self.assertEqual([i["release"] for i in leads({"errors":[]},[row,row])["leads"]],[False])
        with self.assertRaises(ValueError):
            leads({"errors":[]},[row,dict(row,review="changed")])


if __name__ == "__main__":
    unittest.main()
