"""Revision-scoped research and asset links. The upstream vault is read only."""
import hashlib
import json
import os
from pathlib import Path
import sys
import zlib

SCHEMA = """
CREATE TABLE IF NOT EXISTS links(
 rev INTEGER, kind TEXT, topic TEXT, source TEXT, item TEXT, detail TEXT);
CREATE INDEX IF NOT EXISTS links_source_kind ON links(source,kind,rev);
CREATE INDEX IF NOT EXISTS links_rev ON links(rev);
CREATE INDEX IF NOT EXISTS links_source ON links(topic,source);
CREATE TABLE IF NOT EXISTS linked(rev INTEGER PRIMARY KEY);
CREATE VIEW IF NOT EXISTS provenance AS
 SELECT l.*,f.path,r.observed,(f.current_rev IS r.id) AS active
 FROM links l JOIN revisions r ON l.rev=r.id JOIN files f ON r.file_id=f.id;
"""


def records(path, data):
    lesson = path.split('/')[1] if path.startswith('lessons/') else ''
    if path == 'asset-library/catalog.json' or path.endswith('/assets.json'):
        for a in data if isinstance(data,list) else []:
            if isinstance(a,dict) and (a.get('file') or a.get('id')):
                yield 'asset',lesson,a.get('sha256',''),a.get('id') or a['file'],a
    elif isinstance(data,dict) and path.endswith('/knowledge_ir.claims.json'):
        for c in data.get('claims',[]):
            for e in c.get('evidence') or [{}]:
                yield 'claim',data['topic_id'],e.get('source_id',''),c['id'],{
                    **{k:v for k,v in c.items() if k!='evidence'},'evidence':e}
    elif isinstance(data,dict) and '/research/' in path and lesson:
        src = {s['id']:s for s in data.get('sources',[]) if isinstance(s,dict) and 'id' in s}
        for group in data.values():
            if isinstance(group,list):
                for e in group:
                    if isinstance(e,dict) and str(e.get('source')) in src:
                        yield 'local',lesson,e['source'],e.get('id',''),dict(e,reference=src[e['source']])


def update(db):
    db.executescript(SCHEMA)
    with db:
        db.execute('BEGIN IMMEDIATE')
        for rev,path,blob in db.execute("""SELECT r.id,path,body FROM revisions r
          JOIN files f ON f.id=r.file_id LEFT JOIN linked t ON t.rev=r.id
          WHERE t.rev IS NULL AND (path='asset-library/catalog.json' OR path LIKE '%/assets.json'
          OR path LIKE '%/knowledge_ir.claims.json' OR path LIKE 'lessons/%/research/v%.json')""").fetchall():
            try:
                rows = list(records(path,json.loads(zlib.decompress(blob))))
                db.executemany('INSERT INTO links VALUES(?,?,?,?,?,?)',
                    [(rev,k,t,s,i,json.dumps(d,ensure_ascii=False)) for k,t,s,i,d in rows])
            except (ValueError,TypeError,KeyError,AttributeError) as err:
                print('Cannot link',path,err,file=sys.stderr)
                continue
            db.execute('INSERT INTO linked VALUES(?)',(rev,))


def vault(topic):
    base = Path(os.environ.get('OSINT_RESEARCH_ROOT',Path(__file__).resolve().parents[-1] / 'ResearchVault'))/'projects'
    matches = [p for p in base.glob('*/*') if p.name==topic and p.resolve().is_relative_to(base.resolve())]
    if len(matches)!=1:
        return {},'Vault missing or ambiguous'
    folder = matches[0]
    try:
        def read(name):
            return json.loads((folder/name).read_text(encoding='utf-8-sig'))
        sources = {s['source_id']:s for s in read('02_sources/sources.json')}
        manifest = read('07_handoff/handoff_manifest.json')
        if manifest['topic_id'] != topic:
            return {},'Vault topic mismatch'
        return sources,f"{folder} | sources={len(sources)} | manifest={manifest['counts']}"
    except (OSError,ValueError,TypeError,KeyError) as err:
        return {},str(err)


def report(db,root,a):
    if a.action=='vault':
        print(vault(a.value)[1])
        row = db.execute('SELECT id FROM current_files WHERE path=?',
            ('imports/research/'+a.value+'/export_manifest.json',)).fetchone()
        print('Course export manifest',row or 'missing')
        return
    assets = a.action=='assets'
    sql = """SELECT rev,kind,topic,source,item,detail,path,active FROM provenance
      WHERE (kind='asset')=? AND (active OR ?) AND instr(lower(path),lower(?))
      AND instr(lower(topic||' '||source||' '||item||' '||detail||' '||path),lower(?))
      ORDER BY active DESC,(path LIKE 'lessons/%') DESC,rev DESC,item,path,kind,topic,source,detail LIMIT ?"""
    found = set()
    cached = {}
    for rev,k,t,s,i,detail,path,active in db.execute(sql,(assets,a.past,a.scope,a.value,a.limit)):
        d = json.loads(detail)
        key=(k,t,s,i,detail)
        if active and not assets and key in found:
            print('  same record',rev,path)
            continue
        if assets:
            file = Path(d['path']) if path=='asset-library/catalog.json' else root/Path(path).parent/d['file']
            status = 'indexed, not verified' if active else 'historical metadata'
            if active and a.verify:
                status = 'missing or external'
                if file.resolve().is_relative_to(root.resolve()) and file.is_file():
                    status = 'exists'
                    if s and a.verify:
                        status = 'SHA256 OK' if hashlib.sha256(file.read_bytes()).hexdigest()==s else 'SHA256 MISMATCH'
            print(f'[{rev}] {path} | {i} {d.get("name","")} | {status}',file,
                  d.get('license') or d.get('rights') or 'rights unknown',s)
            if active and len(i)>=3:
                # Relative filenames are local to their own lesson.
                prefix = 'lessons/' + (t+'/' if t else '')
                for ref, rid in db.execute("""SELECT search.path,current_rev FROM search
                    JOIN files f ON f.id=search.rowid WHERE search MATCH ?
                    AND instr(search.path,?)=1 AND search.path<>? AND instr(search.body,?)>0 ORDER BY search.path LIMIT 10""",
                    ('body:"'+i.replace('"','""')+'"',prefix,path,i)):
                    print('  text reference:',rid,ref)
            if active and s:
                for other, in db.execute("SELECT DISTINCT path FROM provenance WHERE active AND kind='asset' AND source=? AND path<>? ORDER BY path",(s,path)):
                    print('  same declared hash:',other)
        else:
            print(f'[{rev}]',path,'on-disk' if active else 'past',t,s,i)
            if k=='claim':
                if t not in cached:
                    cached[t]=vault(t)[0] if a.verify else {}
                ref=cached[t].get(s,{})
                e=d['evidence']
                print('  live vault' if ref else ('  export only' if a.verify else '  indexed'),d.get('verification'),d.get('review_status'),e.get('role'),e.get('independence_group_id'),
                      e.get('locator'),ref.get('url') or ref.get('title') or ('no live source link' if a.verify else 'live source unchecked'))
            else:
                print('  course evidence',d.get('access_level'),d.get('page'),d['reference'].get('url'),d.get('access_note',''))
            print(' ',d.get('statement',''))
        found.add(key)
    if not found:
        print('No matches')
