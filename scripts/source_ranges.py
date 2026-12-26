"""Source ranges and research triage. No download, binding, rendering or release."""
import math
from fractions import Fraction
from source_timing import consumed
import subprocess

from media_review import digest, inside, read


def seconds(value):
    if type(value) not in (float, int) or not math.isfinite(value) or value < 0:
        raise ValueError("invalid seconds")
    return float(value)


def duration(path):
    raw = subprocess.check_output([
        "ffprobe", "-v", "error", "-protocol_whitelist", "file", "-select_streams",
        "v:0", "-show_entries", "stream=duration", "-of", "csv=p=0", str(path)
    ], timeout=30).strip()
    if raw == b"N/A":
        raw = subprocess.check_output([
            "ffprobe", "-v", "error", "-protocol_whitelist", "file",
            "-show_entries", "format=duration", "-of", "csv=p=0", str(path)
        ], timeout=30).strip()
    if not raw:
        raise ValueError(f"no video: {path}")
    return seconds(float(raw))


def index(db, lesson, report, shots, fps, probe=duration):
    if report["errors"] or not seconds(fps):
        raise ValueError("requires valid inventory and positive timeline fps")
    known = {}
    for asset in report["assets"]:
        for idx, start, end in asset["intervals"]:
            if idx in known:
                raise ValueError(f"duplicate shot: {idx}")
            known[idx] = (asset, start, end)
    db.execute("PRAGMA temp_store=MEMORY")
    db.execute("""CREATE TEMP TABLE source_ranges(
        idx INTEGER PRIMARY KEY, file TEXT, sha TEXT, url TEXT, first_frame INT,
        end_frame INT, in_s REAL, out_s REAL, duration_s REAL, status TEXT)""")
    durations = {}
    seen = set()
    for shot in shots:
        idx = shot["idx"]
        asset, start, end = known[idx]
        if idx in seen or (start, end) != (shot["start"], shot["end"]):
            raise ValueError("duplicate or stale timeline")
        seen.add(idx)
        path = inside(lesson, asset["file"])
        if path.suffix.lower() not in (".mp4", ".mov", ".webm", ".mkv", ".m4v"):
            continue
        sha = asset["sha256"]
        if sha not in durations:
            durations[sha] = seconds(probe(path))
        length = durations[sha]
        a = b = None
        state = "missing_in"
        if shot.get("source_in") is None and ("timing" in shot or shot.get("source_out") is not None):
            raise ValueError(f"timing without source in: {idx}")
        if shot.get("source_in") is not None:
            a = seconds(shot["source_in"])
            if a >= length:
                raise ValueError(f"source in exceeds duration: {idx}")
            if "timing" in shot:
                total = Fraction(str(a)) + consumed(end-start, fps, shot["timing"])
                if total > Fraction(str(length)):
                    raise ValueError(f"timed range exceeds source: {idx}")
                b = float(total)
                state = "computed"
                if shot.get("source_out") is not None:
                    declared = seconds(shot["source_out"])
                    if not a < declared <= length or abs(declared-b) > 1e-6:
                        raise ValueError(f"conflicting declared out: {idx}")
                    b = declared
                    state = "declared"
            elif shot.get("source_out") is not None:
                b = seconds(shot["source_out"])
                if not a < b <= length:
                    raise ValueError(f"invalid source out: {idx}")
                state = "declared"
            else:
                estimate = a + (end-start)/fps
                state = "estimate_1x" if estimate <= length else "check_retime"
                if estimate <= length:
                    b = estimate
        db.execute("INSERT INTO source_ranges VALUES(?,?,?,?,?,?,?,?,?,?)",
                   (idx, asset["file"], sha, asset.get("source") or asset.get("registry_source"),
                    start, end, a, b, length, state))
    if seen != set(known):
        raise ValueError("incomplete timeline")
    db.execute("CREATE INDEX temp.range_by_asset ON source_ranges(sha,in_s)")


def search(db, term):
    cursor = db.execute("""SELECT * FROM source_ranges WHERE
        instr(lower(file),lower(?)) OR instr(lower(coalesce(url,'')),lower(?))
        OR instr(sha,lower(?)) ORDER BY idx""", (term,)*3)
    names = [x[0] for x in cursor.description]
    return [dict(zip(names, row)) for row in cursor]


