"""Offline OSINT v1 handoff -> CourseControl authoring. Never promotes claims."""
from __future__ import annotations

import ast
import hashlib
import json
import re
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field

from course_control.authoring.models import SLUG_RE, SourceEntry, SourcesFile
from course_control.production.contracts import Ledger


class FileInfo(BaseModel):
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    bytes: int = Field(ge=0)


class Manifest(BaseModel):
    schema_version: Literal[1]
    topic_id: str
    exported_at: str
    validation_warnings: list[str]
    knowledge_pages_count: int = Field(ge=0)
    files: dict[str, FileInfo]


class Claim(BaseModel):
    id: str = Field(min_length=1)
    statement: str = Field(min_length=1)
    verification: Literal["supported", "single_source", "contested", "unsupported", "refuted"]
    review_status: str
    evidence: list[dict]
    conflicts: list[dict]


class Claims(BaseModel):
    topic_id: str
    claims: list[Claim]


class Seed(BaseModel):
    topic_id: str
    calculations: list[dict]
    timeline: list[dict]
    unresolved_questions: list[dict]


IR = "knowledge_ir.claims.json"
LEDGER = "sources_ledger.json"
SEED = "computed_data.seed.json"
AMMO = "narrative_ammo.json"


def _hash(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _json(obj: dict) -> bytes:
    return (json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()


def _inside(root: Path, rel: str) -> Path:
    target = root / rel
    if not target.resolve().is_relative_to(root) or target.resolve() != target:
        raise ValueError(f"redirected path: {target}")
    return target


def _read_pages(path: Path, raw: bytes) -> str:
    text = raw.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n").strip()
    # Legacy exports contain repr(list[str]) in .md. Never evaluate code.
    if re.match(r"""^\[\s*['"]""", text) and text.endswith("]"):
        node = ast.parse(text, mode="eval").body
        if not isinstance(node, ast.List) or any(
            not isinstance(x, ast.Constant) or not isinstance(x.value, str) for x in node.elts
        ):
            raise ValueError(f"invalid page list: {path}")
        text = "\n\n".join(
            f"# Page {number}\n\n{x.value.strip()}"
            for number, x in enumerate(node.elts, 1) if x.value.strip()
        )
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _read_bundle(base: Path, project: str):
    raw = {"export_manifest.json": _inside(base, "export_manifest.json").read_bytes()}
    manifest = Manifest.model_validate_json(raw["export_manifest.json"])
    if manifest.topic_id != project or set(manifest.files) != {IR, LEDGER, SEED, AMMO}:
        raise ValueError("topic or v1 file set mismatch")
    for name, spec in manifest.files.items():
        data = _inside(base, name).read_bytes()
        if len(data) != spec.bytes or _hash(data) != spec.sha256:
            raise ValueError(f"size or sha256 mismatch: {name}")
        raw[name] = data

    ir = Claims.model_validate_json(raw[IR])
    seed = Seed.model_validate_json(raw[SEED])
    ammo = json.loads(raw[AMMO])
    payload = json.loads(raw[LEDGER])
    # The exporter writes explicit nulls for absent optional metadata.
    if not isinstance(payload, dict) or not isinstance(payload.get("records"), list):
        raise ValueError("invalid records")
    for index, item in enumerate(payload["records"]):
        if not isinstance(item, dict):
            raise ValueError("invalid ledger row")
        payload["records"][index] = {k: v for k, v in item.items() if v is not None}
    ledger = Ledger.model_validate(payload)
    if {ir.topic_id, seed.topic_id, ledger.product} != {project}:
        raise ValueError("inconsistent topic_id/product")
    if len({c.id for c in ir.claims}) != len(ir.claims):
        raise ValueError("duplicate claim ID")
    if len({r.asset_id for r in ledger.records}) != len(ledger.records):
        raise ValueError("duplicate asset ID")
    if not isinstance(ammo, list) or any(not isinstance(a, dict) for a in ammo):
        raise ValueError("invalid narrative_ammo")
    return raw, manifest, ir, ledger, seed, ammo


def _sources(base: Path, manifest: Manifest, ledger: Ledger, lesson: str, issues: list[str]):
    folder = _inside(base, "knowledge_pages")
    paths = sorted(folder.rglob("*.md"))
    if len(paths) != manifest.knowledge_pages_count or not paths:
        raise ValueError("missing or unexpected knowledge pages")
    reserved = {p.stem for p in paths if re.fullmatch(r"S\d{1,3}", p.stem)}
    ids = (f"S{i}" for i in range(1, 1000) if f"S{i}" not in reserved)
    files, pages, entries = {}, {}, []
    for path in paths:
        rel = path.relative_to(base).as_posix()
        raw = _inside(base, rel).read_bytes()
        body = _read_pages(path, raw)
        page = pages[rel] = {"input_sha256": _hash(raw)}
        if not body:
            issues.append(f"{rel}: no extracted text, inspect original")
            continue
        sid = path.stem if path.stem in reserved else next(ids, None)
        if not sid or sid in files:
            raise ValueError(f"duplicate or exhausted source IDs: {path}")
        # v1 has no page-to-asset foreign key. Match only unambiguous conventions.
        matches = [r for r in ledger.records if r.asset_id == f"art-{path.stem}"]
        if not matches and path.stem == "extracted":
            matches = [r for r in ledger.records if r.asset_id == path.parent.name + "-md"]
        record = matches[0] if len(matches) == 1 else None
        origin = f"imports/research/{manifest.topic_id}/{rel}"
        if record:
            page["candidate_asset_id"] = record.asset_id
            origin = record.source_url or origin
        else:
            issues.append(f"{rel}: no unique asset match")
        page["source_id"] = sid
        files[sid] = (body + "\n").encode()
        entries.append(SourceEntry(
            id=sid, kind="markdown", origin=origin, title=record.source if record else rel,
            local_path=f"authoring/sources/{sid}.md", sha256=_hash(files[sid]),
            fetched_at=record.captured_at.isoformat() if record and record.captured_at else manifest.exported_at,
            extractor="research-export-v1",
        ))
    if not entries:
        raise ValueError("no readable knowledge pages")
    sources = SourcesFile(lesson=lesson, sources=sorted(entries, key=lambda e: int(e.id[1:])))
    return sources, pages, {s.local_path: files[s.id] for s in sources.sources}


def _publish(root: Path, outputs: dict[str, bytes], dry_run: bool) -> str:
    """Exclusive creates, rollback this run's files on error. Commit sources.yaml last."""
    pending = {}
    for name, data in outputs.items():
        path = _inside(root, name)
        if path.exists():
            if path.read_bytes() != data:
                raise ValueError(f"conflict, refusing to overwrite: {path}")
        else:
            pending[path] = data
    if not pending:
        return "unchanged"
    if dry_run:
        return "would import"
    with ExitStack() as rollback:
        for path, data in pending.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as stream:
                rollback.callback(path.unlink, missing_ok=True)
                stream.write(data)
        rollback.pop_all()
    return "imported"


def import_research(root: Path, project: str, lesson: str, *, dry_run: bool = False) -> dict:
    if not re.fullmatch(SLUG_RE, lesson) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", project):
        raise ValueError("invalid project or lesson identifier")
    root = root.resolve()
    base = _inside(root, f"imports/research/{project}")
    target = _inside(root, f"lessons/{lesson}")
    spec = yaml.safe_load(_inside(target, "lesson.yaml").read_text(encoding="utf-8"))
    if not isinstance(spec, dict) or spec.get("lesson_id") != lesson or spec.get("status") != "draft":
        raise ValueError("expected an existing matching draft lesson")
    raw, manifest, ir, ledger, seed, ammo = _read_bundle(base, project)
    issues = list(manifest.validation_warnings)
    sources, pages, outputs = _sources(base, manifest, ledger, lesson, issues)
    origins = {}
    for source in sources.sources:
        first = origins.setdefault(source.origin, source.id)
        if first != source.id:
            issues.append(f"{first} and {source.id}: shared origin, check independence")
    for rows, key, evidence in [
        (seed.calculations, "calculation_id", "input_evidence_ids"),
        (seed.timeline, "event_id", "evidence_ids"),
    ]:
        for row in rows:
            if not row.get(key) or not isinstance(row.get(evidence), list):
                raise ValueError(f"invalid {key} or {evidence}")
            if not row[evidence]:
                issues.append(f"{row[key]}: no linked evidence, hold for review")
    report = {
        "lesson": lesson, "topic_id": project, "pages": pages,
        "page_hash_scope": "local receipt only, upstream manifest covers JSON files",
        "sources": len(sources.sources), "assets": len(ledger.records),
        "claims": dict(Counter(c.verification for c in ir.claims)),
        "review": dict(Counter(c.review_status for c in ir.claims)),
        "usage": "research inputs only, no editorial or release approval",
        "calculations": len(seed.calculations), "timeline": len(seed.timeline),
        "open_questions": len(seed.unresolved_questions), "narrative_items": len(ammo),
        "warnings": issues, "manifest_sha256": _hash(raw["export_manifest.json"]),
    }
    outputs.update({f"authoring/research/{name}": body for name, body in raw.items()})
    outputs["authoring/research/ledger.json"] = _json(ledger.model_dump(mode="json", exclude_none=True))
    outputs["authoring/research/import-report.json"] = _json(report)
    outputs["computed_data.json"] = raw[SEED]
    outputs["authoring/sources.yaml"] = yaml.safe_dump(
        sources.model_dump(mode="json"), allow_unicode=True, sort_keys=False,
    ).encode()
    return {"status": _publish(target, outputs, dry_run), **report}
