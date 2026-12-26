"""Plan public keyword searches from an offline gap report. Never sends requests."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlencode

from media_review import read


def fingerprint(data):
    return sha256(json.dumps(data, sort_keys=True, ensure_ascii=False,
                             separators=(",", ":")).encode()).hexdigest()


def draft(provider, language, query):
    if provider == "commons":
        endpoint = "https://commons.wikimedia.org/w/index.php"
        params = {"title":"Special:MediaSearch", "type":"image", "search":query}
    elif provider == "archive":
        endpoint = "https://archive.org/search"
        params = {"query":query}
    else:
        raise ValueError("unknown provider")
    if provider == "commons":
        routes = {k:endpoint+"?"+urlencode(dict(params,type=v))
                  for k,v in (("video","video"),("image","image"))}
        routes["book"] = endpoint+"?"+urlencode({"title":"Special:Search","search":query+" filetype:pdf","ns6":1})
    else:
        routes = {k:endpoint+"?"+urlencode({"query":f"({query}) AND mediatype:{v}"})
                  for k,v in (("video","movies"),("text","texts"),("image","image"))}
    return dict(provider=provider, language=language, query=query, reuse_routes=routes,
                preview_url=endpoint+"?"+urlencode(params))


def expand(terms, words):
    aliases = []
    for term in terms:
        entry = words.get(term)
        if not entry:
            return []
        if not isinstance(entry,dict):
            raise ValueError("invalid keyword entry")
        for lang, variants in entry.items():
            if not re.fullmatch("[a-z]{2,3}",lang) or not isinstance(variants,list) or not variants:
                raise ValueError("invalid language or variants")
            for text in variants:
                if not isinstance(text,str) or not re.fullmatch(r"[\w '’.-]{1,60}",text) or not text.strip():
                    raise ValueError("invalid public keyword")
        aliases.append(entry)
    common = set.intersection(*(set(x) for x in aliases))
    proposals = []
    for lang in sorted(common):
        for tokens in product(*(x[lang] for x in aliases)):
            if len(proposals) >= 64:
                raise ValueError("too many combinations, narrow the terms")
            proposals.append((lang," ".join(" ".join(tokens).split())))
    return proposals


def validate_words(words):
    if not isinstance(words,dict):
        raise ValueError("expected keyword dictionary")
    for key in words:
        if not key.strip() or key.strip().casefold()!=key or not expand([key],words):
            raise ValueError("invalid vocabulary key or missing translations")
    return words


def plan(report, words, providers, limit):
    audit = report.get("osint_inventory",{})
    if (audit.get("status") != "checked" or not audit.get("projects")
            or not re.fullmatch("[0-9a-f]{64}",audit.get("sha256",""))):
        raise ValueError("missing OSINT inventory, rerun osint_search")
    if report.get("vocabulary_sha256") != fingerprint(validate_words(words)):
        raise ValueError("vocabulary changed, rerun local search")
    if report.get("release") is not False or report.get("human_review") is not True:
        raise ValueError("expected unreleased local search report")
    if not report.get("lesson") or not re.fullmatch("[0-9a-f]{64}",report.get("timeline_sha256","")):
        raise ValueError("missing lesson or timeline fingerprint")
    if not providers or set(providers)-{"commons","archive"} or limit < 1:
        raise ValueError("invalid provider or task budget")
    requests = report.get("requests",{"single":report})
    if not isinstance(requests,dict) or not requests:
        raise ValueError("expected requests")
    routes, tasks = {}, {}
    attempts = 0
    for key, row in sorted(requests.items()):
        terms = row["terms"]
        if not isinstance(terms,list) or not terms or not all(isinstance(x,str) and x.strip() for x in terms):
            raise ValueError("invalid terms")
        required = sorted({x.strip().casefold() for x in terms})
        gaps = set(row["gaps"])
        if row.get("release") is not False or gaps not in (
                set(), {"review_required"}, {"no_single_local_match"},
                {"no_single_local_match","no_results"}):
            raise ValueError("unknown or inconsistent gap status")
        route = routes[key] = dict(tasks=[],gaps=sorted(gaps))
        if "no_single_local_match" not in gaps:
            route["action"] = "review_rights" if gaps else "local_review"
            continue
        # Never derive public text from narration, titles, URLs, IDs or filenames.
        if row["vault_matches"]:
            route["action"] = "review_vault"
            continue
        queries = expand(required,words)
        if not queries:
            route["action"] = "needs_public_description"
            continue
        route["action"] = "review_drafts"
        for language,query in queries:
            for provider in sorted(set(providers)):
                item = draft(provider,language,query)
                task_id = fingerprint([provider,query.casefold()])
                attempts += 1
                task = tasks.setdefault(task_id,dict(**item,id=task_id,requests=[],languages=[]))
                if language not in task["languages"]:
                    task["languages"].append(language)
                if key not in task["requests"]:
                    task["requests"].append(key)
                    route["tasks"].append(task_id)
    # Round-robin prevents the first request using the entire review budget.
    ordered = {}
    for i in range(max(len(r["tasks"]) for r in routes.values())):
        for route in routes.values():
            if i < len(route["tasks"]):
                k = route["tasks"][i]
                ordered[k] = tasks[k]
    for index, item in enumerate(ordered.values()):
        item["state"] = "draft" if index < limit else "deferred"
    stats = dict(requests=len(routes),actions=dict(Counter(r["action"] for r in routes.values())),
                 raw_queries=attempts,unique_queries=len(tasks),deduplicated=attempts-len(tasks),
                 deferred=max(len(tasks)-limit,0),network_calls=0,downloads=0)
    return dict(schema=1,inventory_sha256=audit["sha256"],lesson=report["lesson"],timeline_sha256=report["timeline_sha256"],
                input_sha256=fingerprint(report),vocabulary_sha256=fingerprint(words),
                release=False,human_review=True,dispatch=False,requests=routes,
                tasks=list(ordered.values()),stats=stats)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--vocabulary",type=Path,default=Path(__file__).with_name("osint_terms.json"))
    p.add_argument("--source",choices=["archive","commons"],action="append")
    p.add_argument("--limit",type=int,default=12)
    p.add_argument("--strict",action="store_true")
    opts=p.parse_args()
    result=plan(json.load(sys.stdin),read(opts.vocabulary),opts.source or ["archive","commons"],opts.limit)
    print(json.dumps(result,ensure_ascii=False))
    return 2 if opts.strict and any(x["gaps"] for x in result["requests"].values()) else 0


if __name__=="__main__":
    raise SystemExit(main())
