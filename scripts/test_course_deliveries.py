import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
import zipfile

import course_deliveries
import course_search
from documentary_package import package


class DeliveryTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.db.executescript(course_search.SCHEMA)
        self.stage = self.root/'build/demo/distribution-v2/EP02'
        (self.stage/'docs').mkdir(parents=True)
        files = ['EP02.clean.mp4','EP02.en.burned.mp4','EP02.en.srt','EP02.en.vtt',
                 'QA.json','index.html','docs/CHECKLIST.md']
        sha = hashlib.sha256(b'abc').hexdigest()
        for f in files:
            (self.stage/f).write_bytes(b'abc')
        (self.stage/'SHA256SUMS.txt').write_text(''.join(sha+'  '+f+'\n' for f in files))

    def test_staging_and_revisions(self):
        (self.root/'lessons/demo').mkdir(parents=True)
        page = self.root/'lessons/demo/content.md'
        page.write_text('unique')
        course_search.refresh(self.db,self.root)
        path = page.parent/'distribution-v2'
        path.mkdir()
        (path/'copy.md').write_text('unique')
        self.assertEqual(course_search.refresh(self.db,self.root),(0,0))
        self.assertEqual(len(list(course_search.find(self.db,'unique','',5))),1)

    def test_delivery(self):
        package(self.root,'demo','EP02','v2')
        dest = self.root/'deliver/demo'
        with zipfile.ZipFile(dest/'EP02-v2-review.zip') as z:
            self.assertEqual(z.read('demo/final/master.mp4'),b'abc')
        with self.assertRaises(ValueError):
            package(self.root,'demo','EP02','v2')
        def health():
            course_deliveries.sync(self.db,self.root,True)
            return self.db.execute("SELECT health FROM delivery_files WHERE path='deliver/demo/final/master.mp4'").fetchone()
        self.assertEqual(health(),('verified',))
        p = dest/'final/master.mp4'
        p.write_bytes(b'xyz')
        self.assertEqual(health(),('hash_mismatch',))
        p.unlink()
        self.assertEqual(health(),('missing',))
        (dest/'manifest.json').unlink()
        self.assertIsNone(health())

    def test_bad_package(self):
        (self.stage/'EP02.clean.mp4').write_bytes(b'changed')
        for slug in ('../demo','demo'):
            with self.assertRaises(ValueError):
                package(self.root,slug,'EP02','v2')
        self.assertFalse((self.root/'deliver/demo').exists())