def triage(queue, lesson, report, shots_file, mapping=None):
    """Explicitly scoped crosswalk only. A receipt's existence never grants release."""
    if report["errors"]:
        raise ValueError("invalid inventory")
    known = {idx for asset in report["assets"] for idx, _, _ in asset["intervals"]}
    by_key = {(x["shot"], x["source_id"]):x for x in queue}
    if len(by_key) != len(queue):
        raise ValueError("ambiguous research keys")
    links = {}
    if mapping is not None:
        if mapping["lesson"] != lesson.name or mapping["timeline_sha256"] != digest(shots_file):
            raise ValueError("mapping scope or timeline mismatch")
        for item in mapping["rows"]:
            key = item["shot"], item["source_id"]
            ids = item["timeline_ids"]
            if (key not in by_key or key in links or not isinstance(ids,list) or not ids
                    or any(type(i) is not int or i not in known for i in ids)
                    or len(ids) != len(set(ids)) or not item["basis"].strip()):
                raise ValueError("invalid explicit mapping")
            links[key] = item
    for key, row in by_key.items():
        issues = []
        if key not in links:
            issues.append("no_mapping")
        if row["review"] == "metadata_only":
            issues.append("metadata_only")
        a, b = row.get("in_seconds"), row.get("out_seconds")
        if a is None or b is None:
            issues.append("missing_range")
        elif seconds(a) >= seconds(b):
            raise ValueError("invalid lead range")
        if not row.get("rights") or row["rights"] == "unknown":
            issues.append("rights_unknown")
        proof = row.get("permission_record")
        if not proof:
            issues.append("no_receipt")
        elif not isinstance(proof,dict) or not proof.get("file") or not proof.get("sha256"):
            issues.append("unverified_receipt")
        else:
            file = inside(lesson,proof["file"])
            if not file.is_file() or digest(file) != proof["sha256"]:
                issues.append("receipt_mismatch")
        row.update(mapping=links.get(key), issues=issues, release=False, human_review=True)
    return queue

def guard(root, lesson):
    """EP02 is a regression fixture only. Never create or repair its baseline."""
    if lesson.casefold() != "tulip-mania-v2":
        return None
    from media_review import baseline
    name = f"build/economic-stories/{lesson}/distribution-v6/review-only/baseline.json"
    path = inside(root, name)
    result = baseline(root, path)
    if result["checked"] != 25 or result["errors"]:
        raise ValueError(f"EP02 baseline mismatch: {result}")
    return result



def main():
    import argparse
    import json
    import sqlite3
    import sys
    from media_review import WORK, inventory, leads
    sys.path.insert(0, str(WORK / "CourseControl/src"))
    from course_control.platform.workspace_layout import content_root

    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["segments", "triage"])
    parser.add_argument("lesson")
    parser.add_argument("--shots", required=True)
    parser.add_argument("--fps", type=float)
    parser.add_argument("--query", default="")
    parser.add_argument("--mapping")
    parser.add_argument("--cache", action="store_true", help="opt-in shared derived segment index")
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()
    root = content_root(WORK).resolve()
    lesson = inside(root/"lessons", args.lesson)
    if lesson.name != args.lesson:
        parser.error("expected lesson slug")
    if args.cache and (args.stage != "segments" or lesson.name.casefold() in ("tulip-mania-v2", "south-sea-bubble-v2")):
        parser.error("cache requires a writable development case, not a regression fixture")
    checked = guard(root, lesson.name)
    shots = inside(lesson, args.shots)
    path = root/"runtime/course-search/catalog.sqlite3"
    result = dict(baseline=checked, stage=args.stage, lesson=lesson.name, timeline_sha256=digest(shots), release=False)
    db = sqlite3.connect(path.as_uri()+"?mode=ro", uri=True)
    try:
        report = inventory(db, lesson, shots)
        if report["errors"]:
            raise ValueError(str(report["errors"]))
        if args.stage == "segments":
            if not args.fps or args.mapping:
                parser.error("segments requires --fps and no mapping")
            if args.cache:
                from segment_cache import cached_segments
                tool = subprocess.check_output(["ffprobe","-version"], timeout=10).decode(errors="replace")
                cache_path = inside(root, "runtime/course-search/segment-cache.sqlite3")
                rows, hit = cached_segments(cache_path, lesson, report, shots, args.fps, tool, args.query)
                result["cache_hit"] = hit
            else:
                index(db, lesson, report, read(shots), args.fps)
                rows = search(db, args.query)
            pending = sum(x["status"] != "declared" for x in rows)
            result.update(fps=args.fps, segments=rows)
        else:
            if args.query or args.fps is not None:
                parser.error("triage takes no --query or --fps")
            records = read(lesson/"research/screen-leads.json")["records"]
            queue = leads(report, records)["leads"]
            if len(records) != len(queue):
                raise ValueError("duplicate lead, reconcile rights before triage")
            for row, raw in zip(queue, records):
                for field in ("in_seconds", "out_seconds", "rights", "permission_record"):
                    row[field] = raw.get(field)
            mapping = read(inside(lesson,args.mapping)) if args.mapping else None
            rows = triage(queue, lesson, report, shots, mapping)
            pending = sum(bool(x["issues"]) for x in rows)
            result.update(candidates=rows)
    finally:
        db.close()
    if digest(shots) != result["timeline_sha256"]:
        raise ValueError("timeline changed during check")
    result.update(count=len(rows), pending=pending)
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    return 2 if args.strict and (pending or not rows) else 0


if __name__ == "__main__":
    raise SystemExit(main())
