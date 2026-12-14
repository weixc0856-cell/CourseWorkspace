import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from course_control.production.master import initialize, sha, verify_reference
from course_control.quality.quality_gates import incomplete_checks


class ProductionMasterTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.tpl = self.root / "templates/v2"
        self.tpl.mkdir(parents=True)
        self.card = self.root / "cards/T3-02/card.yaml"
        self.card.parent.mkdir(parents=True)
        self.card.write_text("episode: T3-02\nslug: t3-02-example\ntitle: Test\ntarget_seconds: 720\ncore_question: Why?\n")
        project = self.root / "projects/automotive-aerodynamics/project.yaml"
        project.parent.mkdir(parents=True)
        self.project = project
        sample = self.root / "cards/T3-01/card.yaml"
        sample.parent.mkdir()
        sample.write_text("episode: T3-01\nslug: example\n")
        delivery = self.root / "deliver/example/final-v2"
        (delivery / "quality").mkdir(parents=True)
        hashes = {}
        for name in ("review.html", "quality/preflight.html"):
            (delivery / name).write_text(name)
            hashes[name] = sha(delivery / name)
        manifest = delivery / "manifest.json"
        manifest.write_text(json.dumps({"sha256": hashes}))
        ref = dict(episode="T3-01", edition="final-v2", manifest_sha256=sha(manifest),
                   accepted_on="2026-12-14", guide="guide.md")
        (project.parent / "guide.md").write_text("Guide")
        project.write_text(json.dumps({"production":{"course":{"cards_dir":"cards","production_reference":ref}}}))
        files = {"lesson.yaml": "narration: {voice_bible: wayne-en-v1}",
                 "defaults.json": '{"theme":"analysis_light"}',
                 "final-composition.json": "{}", "layout.py": "# layout"}
        for name, data in files.items():
            (self.tpl / name).write_text(data)
        snap = self.tpl / "snapshot.json"
        snap.write_text(json.dumps({name: sha(self.tpl / name) for name in files}))
        standard = self.tpl.parent / "render-standard"
        standard.mkdir()
        (standard / "preflight.json").write_text('{"sources": [], "objectives": {}, "proofs": {}}')
        (standard / "symbols.json").write_text("{}")
        (standard / "book.md").write_text("Book guide")
        (self.tpl.parent / "default-course.json").write_text(json.dumps(
            {"template": "v2", "snapshot_sha256": sha(snap),
             "render_standard": {p.name: sha(p) for p in standard.iterdir()}}))

    def lesson_paths(self):
        name = "automotive-aerodynamics"
        target, _ = initialize(self.root, name, "T3-02", False)
        config = SimpleNamespace(course_id=name, episode_id="T3-02", lesson_id=target.name,
                                 build=SimpleNamespace(variant="course"), duration=SimpleNamespace(target_seconds=720))
        return SimpleNamespace(lesson_dir=target, lesson=config, build_root=self.root / "build")

    def test_lesson_cannot_detach_or_switch_variant(self):
        paths = self.lesson_paths()
        paths.lesson.build.variant = None
        with self.assertRaisesRegex(ValueError, "variant"):
            verify_reference(paths)
        paths.lesson.course_id = None
        with self.assertRaisesRegex(ValueError, "detached"):
            verify_reference(paths)

    def test_reference_required_even_without_baseline(self):
        paths = self.lesson_paths()
        verify_reference(paths)
        (paths.lesson_dir / "production-baseline.json").unlink()
        (paths.lesson_dir / "course-reference.json").unlink()
        self.assertIn("master.identity", [item["id"] for item in incomplete_checks(paths)])

    def test_reference_drift_blocks_production(self):
        paths = self.lesson_paths()
        delivery = self.root / "deliver/example/final-v2"
        for path in (self.card, self.project.parent / "guide.md", delivery / "manifest.json",
                     delivery / "review.html", paths.lesson_dir / "course-reference.json",
                     paths.lesson_dir / "preflight.json"):
            with self.subTest(path=path):
                original = path.read_bytes()
                path.write_text('{"sources": []}' if path.suffix == ".json" else "changed")
                with self.assertRaises((ValueError, KeyError, TypeError)):
                    verify_reference(paths)
                path.write_bytes(original)
        self.card.write_text(self.card.read_text().replace("Why?", "How?"))
        with self.assertRaisesRegex(ValueError, "drift"):
            verify_reference(paths)

    def test_no_project_pin(self):
        self.project.write_text("production:\n  course:\n    cards_dir: cards\n")
        with self.assertRaisesRegex(ValueError, "production_reference"):
            initialize(self.root, "automotive-aerodynamics", "T3-02", False)
        self.assertFalse((self.root / "lessons").exists())

    def test_unrelated_project_keeps_book_guide_only(self):
        project = self.root / "projects/history/project.yaml"
        project.parent.mkdir()
        project.write_text("production:\n  course:\n    cards_dir: cards\n")
        target, _ = initialize(self.root, "history", "T3-02", False)
        self.assertTrue((target / "book.md").is_file())
        self.assertFalse((target / "symbols.json").exists())
        self.assertFalse((target / "course-reference.json").exists())

    def test_no_overwrite_or_dry_run_writes(self):
        args = self.root, "automotive-aerodynamics", "T3-02"
        target, policy = initialize(*args, dry_run=True)
        self.assertFalse(target.exists())
        initialize(*args, dry_run=False)
        self.assertEqual(json.loads((target / "production-baseline.json").read_text()), policy)
        self.assertIn("wayne-en-v1", (target / "lesson.yaml").read_text())
        with self.assertRaisesRegex(ValueError, "overwrite"):
            initialize(*args, dry_run=False)

    def test_history_and_changed_snapshot_are_rejected(self):
        course = "automotive-aerodynamics"
        with self.assertRaisesRegex(ValueError, "Historical"):
            initialize(self.root, course, "T2-19", False)
        self.card.write_text("episode: T3-02\nslug: t2-19-example\n")
        with self.assertRaisesRegex(ValueError, "Historical"):
            initialize(self.root, course, "T3-02", False)
        (self.tpl / "layout.py").write_text("# drift")
        with self.assertRaisesRegex(ValueError, "Changed master"):
            initialize(self.root, course, "T3-02", True)

    def test_standard_is_pinned_and_copied(self):
        standard = self.tpl.parent / "render-standard"
        pin = self.tpl.parent / "default-course.json"
        data = json.loads(pin.read_text())
        args = self.root, "automotive-aerodynamics", "T3-02"
        target, _ = initialize(*args, dry_run=False)
        for name, digest in data["render_standard"].items():
            if name == "preflight.json":
                contract = json.loads((standard / name).read_text())
                contract["sources"].append("course-reference.json")
                self.assertEqual(json.loads((target / name).read_text()), contract)
            else:
                self.assertEqual(sha(target / name), digest)
        (standard / "symbols.json").write_text("changed")
        with self.assertRaisesRegex(ValueError, "Changed render standard"):
            initialize(*args, dry_run=True)
