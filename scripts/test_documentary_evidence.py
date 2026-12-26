import json
import tempfile
import unittest
from pathlib import Path

from documentary_evidence import validate


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "batch.json"
        self.source = self.path.with_name("example.html")
        self.source.write_text("<script>hidden</script><p>ﬁrst &amp; last</p>", encoding="utf8")
        self.batch = dict(
            sources=[dict(id="s", title="Example", kind="primary", url="https://example.org",
                          file=self.source.name, accessed="2026-01-01", rights="test", notes="fixture")],
            evidence=[dict(id="e", source="s", page=1, anchor="first & last", statement="test")],
            claims=[dict(id="c", statement="test", limit="test", status="supported", evidence=["e"])],
            data=[dict(id="d", value=1, unit="kg", period="2026", evidence="e", method="test")],
        )

    def check(self):
        self.path.write_text(json.dumps(self.batch), encoding="utf8")
        return validate(self.path)

    def test_hash_and_normalization(self):
        before, _ = self.check()
        self.source.write_text("first &amp; last", encoding="utf8")
        after, _ = self.check()
        self.assertNotEqual(before["s"], after["s"])

    def test_reject_invalid_records(self):
        for section, key, value in [
            ("evidence", "anchor", "hidden"), ("evidence", "page", 2),
            ("evidence", "source", "missing"), ("data", "unit", "  "),
            ("data", "evidence", "missing"), ("data", "id", "c"),
            ("claims", "evidence", ["missing"]), ("sources", "file", "../outside"),
        ]:
            with self.subTest(section=section, key=key):
                row = self.batch[section][0]
                original = row[key]
                row[key] = value
                with self.assertRaises(ValueError):
                    self.check()
                row[key] = original

    def test_access_v2(self):
        self.batch["schema_version"] = 2
        row = self.batch["evidence"][0]
        with self.assertRaises(ValueError):
            self.check()
        row.update(access_level="B", access_note="transcript")
        self.check()
        self.batch["sources"][0]["kind"] = "secondary"
        with self.assertRaises(ValueError):
            self.check()
        row.update(access_level="C", locator_type="scan")
        with self.assertRaises(ValueError):
            self.check()
