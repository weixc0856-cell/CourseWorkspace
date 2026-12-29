import sqlite3
import tempfile
import unittest
from pathlib import Path

import typer

from course_control.cli._maintenance import doctor, overlap, track, usage


class MaintenanceTests(unittest.TestCase):
    def test_optional_dependencies_only_in_full_doctor(self):
        root = Path(__file__).resolve().parents[2]
        full = doctor(root)["required"]
        core = doctor(root, core=True)["required"]
        self.assertEqual(set(full) - set(core), {
            "uv", "MotionStudio/node_modules/@motion-canvas/core/package.json",
            "integrations/registry.json", "ManimSandbox/uv.lock",
        })
        self.assertIn("RemotionStudio/node_modules/remotion/package.json", core)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_empty_is_unknown(self):
        data = usage(self.root, ["pipeline.compare"])
        self.assertEqual(data["actions"]["pipeline.compare"]["status"], "unobserved")
        self.assertFalse(data["auto_retire"])
        self.assertFalse((self.root / "runtime").exists())

    def test_count_preserves_success_across_failure(self):
        for code in [0, 3]:
            with self.assertRaises(typer.Exit), track(self.root, "external.verify"):
                raise typer.Exit(code)
        row = usage(self.root, [])["actions"]["external.verify"]
        self.assertEqual((row["calls"],row["failures"],row["last_code"]), (2,1,3))
        self.assertIsNotNone(row["last_success"])
        self.assertEqual(row["status"], "last_call_failed")

    def test_idle_requires_history(self):
        with track(self.root, "pipeline.templates"):
            pass
        db = sqlite3.connect(self.root/"runtime/maintenance/usage.sqlite3")
        try:
            db.execute("update usage set last_call='2000-01-01T00:00:00+00:00'")
            db.commit()
        finally:
            db.close()
        self.assertEqual(usage(self.root, [])["actions"]["pipeline.templates"]["status"], "review_idle")

    def test_overlap_is_symmetric(self):
        matrix = overlap()
        for engine, row in matrix.items():
            for peer, shared in row["also_declared_by"].items():
                self.assertEqual(matrix[peer]["also_declared_by"][engine], shared)
