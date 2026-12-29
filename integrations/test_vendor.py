import tempfile
import unittest
from pathlib import Path

import vendor
import style_center


class StyleCenterTests(unittest.TestCase):
    def test_unverified_preview_is_never_embedded(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(style_center.preview(root), "")
            folder = root / f"preview-{style_center.PREVIEW}-fake"
            folder.mkdir()
            (folder / "check.mp4").write_bytes(b"not the verified video")
            self.assertEqual(style_center.preview(root), "")

    def test_wrong_style_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "styles" / "first"
            folder.mkdir(parents=True)
            (folder / "style.json").write_text('{"id":"second"}')
            with self.assertRaisesRegex(ValueError, "Invalid style ID"):
                style_center.catalogue(Path(tmp))

    def test_incomplete_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "Expected 133"):
                style_center.catalogue(Path(tmp))


class RegistryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        def git(*args):
            return vendor.run(self.root, 'git', *args)
        git('init', '-q')
        self.file = self.root / 'entry.js'
        self.file.write_text('Math.random()')
        git('add', 'entry.js')
        git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid',
            '-c', 'commit.gpgsign=false', 'commit', '-qm', 'fixture')
        self.spec = dict(commit=git('rev-parse', 'HEAD'), license='entry.js',
                         entries={'test': 'entry.js'})

    def test_wrong_commit(self):
        with self.assertRaisesRegex(ValueError, 'HEAD'):
            vendor.verify(self.root, dict(self.spec, commit='0'*40))

    def test_changed_file(self):
        self.file.write_text('changed')
        with self.assertRaisesRegex(ValueError, 'local changes'):
            vendor.verify(self.root, self.spec)

    def test_missing_entry(self):
        with self.assertRaisesRegex(ValueError, 'missing tracked'):
            vendor.verify(self.root, dict(self.spec, entries={'test':'missing'}))

    def test_inventory(self):
        self.assertEqual(vendor.verify(self.root, self.spec), 1)
        self.assertEqual(vendor.audit(self.root, self.spec)['hints']['clock_or_random'], ['entry.js'])


if __name__ == '__main__':
    unittest.main()
