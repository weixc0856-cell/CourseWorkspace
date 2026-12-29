import argparse
import subprocess
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts import course_pipeline as pipeline


class CleanupTest(unittest.TestCase):
    def test_inventory_includes_clean_tracked_and_untracked_paths(self):
        root = self.build.parent
        def git(*args):
            subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)
        git("init")
        (root / ".gitignore").write_text("*.tmp\n")
        (root / "old clip.MP4").touch()
        git("add", "-f", "old clip.MP4")
        git("-c", "user.name=test", "-c", "user.email=test@example.org",
            "-c", "commit.gpgSign=false", "commit", "-m", "fixture")
        (root / "new.wav").touch()
        (root / "ignored.tmp").touch()
        paths = pipeline.git_inventory(root)
        self.assertIn("old clip.MP4", paths)
        self.assertIn("new.wav", paths)
        self.assertNotIn("ignored.tmp", paths)

    def test_status_does_not_create_junction_or_scan_storage(self):
        root = self.build.parent
        self.seed("protected")
        with patch("builtins.print"), \
             patch.object(pipeline, "get_workspace_root", return_value=root), \
             patch.object(pipeline, "get_content_root", return_value=root), \
             patch.object(pipeline, "repo_root_audit", return_value=[]), \
             patch.object(pipeline, "git_inventory", return_value=[]), \
             patch.object(Path, "rglob", side_effect=AssertionError("unexpected scan")):
            pipeline.cmd_status(argparse.Namespace(course="fixture"))
        self.assertFalse((root / "content_data").exists())

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve()
        self.build = root / "build"
        mock = patch.object(pipeline, "get_content_root", return_value=root)
        mock.start()
        self.addCleanup(mock.stop)

    def seed(self, sub):
        marker = self.build / sub / "source.py"
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text("sentinel")
        return marker

    def test_only_whitelisted_caches(self):
        protected = ["t0-00-preface", "t1-03-a", "t2-08-expanded", "t2-19-test",
                     "aero-ch1-s1-1-poc", *pipeline.PROTECTED_BUILD_DIRS, "unknown", "_shared/other"]
        for name in protected[:5]:
            self.assertRegex(name, pipeline.HISTORICAL)
        keep = [self.seed(name) for name in protected]
        caches = [self.seed(name) for name in pipeline.CACHE_DIRS]
        pipeline.cmd_clean_build(argparse.Namespace(dry_run=True))
        self.assertTrue(all(p.exists() for p in caches))
        pipeline.cmd_clean_build(argparse.Namespace(dry_run=False))
        self.assertTrue(all(p.read_text() == "sentinel" for p in keep))
        self.assertTrue(all(p.parent.is_dir() and not p.exists() for p in caches))

    def test_redirect_in_either_direction(self):
        src = self.seed("t2-19-test").parent
        cache = self.seed("_logs").parent
        original = Path.resolve
        for a, b in [(src, cache), (cache, src)]:
            with patch.object(Path, "resolve", lambda p: b if p == a else original(p)):
                pipeline.cmd_clean_build(argparse.Namespace(dry_run=False))
            self.assertTrue((src / "source.py").exists())
            self.assertTrue((cache / "source.py").exists())
