"""Local course search. Run sync explicitly after edits. All other commands read the last index."""
import argparse
import course_links
import course_deliveries
import difflib
import hashlib
import os
import re
import sqlite3
import sys
import zlib
from pathlib import Path

WORK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WORK / "CourseControl/src"))
from course_control.platform.workspace_layout import content_root

SCHEMA = """
CREATE TABLE IF NOT EXISTS files(
 id INTEGER PRIMARY KEY, path TEXT UNIQUE, stamp TEXT, current_rev INTEGER);
CREATE TABLE IF NOT EXISTS revisions(
 id INTEGER PRIMARY KEY, file_id INTEGER REFERENCES files(id),
 observed TEXT DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
 sha256 TEXT, body BLOB);
CREATE INDEX IF NOT EXISTS by_file ON revisions(file_id,id);
CREATE VIRTUAL TABLE IF NOT EXISTS search USING fts5(path,body,tokenize='trigram',columnsize=1);
CREATE VIEW IF NOT EXISTS current_files AS
 SELECT f.path,r.id,r.observed,r.sha256 FROM files f JOIN revisions r ON f.current_rev=r.id;
"""


def sources(root):
    catalog = root/'asset-library/catalog.json'
    if catalog.is_file() and catalog.resolve().is_relative_to(root.resolve()):
        yield catalog
    for folder in ('projects','runtime/course-content','lessons','imports/research','knowledge'):
        base = root / folder
        if not base.is_dir():
            continue
        excluded = {'node_modules','raw','pristine','build','cache','original','.git'}
        for directory, dirs, names in os.walk(base):
            here = Path(directory)
            dirs.sort()
            names.sort()
            dirs[:] = [d for d in dirs if d not in excluded and not d.startswith('.')
                       and not (here/d).is_symlink()
                       and not (folder == 'lessons' and (d.startswith('distribution-v')
                                or (d in ('parts','media') and here.name.startswith('episode-v'))))]
            if folder == 'knowledge' and 'pages' not in here.relative_to(base).parts:
                if here != base:
                    dirs[:] = [d for d in dirs if d == 'pages']
                continue
            for name in names:
                p = here/name
                if name.startswith('.') or p.suffix.lower() not in {'.md','.yaml','.yml','.json','.srt','.vtt','.txt','.csv','.jsonl'}:
                    continue
                if p.is_file() and p.resolve().is_relative_to(root.resolve()):
                    yield p


