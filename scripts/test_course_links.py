import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

import course_links
from course_search import SCHEMA,refresh


class ProvenanceTest(unittest.TestCase):
    def test_versions(self):
        db=sqlite3.connect(':memory:')
        db.executescript(SCHEMA)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            path=root/'lessons/demo/research/v1.json'
            path.parent.mkdir(parents=True)
            for source in ['a','bb']:
                path.write_text(json.dumps(dict(sources=[dict(id=source)], evidence=[dict(id='Q',source=source)])))
                refresh(db,root)
                course_links.update(db)
                course_links.update(db)
            self.assertEqual(db.execute('SELECT source,active FROM provenance ORDER BY rev').fetchall(),[('a',0),('bb',1)])
            path.unlink()
            refresh(db,root)
            self.assertEqual(db.execute('SELECT sum(active) FROM provenance').fetchone()[0],0)
        db.close()

    def test_evidence(self):
        data=dict(topic_id='test',claims=[dict(id='one',review_status='pending',evidence=[
            dict(source_id='A',role='supporting'),dict(source_id='B',role='opposing')])])
        rows=list(course_links.records('imports/research/test/knowledge_ir.claims.json',data))
        self.assertEqual([r[2] for r in rows],['A','B'])
        self.assertEqual(rows[1][-1]['evidence']['role'],'opposing')
        self.assertEqual(rows[0][-1]['review_status'],'pending')


if __name__=='__main__':
    unittest.main()
