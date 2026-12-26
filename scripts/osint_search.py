"""Offline P2 retrieval. No fetch, media writes, automatic selection or release."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import os
import subprocess
import sys
from urllib.parse import urlsplit, urlunsplit

from media_review import WORK, digest, inside, inventory, observations, read
from source_ranges import guard, triage


def canonical(url):
    u = urlsplit(url or "")
    if u.scheme not in ("http","https") or not u.netloc:
        return ""
    # Preserve query identifiers and page fragments. Drop only tracking fields.
    q = "&".join(p for p in u.query.split("&") if not p.lower().startswith("utm_"))
    return urlunsplit((u.scheme, u.netloc.lower(), u.path, q, u.fragment))


def proof_status(base, proof):
    if not proof:
        return "missing"
    if not isinstance(proof, dict) or not proof.get("file") or not proof.get("sha256"):
        return "unverified"
    file = inside(base, proof["file"])
    return "hash_match" if file.is_file() and digest(file)==proof["sha256"] else "mismatch"


def catalog(db, root, lesson, shots, research, notes=None):
    report = inventory(db, lesson, shots)
    if report["errors"]:
        raise ValueError("P1 inventory failed: "+str(report["errors"]))
    if notes:
        observations(report,notes)
    manifest = {x["file"]:x for x in read(lesson/"assets.json")}
    records = []
    for x in report["assets"]:
        url = x["source"] or x["registry_source"] or ""
        records.append(dict(origin="lesson", id=x["file"], url=url, file=x["file"],
                            sha=x["sha256"], rights=x["rights_note"], uses=x["intervals"],
                            generated=x["generated_marker"], receipt=proof_status(lesson,manifest.get(x["file"],{}).get("permission_record"))))
    for (raw,) in db.execute("SELECT detail FROM provenance WHERE active=1 AND kind='asset' "
                             "AND path='asset-library/catalog.json' ORDER BY item"):
        x = json.loads(raw)
        library = root/"asset-library"
        file = x.get("path") or x.get("file")
        status = "metadata"
        sha = None
        if file:
            try:
                p = inside(library, file)
            except ValueError:
                status = "outside_library"
            else:
                if p.is_file():
                    status = "unverified"
                    if x.get("sha256"):
                        sha = digest(p)
                        status = "hash_match" if sha == x["sha256"] else "mismatch"
                        if status == "mismatch":
                            sha = None
                else:
                    status = "missing"
        records.append(dict(origin="library", id=x.get("id",file), file=file, sha=sha,
                            title=x.get("name"), tags=x.get("tags"), file_check=status,
                            url=x.get("url"), rights=x.get("license"),
                            receipt=proof_status(library,x.get("permission_record"))))
    folder = lesson/"research"
    for name in ("archive-cut.json",research,"screen-leads.json"):
        path = inside(folder,name)
        if not path.is_file():
            if name == research:
                raise ValueError("missing research manifest")
            continue
        data = read(path)
        screen = name=="screen-leads.json"
        entries = data["records" if screen else "sources"]
        if screen:
            entries = triage([dict(x) for x in entries],lesson,report,shots)
        for x in entries:
            file = x.get("file")
            sha = None
            state = "metadata"
            if file and not screen:
                base = folder if name==research else lesson
                p = inside(base,file)
                file = p.relative_to(lesson).as_posix()
                state = "missing"
                if p.is_file():
                    state = "unverified"
                    if x.get("sha256"):
                        if digest(p)!=x["sha256"]:
                            raise ValueError("archive hash mismatch: "+file)
                        sha = x["sha256"]
                        state = "hash_match"
            records.append(dict(origin=name,id=x.get("source_id") or x.get("id"),file=file,
                                file_check=state,sha=sha,title=x.get("title"),url=x.get("url"),
                                rights=x.get("rights"),boundary=x.get("boundary"),notes=x.get("notes"),
                                shot=x.get("shot"),need=x.get("look_for"),query=x.get("query"),
                                issues=x.get("issues",[]),receipt=proof_status(lesson,x.get("permission_record"))))
    return records


def vault_records(view):
    import re
    if view.get("schema") != "osint.reuse.v1" or view.get("release") is not False:
        raise ValueError("unexpected research catalog")
    records = []
    for row in view["records"]:
        rights = row["rights"]
        if rights["access_status"] != "open" or not re.fullmatch("[a-f0-9]{64}", row["sha256"]):
            raise ValueError("invalid vault candidate")
        records.append(dict(origin="research_vault", id=row["artifact_id"], topic=view["topic"],
                            sha=row["sha256"], url=row["url"], title=row["title"],
                            tags=[row["kind"], *row["authors"], row.get("publisher") or ""],
                            rights=rights["usage_basis"], metadata=row,
                            issues=["verify_reuse_scope"], release=False))
    return records


def inventory_records(payload):
    from osint_plan import fingerprint
    if (payload.get("schema") != "osint.inventory.v1" or payload.get("release") is not False
            or not payload.get("projects")):
        raise ValueError("incomplete OSINT inventory")
    records, counts = [], {}
    for project, view in payload["projects"].items():
        records.extend(vault_records(view))
        for lead in view["leads"]:
            records.append(dict(origin="vault_lead", id=lead["id"], topic=view["topic"],
                                url=lead["url"], title=lead["title"], tags=lead["authors"],
                                rights="unknown", issues=["candidate_only"], release=False))
        counts[project] = dict(assets=len(view["records"]), leads=len(view["leads"]),
                               warnings=view["warnings"])
    return records, dict(status="checked", projects=counts, sha256=fingerprint(payload))


def check_inventory():
    root = Path(os.environ.get("OSINT_REPO_ROOT",WORK.parents[-1] / "Project" / "OSINT"))
    try:
        result = subprocess.run(["uv","run","--offline","--no-sync","osint","reuse-inventory"],
                                cwd=root,env=dict(os.environ,PYTHONUTF8="1",PYTHONDONTWRITEBYTECODE="1"),
                                stdout=subprocess.PIPE,check=True,timeout=180)
        return inventory_records(json.loads(result.stdout))
    except (OSError, subprocess.SubprocessError, ValueError, KeyError) as exc:
        raise RuntimeError("OSINT inventory unavailable, no search plan produced") from exc


def compare_inventory(upstream, local):
    """Count overlaps without treating a shared URL as proof of identical files."""
    hashes = {r["sha"] for r in local if r.get("sha")}
    urls = {canonical(r.get("url")) for r in local if r.get("sha")}
    urls.discard("")
    counts = {}
    for row in upstream:
        item = counts.setdefault(row["topic"], dict(same_hash=0, url_only=0, unmatched=0))
        if row.get("sha") in hashes:
            item["same_hash"] += 1
        elif canonical(row.get("url")) in urls:
            item["url_only"] += 1
        else:
            item["unmatched"] += 1
    return counts


def rank(records, terms, words=None):
    terms = sorted({s.strip().casefold() for s in terms if s.strip()})
    if not terms:
        raise ValueError("provide search terms")
    alternatives = {term:{term} | {v.casefold() for variants in (words or {}).get(term,{}).values()
                                  for v in variants} for term in terms}
    # Merge URL-only entries with a local original only if its fingerprint is unambiguous.
    by_url = {}
    for r in records:
        url = canonical(r.get("url"))
        if url and r.get("sha"):
            by_url.setdefault(url,set()).add(r["sha"])
    groups = {}
    for r in records:
        url = canonical(r.get("url"))
        hashes = by_url.get(url,set())
        sha = r.get("sha") or (next(iter(hashes)) if len(hashes)==1 else None)
        key = "sha:"+sha if sha else "url:"+url if url else r["origin"]+":"+str(r["id"])
        groups.setdefault(key,[]).append(r)
    hits = []
    for key, sources in groups.items():
        weights = {"shot":6,"title":5,"tags":5,"file":4,"id":4,"query":3,"need":3,"url":1}
        scores = {t:max((weight for r in sources for f,weight in weights.items()
                         if any(alias in str(r.get(f) or "").casefold() for alias in alternatives[t])),default=0) for t in terms}
        matched = [t for t in terms if scores[t]]
        if not matched:
            continue
        issues = {i for r in sources for i in r.get("issues",[])}
        if any(r.get("generated") for r in sources):
            issues.add("generated")
        if any(len(by_url.get(canonical(r.get("url")),set()))>1 for r in sources):
            issues.add("conflicting_files")
        local = any(r.get("sha") and r["origin"] != "research_vault" for r in sources)
        if not local:
            issues.add("no_verified_file")
        if any(not r.get("rights") or r.get("rights")=="unknown" for r in sources):
            issues.add("rights_unknown")
        if any(r.get("receipt")!="hash_match" for r in sources):
            issues.add("check_permission_record")
        if any(r.get("file_check")=="mismatch" for r in sources):
            issues.add("file_mismatch")
        hits.append(dict(key=key,score=sum(scores.values()),matched=matched,local=local,
                         issues=sorted(issues),sources=sources,release=False))
    hits.sort(key=lambda x: ("generated" in x["issues"], "conflicting_files" in x["issues"],
                             not x["local"], -len(x["matched"]), -x["score"],
                             not any(r.get("rights")=="public_domain" for r in x["sources"]), x["key"]))
    return hits


def usable_local(hit):
    return hit["local"] and not {"generated","conflicting_files","file_mismatch"}.intersection(hit["issues"])


def batch(records, requests, limit, words=None):
    results = {}
    if not isinstance(requests,list) or not requests:
        raise ValueError("expected nonempty JSON array")
    for request in requests:
        key = request["id"]
        terms = request["terms"]
        if not isinstance(key,str) or not key.strip() or key in results:
            raise ValueError("empty or duplicate request ID")
        if not isinstance(terms,list) or not all(isinstance(t,str) and t.strip() for t in terms):
            raise ValueError("each request needs a list of search terms")
        hits = rank(records,terms,words)
        required = {t.strip().casefold() for t in terms}
        matched = {t for h in hits if usable_local(h) for t in h["matched"]}
        complete = [h for h in hits if usable_local(h) and set(h["matched"])==required]
        vault_hits = [h for h in hits if not h["local"] and set(h["matched"])==required
                      and any(r["origin"]=="research_vault" for r in h["sources"])]
        if vault_hits and not complete:
            hits.remove(vault_hits[0])
            hits.insert(0,vault_hits[0])
        reasons = []
        if not hits:
            reasons.append("no_results")
        if not complete:
            reasons.append("no_single_local_match")
        elif not any(not h["issues"] for h in complete):
            reasons.append("review_required")
        results[key] = dict(vault_matches=len(vault_hits),terms=terms,total=len(hits),verified_local=sum(x["local"] for x in hits),
                            missing_local_terms=sorted(required-matched),gaps=reasons,
                            candidates=hits[:limit],release=False)
    return results


def main():
    sys.path.insert(0,str(WORK/"CourseControl/src"))
    from course_control.platform.workspace_layout import content_root
    p = argparse.ArgumentParser()
    p.add_argument("lesson")
    p.add_argument("terms",nargs="*")
    p.add_argument("--vocabulary",type=Path,default=Path(__file__).with_name("osint_terms.json"))
    p.add_argument("--batch",action="store_true",help="read JSON requests from stdin")
    p.add_argument("--shots",required=True)
    p.add_argument("--reuse-catalog",type=Path,action="append",default=[])
    p.add_argument("--observations")
    p.add_argument("--research",default="v1.json")
    p.add_argument("--limit",type=int,default=10)
    p.add_argument("--strict",action="store_true")
    args = p.parse_args()
    if args.batch == bool(args.terms):
        p.error("provide terms or --batch, not both")
    requests = json.load(sys.stdin) if args.batch else [dict(id="single",terms=args.terms)]
    root = content_root(WORK).resolve()
    lesson = inside(root/"lessons",args.lesson)
    if lesson.name!=args.lesson or args.limit<1:
        p.error("invalid lesson or limit")
    checked = guard(root,lesson.name)
    upstream, audit = check_inventory()
    shots = inside(lesson,args.shots)
    stamp = digest(shots)
    dbpath = root/"runtime/course-search/catalog.sqlite3"
    with closing(sqlite3.connect(dbpath.as_uri()+"?mode=ro",uri=True)) as db:
        db.execute("BEGIN")
        notes = inside(root,args.observations) if args.observations else None
        if checked:
            expected = inside(root,"build/economic-stories/tulip-mania-v2/distribution-v6/review-only/observations.csv")
            if notes and notes!=expected:
                raise ValueError("EP02 requires original review observations")
            notes = expected
        records = catalog(db,root,lesson,shots,args.research,notes)
    if digest(shots)!=stamp:
        raise ValueError("timeline changed")
    from osint_plan import fingerprint, validate_words
    words = validate_words(read(args.vocabulary))
    audit["overlap"] = compare_inventory(upstream, records)
    records.extend(upstream)
    for path in args.reuse_catalog:
        records.extend(vault_records(read(path)))
    results = batch(records,requests,args.limit,words)
    output = dict(osint_inventory=audit,release=False,human_review=True,lesson=lesson.name,baseline=checked,vocabulary_sha256=fingerprint(words),
                  timeline_sha256=stamp,records=len(records))
    output.update({"requests":results} if args.batch else results["single"])
    print(json.dumps(output,ensure_ascii=False))
    return 2 if args.strict and any(r["gaps"] for r in results.values()) else 0


if __name__=="__main__":
    raise SystemExit(main())
