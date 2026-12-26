import json
from pathlib import Path
import sqlite3
import unittest

from osint_cache import archive, lookup_cache, timestamp
from osint_plan import fingerprint
from osint_response import convert, Issue
from test_osint_plan import report, run_plan


class Responses(unittest.TestCase):
    def setUp(self):
        self.plan=run_plan(report({"a":["winter"]}))
        self.at="2026-01-01T00:00:00Z"
        self.db=sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.rows=[]
        for t in self.plan["tasks"]:
            data=({"responseHeader":{"status":0},"response":{"start":0,"numFound":1,
                  "docs":[{"identifier":"test_1","title":"Test"}]}} if t["provider"]=="archive"
                  else {"query":{"searchinfo":{"totalhits":1},"search":[{"ns":6,"title":"File:Test & ice.jpg"}]}})
            self.rows.append(dict(task_id=t["id"],observed=self.at,query=t["query"],
                                  provider=t["provider"],http_status=200,body=json.dumps(data)))
        self.batch=dict(plan_sha256=fingerprint(self.plan),captures=self.rows)
        self.archive=next(x for x in self.rows if x["provider"]=="archive")
        self.commons=next(x for x in self.rows if x["provider"]=="commons")

    def save(self,r):
        return archive(self.db,self.plan,r,Path.cwd(),timestamp(self.at))

    def lookup(self):
        return lookup_cache(self.db,self.plan,timestamp(self.at),60)["tasks"]

    def test_round_trip(self):
        result=convert(self.plan,self.batch)
        self.assertEqual(self.save(result),2)
        hits=self.lookup()
        self.assertTrue(all(x["status"]=="hit" for x in hits))
        urls=[h["candidates"][0]["url"] for h in hits]
        self.assertIn("https://archive.org/details/test_1",urls)
        self.assertIn("https://commons.wikimedia.org/wiki/File:Test_%26_ice.jpg",urls)
        self.assertTrue(all(h["candidates"][0]["proof_status"]=="missing" for h in hits))

    def test_reuse(self):
        from reuse_priority import shortlist
        data=json.loads(self.archive["body"])
        data["response"]["docs"][0].update(mediatype="texts",creator=["Example"],
            licenseurl="https://creativecommons.org/publicdomain/zero/1.0/")
        self.archive["body"]=json.dumps(data)
        self.save(convert(self.plan,self.batch))
        items=shortlist(dict(tasks=self.lookup()),{})
        book=next(i for i in items if i["kind"]=="text")
        self.assertEqual((book["author"],book["basis"]),("Example","cc0"))
        self.assertFalse(book["release"])
        self.assertTrue(all("video" in t["reuse_routes"] for t in self.plan["tasks"]))

    def test_transport(self):
        for status,reason in [(429,"rate_limited"),(503,"service_unavailable"),
                              (403,"access_denied"),(504,"timeout"),(204,"http_error")]:
            with self.subTest(code=status):
                self.archive["http_status"]=status
                r=convert(self.plan,self.batch)
                self.assertEqual(r["errors"][0]["reason"],reason)
                self.assertEqual(r["responses"],[])
                with self.assertRaises(ValueError):
                    self.save(r)
        self.archive["transport_error"]="timeout"
        self.assertTrue(convert(self.plan,self.batch)["errors"][0]["retryable"])

    def test_provider_error_in_success(self):
        for body in ["<html>",'{"error":{"code":"maxlag"}}','{}','{"warnings":{"x":"y"}}',
                     '{"query":{}, "query":{}}']:
            self.commons["body"]=body
            self.assertFalse(convert(self.plan,self.batch)["responses"])

    def test_confirmed_empty(self):
        self.commons["body"]='{"query":{"searchinfo":{"totalhits":0},"search":[]}}'
        self.archive["body"]='{"responseHeader":{"status":0},"response":{"start":0,"numFound":0,"docs":[]}}'
        self.save(convert(self.plan,self.batch))
        self.assertTrue(all(x["status"]=="empty_hit" for x in self.lookup()))

    def test_false_empty(self):
        for body in ['{"query":{"searchinfo":{"totalhits":2},"search":[]}}',
                     '{"query":{"searchinfo":{"totalhits":false},"search":[]}}',
                     '{"continue":{},"query":{"searchinfo":{"totalhits":0},"search":[]}}']:
            self.commons["body"]=body
            self.assertTrue(convert(self.plan,self.batch)["errors"])

    def test_partial(self):
        data=json.loads(self.archive["body"])
        data["response"]["numFound"]=30
        self.archive["body"]=json.dumps(data)
        self.save(convert(self.plan,self.batch))
        self.assertIn("partial_hit",[x["status"] for x in self.lookup()])

    def test_bad_binding(self):
        self.archive["query"]="other"
        self.assertFalse(convert(self.plan,self.batch)["responses"])
        self.rows.append(self.commons)
        with self.assertRaises(Issue):
            convert(self.plan,self.batch)
        self.batch["plan_sha256"]="bad"
        with self.assertRaises(Issue):
            convert(self.plan,self.batch)

    def test_bad_response_preserves_cache(self):
        self.save(convert(self.plan,self.batch))
        self.commons["body"]="invalid"
        with self.assertRaises(ValueError):
            self.save(convert(self.plan,self.batch))
        self.assertTrue(all(x["status"]=="hit" for x in self.lookup()))

    def test_inconsistent_import(self):
        r=convert(self.plan,self.batch)
        r["responses"][1]["evidence"]["total"]=0
        with self.assertRaises(ValueError):
            self.save(r)
        self.assertTrue(all(x["status"]=="miss" for x in self.lookup()))


if __name__=="__main__":
    unittest.main()
