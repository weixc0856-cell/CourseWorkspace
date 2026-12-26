import unittest

from osint_search import batch, vault_records


class VaultTest(unittest.TestCase):
    def test_vault(self):
        row = dict(artifact_id="a",sha256="1"*64,title="Winter",url=None,
                   kind="text", authors=["Example"],
                   rights=dict(access_status="open",usage_basis="public_domain"))
        view = dict(schema="osint.reuse.v1",topic="test",release=False,records=[row])
        records = vault_records(view)
        req = [dict(id="a",terms=["winter"])]
        result = batch(records,req,10)["a"]
        self.assertEqual(result["verified_local"],0)
        self.assertIn("no_single_local_match",result["gaps"])
        records.append(dict(origin="lesson",id="local",sha="1"*64,title="Winter"))
        result = batch(records,req,10)["a"]
        self.assertEqual((result["verified_local"],result["total"]),(1,1))
        self.assertIn("verify_reuse_scope",result["candidates"][0]["issues"])
        with self.assertRaises(ValueError):
            vault_records(dict(view,release=True))
        row["rights"]["access_status"]="restricted"
        with self.assertRaises(ValueError):
            vault_records(view)

    def test_inventory_before_drafts(self):
        from osint_search import inventory_records, compare_inventory
        from test_osint_plan import report, run_plan
        view = dict(schema="osint.reuse.v1",topic="fixture",release=False,warnings=[],
                    records=[dict(artifact_id="doc",sha256="a"*64,title="Winter",
                                  kind="text",authors=[],url=None,
                                  rights=dict(access_status="open",usage_basis="unknown"))],
                    leads=[dict(id="lead",title="Winter",url="https://example.org/a",authors=[])])
        payload = dict(schema="osint.inventory.v1",release=False,projects={"fixture":view})
        records,audit = inventory_records(payload)
        local = [dict(sha="b"*64,url="https://example.org/a")]
        self.assertEqual(compare_inventory(records,local)["fixture"],
                         dict(same_hash=0,url_only=1,unmatched=1))
        r = report({"a":["winter"]},records)
        r["osint_inventory"] = audit
        self.assertEqual(run_plan(r)["requests"]["a"]["action"],"review_vault")
        self.assertFalse(run_plan(r)["tasks"])
        self.assertTrue(run_plan(report({"a":["winter"]},records[1:]))["tasks"])
        del r["osint_inventory"]
        with self.assertRaises(ValueError):
            run_plan(r)
        with self.assertRaises(ValueError):
            inventory_records(dict(payload,projects={}))

    def test_inventory_unavailable(self):
        from unittest.mock import patch
        from osint_search import check_inventory
        with patch("osint_search.subprocess.run",side_effect=FileNotFoundError):
            with self.assertRaises(RuntimeError):
                check_inventory()
