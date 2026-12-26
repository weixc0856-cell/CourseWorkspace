import sqlite3
import tempfile
import unittest
from pathlib import Path
from course_search import SCHEMA, refresh, find, revision


class SearchTest(unittest.TestCase):
    def test_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p = root/'lessons/a.md'
            p.parent.mkdir()
            db = sqlite3.connect(':memory:')
            db.executescript(SCHEMA)
            p.write_text('中文检索 EP-02',encoding='utf8')
            self.assertEqual(refresh(db,root),(1,0))
            self.assertEqual(refresh(db,root,True),(0,0))
            for term in ('中文','文检索','ep-02'):
                self.assertEqual(len(list(find(db,term,'lessons',2))),1)
            self.assertFalse(list(find(db,'中文','other',2)))
            p.write_text('New material',encoding='utf8')
            self.assertEqual(refresh(db,root),(1,0))
            self.assertFalse(list(find(db,'中文','',2)))
            p.unlink()
            self.assertEqual(refresh(db,root),(0,1))
            self.assertFalse(list(find(db,'material','',2)))
            self.assertEqual(revision(db,1)[1],['中文检索 EP-02'])
            p.write_text('Reappeared',encoding='utf8')
            self.assertEqual(refresh(db,root),(1,0))
            self.assertEqual(revision(db,2)[1],['New material'])
            db.close()


if __name__ == '__main__':
    unittest.main()
