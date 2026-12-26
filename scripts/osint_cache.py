"""P2 offline candidate snapshots. No network or release action."""
import argparse
import re
from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import sys

from media_review import WORK, inside, read
from osint_plan import fingerprint
from osint_search import canonical

SCHEMA = """
CREATE TABLE IF NOT EXISTS candidate_snapshots(
 task TEXT, observed INTEGER, stamp TEXT, body TEXT,
 PRIMARY KEY(task,observed));
CREATE TABLE IF NOT EXISTS permission_files(
 sha TEXT PRIMARY KEY, body BLOB NOT NULL);
"""
VERSION = "offline-v3"


def timestamp(value):
    t = datetime.fromisoformat(value)
    if t.tzinfo is None or t.microsecond:
        raise ValueError("use ISO 8601 with timezone, whole seconds")
    return int(t.timestamp())


def tasks(plan):
    if (plan["schema"] != 1 or plan["dispatch"] is not False or plan["release"] is not False
            or plan["human_review"] is not True):
        raise ValueError("requires an unreleased draft plan")
    result = {}
    for task in plan["tasks"]:
        key = fingerprint([task["provider"],task["query"].casefold()])
        if (key in result or key != task["id"] or task["provider"] not in ("commons","archive")
                or task["state"] not in ("draft","deferred")):
            raise ValueError("invalid task identity or state")
        result[key] = task
    return result


def validate_outcome(response, task):
    evidence = response.get("evidence")
    items = response["candidates"]
    if any(k in response for k in ("error","errors","transport_error","http_status")):
        raise ValueError("raw or failed response")
    if items and "outcome" not in response and "evidence" not in response:
        return  # Legacy, manually supplied positive candidates only.
    if not isinstance(evidence,dict) or evidence.get("adapter")!=task["provider"]+"-search-v1":
        raise ValueError("missing source count evidence")
    total, count = evidence.get("total"), evidence.get("returned")
    if (type(total) is not int or type(count) is not int or not total>=count>=len(items)
            or bool(items)!=bool(count) or bool(total)!=bool(count)
            or evidence.get("partial") is not (total>count)
            or not re.fullmatch("[0-9a-f]{64}",evidence.get("body_sha256",""))
            or response.get("outcome")!=("results" if items else "confirmed_empty")):
        raise ValueError("inconsistent source count evidence")


def archive(db, plan, batch, folder, now):
    """Atomically append locally supplied metadata and verified receipt bytes."""
    lookup = tasks(plan)
    if plan["lesson"].casefold() in ("tulip-mania-v2","south-sea-bubble-v2"):
        raise ValueError("protected lesson, check only")
    if batch.get("errors") or batch.get("counts",{}).get("failed"):
        raise ValueError("unresolved provider failures")
    if batch["plan_sha256"] != fingerprint(plan) or not batch["responses"]:
        raise ValueError("empty batch or stale plan")
    db.executescript(SCHEMA)
    added = 0
    with db:
        db.execute("BEGIN IMMEDIATE")
        for response in batch["responses"]:
            key = response["task_id"]
            if key not in lookup or lookup[key]["state"] != "draft":
                raise ValueError("response must match a current draft")
            at = timestamp(response["observed"])
            if at > now or not isinstance(response["candidates"], list):
                raise ValueError("invalid response")
            validate_outcome(response,lookup[key])
            seen, items = set(), []
            for item in response["candidates"]:
                url = canonical(item["url"])
                if not url or url in seen or not item["title"].strip():
                    raise ValueError("invalid or duplicate candidate URL")
                seen.add(url)
                entry = dict(url=url,title=item["title"],boundary=item.get("boundary"),
                             rights=item.get("rights"),proof=None)
                if "reuse_hint" in item:
                    hint = item["reuse_hint"]
                    if not isinstance(hint,dict) or not all(
                            k in ("kind","creator","licenseurl","rights") and
                            isinstance(v,str) and len(v)<=1024 for k,v in hint.items()):
                        raise ValueError("invalid reuse hint")
                    entry["reuse_hint"] = hint
                proof = item.get("proof")
                if proof is not None:
                    file = inside(folder,proof["file"])
                    if not file.is_file() or not 0 < file.stat().st_size <= 8*1024*1024:
                        raise ValueError("expected nonempty local proof up to 8 MiB")
                    data = file.read_bytes()
                    sha = sha256(data).hexdigest()
                    if sha != proof["sha256"]:
                        raise ValueError("receipt fingerprint mismatch")
                    expiry = timestamp(proof["expires"]) if proof.get("expires") else None
                    if not proof["scope"].strip():
                        raise ValueError("missing rights scope")
                    db.execute("INSERT OR IGNORE INTO permission_files VALUES (?,?)",(sha,data))
                    stored = db.execute("SELECT body FROM permission_files WHERE sha=?",(sha,)).fetchone()[0]
                    if stored != data:
                        raise ValueError("archived proof damaged")
                    entry["proof"] = dict(sha256=sha,scope=proof["scope"],expires=expiry)
                items.append(entry)
            body = dict(version=VERSION,task=key,observed=at,origin=plan["lesson"],
                        plan_sha256=batch["plan_sha256"],vocabulary=plan["vocabulary_sha256"],
                        evidence=response.get("evidence"),candidates=items)
            stamp = fingerprint(body)
            cur = db.execute("INSERT OR IGNORE INTO candidate_snapshots VALUES(?,?,?,?)",
                             (key,at,stamp,json.dumps(body,ensure_ascii=False)))
            if not cur.rowcount:
                prior = db.execute("SELECT stamp,body FROM candidate_snapshots WHERE task=? AND observed=?",
                                   (key,at)).fetchone()
                if prior[0] != stamp or fingerprint(json.loads(prior[1])) != stamp:
                    raise ValueError("conflicting snapshot at same timestamp")
            added += cur.rowcount
    return added


