import tempfile
import unittest
from pathlib import Path

import vendor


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
