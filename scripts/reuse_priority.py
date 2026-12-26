"""Reuse priorities for offline candidate review. No rights inference from host."""
import json
import sys

ORDER = {"public_domain": 0, "cc0": 0, "cc_by": 1, "other": 2}


def shortlist(cache, annotations):
    items = []
    for task in cache["tasks"]:
        if task["status"] not in ("hit", "partial_hit"):
            continue
        for item in task["candidates"]:
            url = item["url"]
            note = annotations.get(url, {})
            hint = item.get("reuse_hint", {})
            kind = note.get("kind", hint.get("kind","unknown"))
            if kind not in ("video", "book", "text", "image", "unknown"):
                raise ValueError("unrecognized material type")
            basis = note.get("basis", "unknown") if note.get("rights_url") else "unknown"
            license_url = hint.get("licenseurl","")
            if not note:
                import re
                match = re.fullmatch(r"https?://creativecommons[.]org/(publicdomain/zero|publicdomain/mark|licenses/by)/(1[.]0|2[.]0|2[.]5|3[.]0|4[.]0)/?", license_url)
                if match and (match[1]=="licenses/by" or match[2]=="1.0"):
                    basis = {"publicdomain/zero":"cc0","publicdomain/mark":"public_domain",
                             "licenses/by":"cc_by"}[match[1]]
            items.append(dict(provider_hint=hint,task=task["task_id"], title=item["title"], url=url,
                              kind=kind, basis=basis, rights_url=note.get("rights_url"),
                              author=note.get("author",hint.get("creator")), locator=note.get("locator"),
                              conditions=note.get("conditions"), proof=item.get("proof_status"),
                              human_review=True, release=False))
    return sorted(items, key=lambda x:(x["task"], ORDER.get(x["basis"], 3), x["url"]))


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8-sig") as f:
        notes = json.load(f)
    print(json.dumps(shortlist(json.load(sys.stdin), notes)))