def lookup_cache(db, plan, now, ttl):
    if type(ttl) is not int or ttl <= 0:
        raise ValueError("positive TTL required")
    out = []
    for key, task in tasks(plan).items():
        row = db.execute("SELECT observed,stamp,body FROM candidate_snapshots "
                         "WHERE task=? ORDER BY observed DESC LIMIT 1",(key,)).fetchone()
        result = dict(task_id=key,requests=task["requests"],state=task["state"],
                      status="miss",candidates=[],release=False)
        out.append(result)
        if not row:
            continue
        at, stamp, raw = row
        body = json.loads(raw)
        if fingerprint(body)!=stamp or body["task"]!=key or body["observed"]!=at:
            raise ValueError("corrupt candidate snapshot")
        result.update(observed=at,stamp=stamp,origin=body["origin"])
        if at>now or now-at>=ttl:
            result["status"]="stale"
            continue
        if body["version"]!=VERSION or body["vocabulary"]!=plan["vocabulary_sha256"]:
            result["status"]="version_changed"
            continue
        result["evidence"]=body.get("evidence")
        result["status"]="hit" if body["candidates"] else "empty_hit"
        if (result["evidence"] or {}).get("partial"):
            result["status"]="partial_hit"
        for entry in body["candidates"]:
            proof = entry["proof"]
            status = "missing"
            if proof:
                blob = db.execute("SELECT body FROM permission_files WHERE sha=?",
                                  (proof["sha256"],)).fetchone()
                if not blob or sha256(blob[0]).hexdigest()!=proof["sha256"]:
                    status = "damaged"
                elif proof["expires"] is not None and now>=proof["expires"]:
                    status = "expired"
                else:
                    status = "hash_match"
            result["candidates"].append(dict(**entry,proof_status=status,
                review_scope_again=body["origin"]!=plan["lesson"],human_review=True,release=False))
    hits = [r for r in out if r["status"] in ("hit","empty_hit")]
    metrics = dict(total_tasks=len(out),fresh_snapshots=len(hits),
                   cross_lesson_hits=sum(r["origin"]!=plan["lesson"] for r in hits),
                   proof_checks=dict(Counter(item["proof_status"] for r in hits for item in r["candidates"])),
                   cache_hit_ratio=len(hits)/len(out) if out else None)
    return dict(lesson=plan["lesson"],plan_sha256=fingerprint(plan),tasks=out,metrics=metrics,
                counts=dict(Counter(r["status"] for r in out)),network_calls=0,
                dispatch=False,release=False,human_review=True)


def main():
    sys.path.insert(0,str(WORK/"CourseControl/src"))
    from course_control.platform.workspace_layout import content_root
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=["check","import-local"])
    parser.add_argument("--batch",type=Path)
    parser.add_argument("--ttl-hours",type=int,default=168)
    args=parser.parse_args()
    plan=json.load(sys.stdin)
    tasks(plan)
    root=content_root(WORK).resolve()
    path=inside(root,"runtime/course-search/osint-cache.sqlite3")
    now=int(datetime.now(timezone.utc).timestamp())
    if args.action=="import-local":
        if not args.batch or plan["lesson"].casefold() in ("tulip-mania-v2","south-sea-bubble-v2"):
            parser.error("import requires a development case and local batch")
        with closing(sqlite3.connect(path)) as db:
            added=archive(db,plan,read(args.batch),args.batch.resolve().parent,now)
        result=dict(added=added,release=False,dispatch=False)
    else:
        if args.batch:
            parser.error("check does not import")
        exists=path.exists()
        with closing(sqlite3.connect(path.as_uri()+"?mode=ro" if exists else ":memory:",uri=True)) as db:
            if not exists:
                db.executescript(SCHEMA)
            db.execute("BEGIN")
            result=lookup_cache(db,plan,now,args.ttl_hours*3600)
    print(json.dumps(result,ensure_ascii=False))


if __name__=="__main__":
    main()
