"""Read-only shortlist and frame edit list. Never invokes a renderer."""
import json
import math
import sys
from pathlib import Path

from reuse_priority import ORDER
from media_review import digest, inside, read


def tags(values):
    if not isinstance(values, list) or not all(isinstance(v, str) and v.strip() for v in values):
        raise ValueError("expected a list of tags")
    return set(values)


def plan(index, brief, root):
    if (index["stage"] != "segments" or index["release"] is not False
            or index["baseline"]["errors"] or index["lesson"] != brief["lesson"]
            or index["timeline_sha256"] != brief["timeline_sha256"]):
        raise ValueError("stale or failed upstream")
    fps = index["fps"]
    if not math.isfinite(fps) or fps <= 0 or not brief["shots"]:
        raise ValueError("missing timeline")
    rows = {r["idx"]: r for r in index["segments"]}
    if len(rows) != len(index["segments"]):
        raise ValueError("duplicate segment")
    pool = {}
    for rec in brief["reviews"]:
        row = rows[rec["idx"]]
        if rec["idx"] in pool or rec["sha"] != row["sha"]:
            raise ValueError("duplicate or stale review")
        if digest(inside(root, row["file"])) != row["sha"]:
            raise ValueError("source changed")
        issues = []
        bounds = rec.get("reviewed_range_s")
        if bounds is None:
            if row["status"] != "declared":
                issues.append("verify_range")
            else:
                bounds = [row["in_s"], row["out_s"]]
        if bounds is not None:
            a, b = bounds
            if not 0 <= a < b <= row["duration_s"]:
                raise ValueError("invalid range")
        if rec.get("scope") != "internal_preview" or not rec.get("proof"):
            issues.append("verify_scope")
        elif digest(inside(root, rec["proof"])) != rec["proof_sha256"]:
            raise ValueError("proof changed")
        credit = {k: rec.get(k) for k in ("title","author","url","basis","rights_url","conditions","proof_sha256")}
        if credit["basis"] not in ORDER or not all(isinstance(v,str) and v.strip() for v in credit.values()):
            issues.append("verify_credit")
        if row.get("url") and row["url"] != credit["url"]:
            issues.append("verify_source")
        pool[row["idx"]] = row, tags(rec["tags"]), bounds, issues, credit

    cursor, used, decisions, blocked = 0, set(), [], False
    ids = set()
    for shot in brief["shots"]:
        n = shot["frames"]
        required = tags(shot["required"])
        preferred = tags(shot.get("preferred", []))
        if not required or type(n) is not int or n <= 0 or shot["id"] in ids:
            raise ValueError("invalid shot")
        ids.add(shot["id"])
        choices = []
        for idx, (row, labels, bounds, issues, credit) in pool.items():
            if not required <= labels:
                continue
            reasons = issues.copy()
            start = end = None
            if bounds:
                start = math.ceil(bounds[0]*fps-1e-8)
                end = start+n
                if end > bounds[1]*fps+1e-8:
                    reasons.append("too_short")
                if any(h == row["sha"] and start < y and x < end for h,x,y in used):
                    reasons.append("repeat")
            choices.append(dict(idx=idx, file=row["file"], sha=row["sha"],
                                credit=credit, score=len(preferred & labels), issues=reasons,
                                source_frames=[start,end], upstream_status=row["status"]))
        choices.sort(key=lambda c:(bool(c["issues"]), ORDER.get(c["credit"]["basis"],3), -c["score"], c["idx"]))
        pick = choices[0] if choices and not choices[0]["issues"] else None
        if pick:
            used.add((pick["sha"], *pick["source_frames"]))
        else:
            blocked = True
        decisions.append(dict(id=shot["id"], frames=[cursor,cursor+n], choices=choices, pick=pick))
        cursor += n
    return dict(lesson=index["lesson"], timeline_sha256=index["timeline_sha256"],
                fps=fps, decisions=decisions, blocked=blocked, release=False,
                edits=[] if blocked else [d["pick"] for d in decisions])


if __name__ == "__main__":
    result = plan(json.load(sys.stdin), read(Path(sys.argv[1])), Path(sys.argv[2]).resolve())
    print(json.dumps(result, allow_nan=False))
    sys.exit(2 if result["blocked"] else 0)
