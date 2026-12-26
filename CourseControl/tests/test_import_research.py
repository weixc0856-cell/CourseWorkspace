import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from course_control.authoring.digest import build_digest
from course_control.authoring.research import AMMO, IR, LEDGER, SEED, import_research
from course_control.production.contracts import Ledger


class ImportTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.lesson = self.root / "lessons/unit-a"
        self.lesson.mkdir(parents=True)
        (self.lesson / "lesson.yaml").write_text("lesson_id: unit-a\nstatus: draft\n")
        self.bundle = self.root / "imports/research/topic"
        self.pages = self.bundle / "knowledge_pages"
        self.pages.mkdir(parents=True)
        (self.pages / "S2.md").write_text(repr(["", "Second\nline", "Third"]))
        (self.pages / "S3.md").write_text("['', '']")
        (self.pages / "extra.md").write_bytes(b"# Heading\r\nText")
        self.payload = {
            LEDGER: dict(schema_version=1, product="topic", records=[
                dict(asset_id="art-S2", kind="data", role="evidence", source="Paper",
                     license="unknown", attribution=None, publisher=None),
            ]),
            SEED: dict(topic_id="topic", calculations=[], timeline=[
                dict(event_id="event", evidence_ids=[])], unresolved_questions=[]),
            AMMO: [],
            IR: dict(topic_id="topic", claims=[
                dict(id="c1", statement="A question", verification="contested",
                     evidence=[], conflicts=[dict(role="contradicting")],
                     review_status="machine_screened")]),
        }
        self.export()

    def export(self):
        files = {}
        for name, obj in self.payload.items():
            data = json.dumps(obj).encode()
            (self.bundle / name).write_bytes(data)
            files[name] = dict(sha256=hashlib.sha256(data).hexdigest(), bytes=len(data))
        (self.bundle / "export_manifest.json").write_text(json.dumps(dict(
            topic_id="topic", exported_at="2026-01-01", knowledge_pages_count=3,
            schema_version=1, validation_warnings=["upstream"], files=files)))

    def run_import(self, **opts):
        return import_research(self.root, "topic", "unit-a", **opts)

    def test_digest_and_idempotence(self):
        self.assertEqual(self.run_import(dry_run=True)["status"], "would import")
        self.assertFalse((self.lesson / "authoring").exists())
        result = self.run_import()
        self.assertEqual(result["sources"], 2)
        self.assertEqual(result["claims"], {"contested": 1})
        self.assertIn("upstream", result["warnings"])
        self.assertIn("no linked evidence", str(result["warnings"]))
        self.assertIn("S3.md", str(result["warnings"]))
        dest = self.lesson / "authoring/research"
        Ledger.model_validate_json((dest / "ledger.json").read_bytes())
        for name in self.payload:
            self.assertEqual((dest / name).read_bytes(), (self.bundle / name).read_bytes())
        self.assertEqual((self.lesson / "computed_data.json").read_bytes(), (self.bundle / SEED).read_bytes())
        digest = build_digest(self.lesson)
        self.assertEqual([s.heading for s in digest.sections], ["Heading", "Page 2", "Page 3"])
        self.assertEqual(self.run_import()["status"], "unchanged")

    def test_command(self):
        from typer.testing import CliRunner
        from course_control.cli import app

        args = ["import-research", "--project", "topic", "--lesson", "unit-a"]
        with patch("course_control.platform.workspace_layout.content_root", return_value=self.root):
            result = CliRunner().invoke(app, args + ["--dry-run"])
            self.assertEqual(result.exit_code, 0, result.output)
            self.assertEqual(json.loads(result.stdout)["status"], "would import")
            self.assertFalse((self.lesson / "authoring").exists())
            (self.bundle / AMMO).write_text("{}")
            result = CliRunner().invoke(app, args)
            self.assertEqual(result.exit_code, 1)
            self.assertIn("sha256", result.output)
            self.assertFalse((self.lesson / "authoring").exists())

    def test_invalid_envelope(self):
        (self.bundle / IR).write_text("bad")
        with self.assertRaisesRegex(ValueError, "sha256"):
            self.run_import()
        self.payload[SEED]["topic_id"] = "other"
        self.export()
        with self.assertRaisesRegex(ValueError, "topic_id"):
            self.run_import()
        self.assertFalse((self.lesson / "authoring").exists())

    def test_existing_work(self):
        dest = self.lesson / "computed_data.json"
        dest.write_text("hand edited")
        with self.assertRaisesRegex(ValueError, "conflict"):
            self.run_import()
        self.assertEqual(dest.read_text(), "hand edited")
        self.assertFalse((self.lesson / "authoring").exists())

    def test_paths_and_status(self):
        for topic, slug in [("../topic", "unit-a"), ("topic", "../unit-a")]:
            with self.assertRaises(ValueError):
                import_research(self.root, topic, slug)
        (self.lesson / "lesson.yaml").write_text("lesson_id: unit-a\nstatus: approved")
        with self.assertRaisesRegex(ValueError, "draft"):
            self.run_import()

    def test_missing_page(self):
        (self.pages / "S2.md").unlink()
        with self.assertRaisesRegex(ValueError, "knowledge pages"):
            self.run_import()

    def test_changed_page_input(self):
        self.run_import()
        (self.pages / "S2.md").write_text("['', 'Changed']")
        with self.assertRaisesRegex(ValueError, "conflict"):
            self.run_import()
        build_digest(self.lesson)

    def test_write_failure(self):
        original = Path.open

        def failing(path, *args, **kwargs):
            if path.name == "sources.yaml":
                raise OSError("disk full")
            return original(path, *args, **kwargs)

        with patch.object(Path, "open", failing), self.assertRaises(OSError):
            self.run_import()
        self.assertEqual([p.name for p in self.lesson.rglob("*") if p.is_file()], ["lesson.yaml"])
