"""Opt-in derived SQLite index. The canonical asset catalog stays read-only."""
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3

from media_review import digest
from source_ranges import index, search


def fingerprint(data):
    raw = json.dumps(data, sort_keys=True, allow_nan=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


def cached_segments(cache_path, lesson, report, timeline, fps, tool, query="", probe=None):
    if report["errors"]:
        raise ValueError("invalid inventory")
    algorithm = [digest(Path(__file__).with_name(name)) for name in
                 ("source_ranges.py","source_timing.py","segment_cache.py")]
    # One current snapshot per timeline path, regardless of the search term.
    scope = (lesson.name, timeline.relative_to(lesson).as_posix())
    raw = timeline.read_bytes()
    stamp = fingerprint([scope, hashlib.sha256(raw).hexdigest(), report, fps, tool, algorithm])
    with closing(sqlite3.connect(cache_path, timeout=10)) as cache:
        cache.executescript("""
        CREATE TABLE IF NOT EXISTS snapshots(
          lesson TEXT, timeline TEXT, stamp TEXT, checksum TEXT,
          PRIMARY KEY(lesson,timeline));
        CREATE TABLE IF NOT EXISTS segments(
          lesson TEXT, timeline TEXT, idx INTEGER, sha TEXT, in_s REAL, payload TEXT,
          PRIMARY KEY(lesson,timeline,idx));
        CREATE INDEX IF NOT EXISTS asset_usage ON segments(sha,in_s);
        """)
        cache.execute("BEGIN")
        stored = cache.execute("SELECT stamp,checksum FROM snapshots WHERE lesson=? AND timeline=?",scope).fetchone()
        rows = []
        if stored and stored[0] == stamp:
            rows = [json.loads(x[0]) for x in cache.execute(
                "SELECT payload FROM segments WHERE lesson=? AND timeline=? ORDER BY idx",scope)]
        hit = stored == (stamp, fingerprint(rows))
        cache.rollback()
        if not hit:
            with closing(sqlite3.connect(":memory:")) as temp:
                index(temp, lesson, report, json.loads(raw.decode("utf-8-sig")), fps,
                      **({} if probe is None else {"probe":probe}))
                rows = search(temp, "")
            if timeline.read_bytes() != raw:
                raise ValueError("timeline changed while indexing")
            with cache:
                cache.execute("DELETE FROM segments WHERE lesson=? AND timeline=?",scope)
                cache.executemany("INSERT INTO segments VALUES(?,?,?,?,?,?)",
                    [(*scope,x["idx"],x["sha"],x["in_s"],json.dumps(x,allow_nan=False)) for x in rows])
                cache.execute("INSERT OR REPLACE INTO snapshots VALUES(?,?,?,?)",(*scope,stamp,fingerprint(rows)))
    term = query.lower()
    return [r for r in rows if any(term in (r[k] or "").lower() for k in ("file","sha","url"))], hit