def refresh(db, root, verify=False):
    updated = 0
    with db:
        db.execute('BEGIN IMMEDIATE')
        old = {path:(i,stamp,digest) for i,path,stamp,digest in db.execute(
            'SELECT f.id,path,stamp,sha256 FROM files f JOIN revisions r ON current_rev=r.id')}
        for p in sources(root):
            path = p.relative_to(root).as_posix()
            st = p.stat()
            stamp = f'{st.st_mtime_ns}-{st.st_size}'
            i, prior, digest = old.pop(path,(None,None,None))
            if stamp == prior and not verify:
                continue
            raw = p.read_bytes()
            sha = hashlib.sha256(raw).hexdigest()
            if sha == digest:
                db.execute('UPDATE files SET stamp=? WHERE id=?',(stamp,i))
                continue
            try:
                body = raw.decode('utf-16' if raw.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig')
            except UnicodeError:
                body = raw.decode('gb18030',errors='replace')
            if i is None:
                db.execute('INSERT OR IGNORE INTO files(path) VALUES(?)',(path,))
                i = db.execute('SELECT id FROM files WHERE path=?',(path,)).fetchone()[0]
            rev = db.execute('INSERT INTO revisions(file_id,sha256,body) VALUES(?,?,?)',
                             (i,sha,zlib.compress(body.encode()))).lastrowid
            db.execute('UPDATE files SET stamp=?,current_rev=? WHERE id=?',(stamp,rev,i))
            db.execute('DELETE FROM search WHERE rowid=?',(i,))
            db.execute('INSERT INTO search(rowid,path,body) VALUES(?,?,?)',(i,path,body))
            updated += 1
        removed = 0
        for path,(i,_,_) in old.items():
            # Never retire documents merely because a drive or tree is unavailable.
            excluded = re.match(r'^lessons/[^/]+/(distribution-v[^/]+/|episode-v[^/]+/(parts|media)/)', path)
            if not (root/path.split('/')[0]).is_dir() or ((root/path).exists() and not excluded):
                continue
            db.execute('DELETE FROM search WHERE rowid=?',(i,))
            db.execute('UPDATE files SET current_rev=NULL WHERE id=?',(i,))
            removed += 1
    return updated, removed


def find(db, term, scope, limit):
    sql = """SELECT search.path,search.body,current_rev FROM search
             JOIN files f ON f.id=search.rowid WHERE instr(lower(search.path),lower(?))>0 """
    args = [scope]
    if len(term)>=3:
        sql += 'AND search MATCH ? ORDER BY rank,search.path'
        args.append('"'+term.replace('"','""')+'"')
    else:
        sql += 'AND (instr(lower(search.body),lower(?)) OR instr(lower(search.path),lower(?))) ORDER BY search.path'
        args.extend([term,term])
    yield from db.execute(sql+' LIMIT ?',(*args,limit))


def revision(db, rid):
    row = db.execute('SELECT path,body FROM revisions r JOIN files f ON f.id=file_id WHERE r.id=?',(rid,)).fetchone()
    if not row:
        raise SystemExit(f'Unknown revision {rid}')
    return row[0],zlib.decompress(row[1]).decode().splitlines()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['sync','find','history','show','diff','assets','trace','vault','outputs'])
    parser.add_argument('value',nargs='?',default='')
    parser.add_argument('other',nargs='?',type=int)
    parser.add_argument('--scope',default='',help='relative path substring')
    parser.add_argument('--limit',type=int,default=10)
    parser.add_argument('--verify',action='store_true',help='sync: rehash all sources; assets: verify matched files')
    parser.add_argument('--past',action='store_true',help='include archived records')
    a = parser.parse_args()
    if a.limit<1 or (a.action=='find' and not a.value.strip()):
        parser.error('provide a search term and positive limit')
    root = content_root(WORK)
    path = root/'runtime/course-search/catalog.sqlite3'
    if a.action == 'sync':
        if not (root/'lessons').is_dir():
            parser.error('content root unavailable')
        path.parent.mkdir(parents=True,exist_ok=True)
        db = sqlite3.connect(path,timeout=60)
        db.execute('PRAGMA journal_mode=WAL')
        db.executescript(SCHEMA)
        changed,removed = refresh(db,root,a.verify)
        course_deliveries.sync(db,root,a.verify)
        course_links.update(db)
    else:
        if not path.is_file():
            parser.error('No course index. Run course_search.py sync first')
        db = sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True,timeout=60)
        db.execute('BEGIN')
    if a.action=='outputs':
        course_deliveries.report(db,root,a)
    elif a.action in ('assets','trace','vault'):
        course_links.report(db,root,a)
    elif a.action=='sync':
        print('delivery files', db.execute('SELECT count(*) FROM delivery_files').fetchone()[0],
              'issues', db.execute("SELECT count(*) FROM delivery_files WHERE health NOT IN ('present','verified')").fetchone()[0])
        print(path, 'current',db.execute('SELECT count(*) FROM current_files').fetchone()[0],
              'updated',changed,'removed',removed,'integrity',db.execute('PRAGMA quick_check').fetchone()[0])
    elif a.action=='history':
        for row in db.execute("""SELECT r.id,observed,path,substr(sha256,1,12),
          CASE WHEN current_rev=r.id THEN 'current' ELSE 'past' END FROM revisions r
          JOIN files f ON f.id=file_id WHERE instr(lower(path),lower(?)) ORDER BY r.id DESC LIMIT ?""",
          (a.value,a.limit)):
            print(*row)
    elif a.action in ('show','diff'):
        if not a.value.isdigit() or (a.action=='diff' and not a.other):
            parser.error('provide revision ID(s)')
        name,lines = revision(db,int(a.value))
        if a.action=='diff':
            other,new = revision(db,a.other)
            lines = difflib.unified_diff(lines,new,name,other,lineterm='')
        print(*lines,sep='\n')
    else:
        hits = 0
        for name,body,rid in find(db,a.value,a.scope,a.limit):
            hits += 1
            m = re.search(re.escape(a.value),body,re.I)
            line = body.count('\n',0,m.start())+1 if m else 1
            print(f'[{rid}] {root/name}:{line}')
            print(' ',body[max(0,m.start()-65):m.end()+115].replace('\r','').replace('\n',' ') if m else '(path)')
        if not hits:
            print('No matches')
    db.close()


if __name__=='__main__':
    main()
