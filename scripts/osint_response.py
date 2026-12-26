"""Offline first-page response adapters. No HTTP client, writes or approval."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import quote

from media_review import read
from osint_cache import tasks, timestamp
from osint_plan import fingerprint


class Issue(ValueError):
    pass


def require(value, reason="invalid_schema"):
    if not value:
        raise Issue(reason)


def unique(pairs):
    obj = {}
    for key,value in pairs:
        require(key not in obj, "duplicate_json_key")
        obj[key] = value
    return obj


def text(value):
    require(isinstance(value,str) and value.strip() and len(value)<=1024)
    return value.strip()


def parse(provider, raw):
    try:
        data = json.loads(raw,object_pairs_hook=unique)
    except json.JSONDecodeError:
        raise Issue("invalid_json") from None
    require(isinstance(data,dict))
    if "error" in data or "errors" in data:
        err = data.get("error")
        code = err.get("code") if isinstance(err,dict) else None
        if code in ("ratelimited",429):
            raise Issue("rate_limited")
        if code in ("maxlag",503):
            raise Issue("service_unavailable")
        raise Issue("provider_error")
    require(not data.get("warnings"), "provider_warning")
    if provider=="commons":
        q = data.get("query")
        require(isinstance(q,dict) and isinstance(q.get("searchinfo"),dict))
        total, rows = q["searchinfo"].get("totalhits"), q.get("search")
    else:
        header = data.get("responseHeader")
        require(isinstance(header,dict) and type(header.get("status")) is int)
        require(header["status"]==0,"provider_error")
        require(not header.get("partialResults"),"partial_response")
        q = data.get("response")
        require(isinstance(q,dict) and type(q.get("start")) is int)
        require(q["start"]==0,"not_first_page")
        total, rows = q.get("numFound"), q.get("docs")
    require(type(total) is int and total>=0 and isinstance(rows,list))
    require(len(rows)<=total and bool(rows)==bool(total),"inconsistent_count")
    require(total or "continue" not in data,"inconsistent_count")
    items = {}
    for row in rows:
        require(isinstance(row,dict))
        title = text(row.get("title"))
        if provider=="commons":
            require(row.get("ns")==6 and title.startswith("File:") and title[5:].strip())
            path = quote(title.replace(" ","_"),safe=":")
            url = "https://commons.wikimedia.org/wiki/"+path
        else:
            key = text(row.get("identifier"))
            require(re.fullmatch(r"[a-zA-Z0-9_-][a-zA-Z0-9_.-]*",key))
            url = "https://archive.org/details/"+key
        item = dict(url=url,title=title,rights="unknown",
                    boundary="Search metadata only. Source and reuse rights require separate review.")
        if provider == "commons":
            ext = title.lower().rsplit(".",1)[-1]
            kind = {"webm":"video","ogv":"video","mp4":"video","pdf":"book",
                    "djvu":"book","jpg":"image","jpeg":"image","png":"image"}.get(ext,"unknown")
        else:
            kind = {"movies":"video","texts":"text","image":"image"}.get(str(row.get("mediatype")),"unknown")
        item["reuse_hint"] = dict(kind=kind)
        if provider == "archive":
            for field in ("creator","licenseurl","rights"):
                value = row.get(field)
                if isinstance(value,list) and len(value)==1:
                    value = value[0]
                if isinstance(value,str) and 0 < len(value.strip()) <= 1024:
                    item["reuse_hint"][field] = value.strip()
        require(url not in items or items[url]==item,"conflicting_candidate")
        items[url] = item
    return list(items.values()),total,len(rows)


def normalize(task, source):
    require(source.get("provider")==task["provider"] and source.get("query")==task["query"],
            "query_mismatch")
    try:
        timestamp(source["observed"])
    except (ValueError,TypeError,KeyError,OverflowError):
        raise Issue("invalid_time") from None
    if "transport_error" in source:
        raise Issue("timeout" if source["transport_error"]=="timeout" else "transport_error")
    code = source.get("http_status")
    require(type(code) is int and 100<=code<=599)
    if code!=200:
        if code==429:
            raise Issue("rate_limited")
        if code in (408,504):
            raise Issue("timeout")
        if code>=500:
            raise Issue("service_unavailable")
        if code in (401,403):
            raise Issue("access_denied")
        raise Issue("http_error")
    raw = source.get("body")
    require(isinstance(raw,str) and raw.strip(),"missing_body")
    items,total,count = parse(task["provider"],raw)
    evidence = dict(adapter=task["provider"]+"-search-v1",total=total,returned=count,
                    body_sha256=hashlib.sha256(raw.encode()).hexdigest(),
                    partial=total>count)
    return dict(task_id=task["id"],observed=source["observed"],candidates=items,
                evidence=evidence,outcome="results" if items else "confirmed_empty")


def convert(plan, envelope):
    known = tasks(plan)
    stamp = fingerprint(plan)
    require(envelope.get("plan_sha256")==stamp,"stale_plan")
    rows = envelope.get("captures")
    require(isinstance(rows,list) and rows,"missing_captures")
    seen, responses, problems = set(), [], []
    for source in rows:
        require(isinstance(source,dict))
        key = source.get("task_id")
        require(isinstance(key,str) and key in known,"unknown_task")
        require(known[key]["state"]=="draft","not_draft")
        require(key not in seen,"duplicate_task")
        seen.add(key)
        try:
            responses.append(normalize(known[key],source))
        except Issue as exc:
            reason = str(exc)
            problems.append(dict(task_id=key,reason=reason,
                                 retryable=reason in ("rate_limited","timeout","service_unavailable")))
    outcome = Counter(x["outcome"] for x in responses)
    return dict(plan_sha256=stamp,responses=[] if problems else responses,errors=problems,
                counts=dict(outcome,failed=len(problems)),release=False,dispatch=False,
                network_calls=0,human_review=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--captures",type=Path,required=True)
    args = parser.parse_args()
    try:
        result = convert(json.load(sys.stdin),read(args.captures))
    except (Issue,ValueError,KeyError,TypeError,OSError) as exc:
        print(str(exc),file=sys.stderr)
        return 1
    print(json.dumps(result,ensure_ascii=False))
    return 2 if result["errors"] else 0


if __name__=="__main__":
    raise SystemExit(main())
