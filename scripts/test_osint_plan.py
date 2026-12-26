import json
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from media_review import read
from osint_plan import fingerprint, plan
from osint_search import batch

WORDS=read(Path(__file__).with_name("osint_terms.json"))


def report(requests, records=()):
    return dict(osint_inventory=dict(status="checked",projects={"fixture":{}},sha256="a"*64),
                release=False,human_review=True,lesson="fixture",timeline_sha256="f"*64,
                vocabulary_sha256=fingerprint(WORDS),
                requests=batch(records,[dict(id=k,terms=v) for k,v in requests.items()],3,WORDS))


def run_plan(r,limit=3):
    return plan(r,WORDS,["archive","commons"],limit)


class Plans(unittest.TestCase):
    def test_multilingual_local_first(self):
        r=report({"A":["哈勒姆"]},[dict(origin="lesson",id="x",sha="a",title="Haerlem")])
        p=run_plan(r)
        self.assertEqual(p["requests"]["A"]["action"],"review_rights")
        self.assertEqual(p["tasks"],[])

    def test_unknown_is_not_disclosed(self):
        private="EP99-private-test"
        r=report({"B":[private,"winter"]})
        p=run_plan(r)
        self.assertNotIn(private,json.dumps(p))
        self.assertEqual(p["requests"]["B"]["action"],"needs_public_description")
        self.assertFalse(p["tasks"])

    def test_deduplicate_and_defer(self):
        r=report({"D":["哈勒姆","拍卖钟"],"E":["haarlem","拍卖钟"]})
        p=run_plan(r)
        self.assertEqual(p["stats"]["raw_queries"],12)
        self.assertEqual(p["stats"]["unique_queries"],6)
        self.assertEqual(p["stats"]["deferred"],3)
        self.assertEqual(len([x for x in p["tasks"] if x["state"]=="draft"]),3)
        self.assertFalse(p["dispatch"])
        self.assertFalse(p["release"])
        for x in p["tasks"]:
            self.assertEqual(x["requests"],["D","E"])
            self.assertIn([x["query"]],parse_qs(urlsplit(x["preview_url"]).query).values())

    def test_budget_fairness(self):
        p=run_plan(report({"a":["拍卖钟"],"b":["账本"]}),2)
        self.assertEqual([t["requests"] for t in p["tasks"][:2]],[["a"],["b"]])

    def test_unchanged_order(self):
        r=report({"b":["账本"],"a":["拍卖钟"]})
        a=run_plan(r)
        r["requests"]=dict(reversed(list(r["requests"].items())))
        self.assertEqual(a,run_plan(r))

    def test_vocabulary_drift(self):
        r=report({"a":["账本"]})
        with self.assertRaisesRegex(ValueError,"rerun local"):
            plan(r,{},["commons"],1)

    def test_combination_gap(self):
        r=report({"A":["哈勒姆","拍卖钟"]},[
            dict(sha="a",origin="lesson",id="a",title="Haarlem"),
            dict(sha="b",origin="lesson",id="b",title="auction clock")])
        self.assertFalse(r["requests"]["A"]["missing_local_terms"])
        self.assertEqual(len(run_plan(r)["tasks"]),6)

    def test_invalid_scope(self):
        r=report({"A":["winter"]})
        with self.assertRaises(ValueError):
            plan(r,WORDS,["arbitrary"],1)
        r["release"]=True
        with self.assertRaises(ValueError):
            run_plan(r)

    def test_single_report(self):
        r=report({"a":["winter"]})
        r.update(r.pop("requests")["a"])
        p=run_plan(r)
        self.assertEqual(len(p["tasks"]),2)
        self.assertEqual(p["tasks"][0]["languages"],["en","nl"])


if __name__=="__main__":
    unittest.main()
