"""Read-only production checks. JSON to stdout, no rendering or catalog refresh."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

WORK = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inside(root, name):
    path = (root / name).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError(f"outside root: {name}")
    return path


def baseline(root, path):
    values = read(path)
    if not isinstance(values, dict) or not values:
        raise ValueError("missing baseline entries")
    changed = []
    for name, expected in values.items():
        file = inside(root, name)
        if not file.is_file() or digest(file) != expected:
            changed.append(name)
    return {"checked": len(values), "errors": changed}


def inventory(db, lesson, shots):
    sql = """SELECT detail FROM provenance
             WHERE active=1 AND kind='asset' AND path=?"""
    rows = [json.loads(x[0]) for x in db.execute(sql, (f"lessons/{lesson.name}/assets.json",))]
    if not rows:
        raise ValueError("no active assets in catalog")
    canonical = lambda a: sorted(json.dumps(x, sort_keys=True) for x in a)
    if canonical(rows) != canonical(read(lesson / "assets.json")):
        raise ValueError("catalog differs from assets.json")
    registry = {}
    if shots and shots.with_name("registry.json").is_file():
        primary = {inside(lesson, x["file"]): x for x in rows}
        for key, data in read(shots.with_name("registry.json")).items():
            file = inside(lesson, shots.relative_to(lesson).parent / key)
            if file in registry:
                raise ValueError(f"duplicate registry path: {key}")
            registry[file] = data
            if file in primary:
                if primary[file]["sha256"] != data["sha256"]:
                    raise ValueError(f"manifest conflict: {key}")
            else:
                rows.append(dict(file=file.relative_to(lesson).as_posix(),
                                 sha256=data["sha256"], source=data["url"]))
    assets, groups, errors = {}, {}, []
    for row in rows:
        name = row["file"]
        file = inside(lesson, name)
        if file in assets:
            raise ValueError(f"duplicate path: {name}")
        sha = digest(file) if file.is_file() else None
        if not sha or sha != row.get("sha256"):
            errors.append(name)
        else:
            groups.setdefault(sha, []).append(name)
        source = row.get("source") or ""
        assets[file] = dict(file=name, sha256=sha, source=source,
                            registry_source=registry.get(file, {}).get("url"),
                            generated_marker=source.lower().startswith(("local:ai", "imagegen", "ai:")),
                            rights_note=row.get("rights"), intervals=[])
    unmatched = []
    if shots:
        for shot in read(shots):
            path = inside(lesson, shots.relative_to(lesson).parent / shot["src"])
            if path not in assets:
                unmatched.append(shot["idx"])
                continue
            if not 0 <= shot["start"] < shot["end"]:
                raise ValueError("invalid interval")
            assets[path]["intervals"].append([shot["idx"], shot["start"], shot["end"]])
    for file, entry in registry.items():
        if sorted(entry["shots"]) != sorted(i[0] for i in assets[file]["intervals"]):
            errors.append("registry shots: " + assets[file]["file"])
    if unmatched:
        errors.append("unmapped shot IDs")
    return dict(assets=list(assets.values()), errors=errors, outside_manifest=unmatched,
                duplicates=[sorted(g) for g in groups.values() if len(g)>1])


def observations(report, path):
    lookup = {}
    for asset in report["assets"]:
        for idx, start, end in asset["intervals"]:
            key = (str(idx), Path(asset["file"]).name)
            if key in lookup:
                raise ValueError("ambiguous shot")
            lookup[key] = asset, start, end
    with path.open(encoding="utf-8-sig") as stream:
        for row in csv.DictReader(stream):
            if row["shot"] == "opening":
                report.setdefault("opening_not_in_shots", []).append(row)
                continue
            asset, start, end = lookup[row["shot"], row["file"]]
            a, b = map(int, row["frames_exclusive"].split("–"))
            if not start <= a < b <= end:
                raise ValueError("observation outside shot")
            asset.setdefault("observations", []).append(row)
            if row["review"] == "AI":
                asset["generated_marker"] = True


def leads(report, records):
    if report["errors"]:
        raise ValueError("asset check failed")
    queue = {}
    for item in records:
        key = (item["shot"], item["url"])
        if not all(key) or not item["look_for"].strip():
            raise ValueError("incomplete lead")
        row = dict(shot=key[0], url=key[1], need=item["look_for"], review=item["review"],
                   source_id=item["source_id"], release=False)
        if key in queue and queue[key] != row:
            raise ValueError("conflicting lead")
        queue[key] = row
    return {"leads":list(queue.values()), "errors":[]}


def main():
    sys.path.insert(0, str(WORK / "CourseControl/src"))
    from course_control.platform.workspace_layout import content_root
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["inventory", "leads", "baseline"])
    parser.add_argument("lesson")
    parser.add_argument("--shots")
    parser.add_argument("--observations")
    parser.add_argument("--baseline")
    args = parser.parse_args()
    root = content_root(WORK).resolve()
    if Path(args.lesson).name != args.lesson or args.lesson in ("", ".", ".."):
        parser.error("expected lesson slug")
    lesson = inside(root / "lessons", args.lesson)
    if args.stage == "baseline":
        if not args.baseline:
            parser.error("--baseline required")
        report = baseline(root, inside(root, args.baseline))
    else:
        path = root / "runtime/course-search/catalog.sqlite3"
        db = sqlite3.connect(path.as_uri()+"?mode=ro", uri=True)
        try:
            report = inventory(db, lesson, inside(lesson,args.shots) if args.shots else None)
        finally:
            db.close()
        if args.observations:
            observations(report, inside(root, args.observations))
        if args.stage == "leads":
            report = leads(report, read(lesson/"research/screen-leads.json")["records"])
    print(json.dumps(dict(lesson=args.lesson, stage=args.stage, release=False, **report), ensure_ascii=False))
    return 2 if report["errors"] else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, sqlite3.Error, ValueError, KeyError) as exc:
        sys.exit(str(exc))
