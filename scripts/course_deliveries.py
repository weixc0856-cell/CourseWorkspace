"""Manifest-backed delivery lookup, independent of lesson full-text search."""
import hashlib
import json
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS delivery_files(
 slug TEXT NOT NULL, episode TEXT NOT NULL, version TEXT NOT NULL,
 status TEXT NOT NULL, path TEXT PRIMARY KEY, bytes INTEGER NOT NULL,
 sha256 TEXT NOT NULL, health TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS delivery_slug ON delivery_files(slug,version);
CREATE INDEX IF NOT EXISTS delivery_episode ON delivery_files(episode,slug);
CREATE INDEX IF NOT EXISTS delivery_hash ON delivery_files(sha256) WHERE sha256<>'';
"""


def inventory(root, verify):
    base = root/'deliver'
    manifests = [p for p in base.glob('*/manifest.json') if p.parent.resolve() == base.resolve()/p.parent.name]
    for series in ('economic-stories', 'automotive-aerodynamics', 'ai-physics-system-engineering', '_experiments'):
        folder = base/series
        if folder.resolve() == base.resolve()/series:
            manifests.extend(folder.glob('*/manifest.json'))
    for manifest in sorted(manifests):
        folder = manifest.parent
        if not manifest.resolve().is_relative_to(base.resolve()):
            continue
        data = json.loads(manifest.read_text('utf-8-sig'))
        if not isinstance(data, dict) or not isinstance(data.get('files'), list):
            continue
        if not all(k in data for k in ('slug','episode','version','status')):
            continue
        if data['slug'] != folder.name:
            raise ValueError(f'Wrong slug: {manifest}')
        entries = list(data['files'])
        for p in [manifest, folder/'SHA256SUMS.txt', *folder.glob('*.zip')]:
            if p.is_file():
                entries.append(dict(path=p.name, bytes=p.stat().st_size, sha256=''))
        for item in entries:
            path = folder/item['path']
            if not path.resolve().is_relative_to(folder.resolve()) or '..' in path.parts:
                raise ValueError(f'Unsafe manifest path: {path}')
            sha = item['sha256']
            health = 'present'
            if not path.is_file():
                health = 'missing'
            elif path.stat().st_size != item['bytes']:
                health = 'size_mismatch'
            elif verify and sha:
                with path.open('rb') as f:
                    health = 'verified' if hashlib.file_digest(f, 'sha256').hexdigest() == sha else 'hash_mismatch'
            yield (folder.name, data['episode'], data['version'], data['status'],
                   path.relative_to(root).as_posix(), item['bytes'], sha, health)


def sync(db, root, verify=False):
    db.executescript(SCHEMA)
    if not (root/'deliver').is_dir():
        return
    with db:
        db.execute('BEGIN IMMEDIATE')
        old = {row[4]:row for row in db.execute('SELECT * FROM delivery_files')}
        for row in inventory(root, verify):
            if old.pop(row[4], None) != row:
                db.execute('INSERT OR REPLACE INTO delivery_files VALUES(?,?,?,?,?,?,?,?)', row)
        db.executemany('DELETE FROM delivery_files WHERE path=?', [(p,) for p in old])


def report(db, root, args):
    query = """SELECT episode,version,status,health,path FROM delivery_files
               WHERE (episode=? OR slug=? OR instr(lower(path),lower(?))>0)
               AND instr(lower(path),lower(?))>0
               ORDER BY path NOT LIKE '%/index.html',path NOT LIKE '%/final/%',path LIMIT ?"""
    for ep, version, status, health, name in db.execute(query, (
            args.value.upper(), args.value, args.value, args.scope, args.limit)):
        print(ep, version, status, health, root/name)
