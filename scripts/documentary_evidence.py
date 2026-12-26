"""Freeze a local research batch, or verify its source anchors and claim links.

Use CourseControl's Python (pydantic 2). PDF extraction uses system Python with
PyMuPDF via a separate command, so the production environment stays unchanged.
"""
import argparse
import hashlib
import json
import re
import subprocess
import unicodedata
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", str_min_length=1, str_strip_whitespace=True)


class Source(Record):
    id: str
    title: str
    url: HttpUrl
    kind: Literal["primary", "secondary", "catalog"]
    file: str
    accessed: date
    rights: str
    notes: str


class Evidence(Record):
    id: str
    source: str
    page: int = Field(ge=1)
    anchor: str
    statement: str
    access_level: Literal["A", "B", "C", "D", "E"] | None = None
    access_note: str | None = None
    locator_type: Literal["text", "scan"] = "text"


class Claim(Record):
    id: str
    evidence: list[str] = Field(min_length=1)
    statement: str
    limit: str
    status: Literal["supported", "interpretation", "disputed", "excluded"]


class Datum(Record):
    id: str
    value: float = Field(allow_inf_nan=False)
    unit: str
    period: str
    evidence: str
    method: str


class Batch(Record):
    schema_version: Literal[1, 2] = 1
    sources: list[Source] = Field(min_length=1)
    evidence: list[Evidence] = Field(min_length=1)
    claims: list[Claim] = Field(min_length=1)
    data: list[Datum]


class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.skip = False

    def handle_starttag(self, tag, attrs):
        if tag in ("style", "script"):
            self.skip = True

    def handle_endtag(self, tag):
        if tag in ("style", "script"):
            self.skip = False

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def pages(path):
    if path.suffix.lower() == ".pdf":
        code = ("import pymupdf,json,sys; print(json.dumps("
                "[p.get_text() for p in pymupdf.open(sys.argv[1])]))")
        return json.loads(subprocess.check_output(["python", "-c", code, str(path)]))
    if path.suffix.lower() == ".html":
        parser = Text()
        parser.feed(path.read_text(encoding="utf-8-sig"))
        return [" ".join(parser.parts)]
    return [path.read_text(encoding="utf-8-sig")]


def normalized(s):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", s)).casefold()


def validate(path):
    batch = Batch.model_validate_json(path.read_text(encoding="utf-8-sig"))
    ids = set()
    for item in batch.sources + batch.evidence + batch.claims + batch.data:
        if item.id in ids:
            raise ValueError(f"Duplicate ID {item.id}")
        ids.add(item.id)
    hashes = {"batch": hashlib.sha256(path.read_bytes()).hexdigest()}
    documents = {}
    for source in batch.sources:
        raw = (path.parent / source.file).resolve()
        if not raw.is_relative_to(path.parent.resolve()) or source.id in hashes:
            raise ValueError(source.id)
        hashes[source.id] = hashlib.sha256(raw.read_bytes()).hexdigest()
        documents[source.id] = pages(raw)
    for ev in batch.evidence:
        doc = documents.get(ev.source, [])
        if batch.schema_version == 2 and not (ev.access_level and ev.access_note):
            raise ValueError(f"Missing evidence access for {ev.id}")
        if ev.access_level in ("A", "B") and not any(
                s.id == ev.source and s.kind == "primary" for s in batch.sources):
            raise ValueError(f"Primary record required for {ev.id}")
        if ev.locator_type == "scan":
            if (batch.schema_version != 2 or ev.page > len(doc) or doc[ev.page-1].strip()
                    or not any(s.id == ev.source and s.file.lower().endswith(".pdf")
                               for s in batch.sources)):
                raise ValueError(f"Expected scanned PDF page for {ev.id}")
            print(f"{ev.id}: scan p.{ev.page}, manual reading only. File hash checked separately.")
            continue
        if ev.page > len(doc) or normalized(ev.anchor) not in normalized(doc[ev.page - 1]):
            raise ValueError(f"Anchor missing {ev.id} {ev.source} p.{ev.page}")
    known = {ev.id for ev in batch.evidence}
    for claim in batch.claims:
        if not set(claim.evidence) <= known:
            raise ValueError(claim.id)
    for datum in batch.data:
        if datum.evidence not in known:
            raise ValueError(datum.id)
    return hashes, documents


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("batch", type=Path)
    cli.add_argument("--freeze", action="store_true")
    args = cli.parse_args()
    hashes, docs = validate(args.batch)
    lock = args.batch.with_suffix(".lock.json")
    if args.freeze:
        if lock.exists():
            raise FileExistsError("Use a new batch version")
        for name, payload in [("schema", Batch.model_json_schema()), ("pages", docs), ("lock", hashes)]:
            with args.batch.with_suffix(f".{name}.json").open("x", encoding="utf8") as f:
                json.dump(payload, f, indent=2, ensure_ascii=False)
    elif hashes != json.loads(lock.read_text(encoding="utf8")) or docs != json.loads(
            args.batch.with_suffix(".pages.json").read_text(encoding="utf8")):
        raise ValueError("Inputs or extracted text changed")
    print(f"{len(docs)} sources, text anchors and links verified. Editorial review separate.")


if __name__ == "__main__":
    main()
