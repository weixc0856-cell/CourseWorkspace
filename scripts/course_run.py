"""Run one lesson's production stages from the workspace root.

The runner is the thin, deterministic execution layer over a lesson's own
stage commands (see ``docs`` and the course production guide).  It:

* fingerprints every stage input and output, so an unchanged stage is
  *verified* instead of re-run, and any changed input invalidates everything
  downstream of it;
* refuses to enter a gated stage without a human approval record that covers
  the exact reviewed artifact bytes;
* writes one receipt per stage into the build directory.

It **never** writes an approval.  Only a person records one, after reviewing
the artifact page by page::

    python scripts/course_run.py <config.json> --approve-gate storyboard \\
        --by "Wayne" --note "reviewed page by page"

Typical use::

    python scripts/course_run.py <config.json> --until storyboard
    python scripts/course_run.py <config.json> --status
    python scripts/course_run.py <config.json> --force

Run from the workspace root: lesson commands may read ``config/`` relative to
the current directory.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

# Stage order for the T3+ automotive course line.  A stage may be absent from
# a config until its adapter exists; requesting it then fails loudly.
STAGES = ("evidence", "storyboard", "preflight", "render", "qc", "package")

# Same rule as course_control.quality.evidence.is_named_approver: a sign-off
# must name a person, not a role or a machine.
MACHINE_APPROVERS = {
    "",
    "owner",
    "unassigned",
    "human",
    "system",
    "claude",
    "claude code",
    "ai",
    "assistant",
    "automation",
    "bot",
    "n/a",
    "none",
    "unknown",
}


def is_named_approver(value: object) -> bool:
    text = str(value or "").strip()
    return bool(text) and text.lower() not in MACHINE_APPROVERS


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fingerprint(data: object) -> str:
    payload = json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def snapshot(paths: list[Path], root: Path) -> dict[str, str]:
    """Hash every non-empty file and key it by its path relative to *root*."""
    if not paths:
        raise ValueError("empty artifact list")
    result: dict[str, str] = {}
    for path in paths:
        resolved = Path(path).resolve()
        if not resolved.is_file() or resolved.stat().st_size == 0:
            raise ValueError(f"missing or empty artifact: {resolved}")
        try:
            key = resolved.relative_to(root.resolve()).as_posix()
        except ValueError:
            key = resolved.as_posix()
        result[key] = digest(resolved)
    return result


def load_config(config: Path) -> tuple[Path, Path, Path, dict]:
    config = config.resolve()
    if not config.is_file():
        raise SystemExit(f"missing production config: {config}")
    spec = json.loads(config.read_text("utf-8-sig"))
    base = config.parent
    build = (base / spec["build"]).resolve()
    return config, base, build, spec


def _output_paths(build: Path, names: list[str]) -> list[Path]:
    paths: list[Path] = []
    for raw in names:
        candidate = (build / raw).resolve()
        if candidate != build and build not in candidate.parents:
            raise ValueError(f"output escapes the build directory: {raw}")
        paths.append(candidate)
    return paths


def _input_paths(base: Path, names: list[str]) -> list[Path]:
    return [(base / raw).resolve() for raw in names]


def _initial_chain(config: Path) -> str:
    runner = Path(__file__).resolve()
    return fingerprint({"config": digest(config), "runner": digest(runner)})


def _gate_spec(gate: object) -> tuple[str, list[str]]:
    if isinstance(gate, str):
        return gate, []
    if not isinstance(gate, dict) or not gate.get("name"):
        raise ValueError(f"invalid gate definition: {gate!r}")
    return str(gate["name"]), [str(x) for x in (gate.get("reviewed") or [])]


def check_approval(base: Path, build: Path, stage: str, gate: object) -> None:
    """Fail closed unless a named person approved the reviewed artifacts."""
    name, reviewed = _gate_spec(gate)
    record = base / f"{name}.approval.json"
    if not record.is_file():
        raise SystemExit(
            f"blocked: {stage} requires signed '{name}' "
            f"(missing {record.name}; a person records it with --approve-gate)"
        )
    try:
        data = json.loads(record.read_text("utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise SystemExit(f"blocked: unreadable approval record {record}: {exc}")
    if data.get("gate") != name:
        raise SystemExit(f"blocked: {record.name} is for gate {data.get('gate')!r}, not {name!r}")
    if data.get("decision") != "approved":
        raise SystemExit(f"blocked: {name} was not approved ({data.get('decision')!r})")
    if not is_named_approver(data.get("approver")):
        raise SystemExit(f"blocked: {name} approval must name a person, not {data.get('approver')!r}")
    recorded = data.get("sha256") or {}
    for rel in reviewed:
        path = (build / rel).resolve()
        if not path.is_file():
            raise SystemExit(f"blocked: reviewed artifact is missing: {rel}")
        if recorded.get(rel) != digest(path):
            raise SystemExit(
                f"blocked: reviewed artifact changed since {name} approval: {rel}"
            )


def _run_stage(
    name: str,
    stage: dict,
    config: Path,
    base: Path,
    build: Path,
    chain: str,
) -> tuple[str, dict[str, str]]:
    inputs = _input_paths(base, stage.get("inputs") or [])
    try:
        input_hashes = snapshot(inputs, base)
    except ValueError as exc:
        raise SystemExit(f"{name}: {exc}")
    try:
        outputs = _output_paths(build, stage.get("outputs") or [])
    except ValueError as exc:
        raise SystemExit(f"{name}: {exc}")
    key = fingerprint([chain, input_hashes])
    receipt = build / f"{name}.run.json"

    if receipt.exists():
        old = json.loads(receipt.read_text("utf-8"))
        if old.get("key") == key and _outputs_unchanged(old, outputs, build):
            print(f"{name}: verified")
            return key, old["outputs"]

    receipt.unlink(missing_ok=True)  # a failed run must not leave stale state
    commands = stage.get("commands") or []
    if not commands:
        raise SystemExit(f"{name}: no commands configured")
    replacements = {
        "{python}": sys.executable,
        "{lesson}": str(base),
        "{build}": str(build),
    }
    env = dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1", PYTHONOPTIMIZE="0")
    started = time.monotonic()
    for command in commands:
        args = []
        for arg in command:
            for token, value in replacements.items():
                arg = arg.replace(token, value)
            args.append(arg)
        subprocess.run([str(a) for a in args], check=True, env=env)
    if fingerprint([chain, snapshot(inputs, base)]) != key:
        raise SystemExit(f"{name}: inputs changed while the stage was running")
    try:
        result = snapshot(outputs, build)
    except ValueError as exc:
        raise SystemExit(f"{name}: {exc}")
    record = {
        "stage": name,
        "key": key,
        "outputs": result,
        "seconds": round(time.monotonic() - started, 3),
        "finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    tmp = receipt.with_suffix(".tmp")
    tmp.write_text(json.dumps(record, ensure_ascii=False, indent=2), "utf-8")
    tmp.replace(receipt)
    print(f"{name}: built ({record['seconds']:g}s)")
    return key, result


def _outputs_unchanged(old: dict, outputs: list[Path], build: Path) -> bool:
    try:
        return old.get("outputs") == snapshot(outputs, build)
    except ValueError:
        return False


def run(config: Path, until: str = "storyboard", force: bool = False) -> None:
    if until not in STAGES:
        raise SystemExit(f"unknown stage: {until}")
    config, base, build, spec = load_config(config)
    build.mkdir(parents=True, exist_ok=True)
    config_digest = _initial_chain(config)
    chain = config_digest
    gate_map = spec.get("gates") or {}
    for name in STAGES:
        if name in gate_map:
            check_approval(base, build, name, gate_map[name])
        stage = (spec.get("stages") or {}).get(name)
        if not stage:
            raise SystemExit(f"missing adapter for stage '{name}'")
        if force and (build / f"{name}.run.json").exists():
            (build / f"{name}.run.json").unlink()
        key, outputs = _run_stage(name, stage, config, base, build, chain)
        chain = fingerprint([key, outputs])
        if name == until:
            return
    raise SystemExit(f"stage not reached: {until}")


def status(config: Path) -> int:
    config, base, build, spec = load_config(config)
    gates = spec.get("gates") or {}
    chain = _initial_chain(config)
    rows: list[tuple[str, str, str]] = []
    for name in STAGES:
        stage = (spec.get("stages") or {}).get(name)
        gate_text = "-"
        if name in gates:
            try:
                check_approval(base, build, name, gates[name])
                gate_text = "signed"
            except SystemExit as exc:
                gate_text = str(exc)
        if not stage:
            rows.append((name, "no adapter", gate_text))
            break
        receipt = build / f"{name}.run.json"
        if not receipt.is_file():
            rows.append((name, "not run", gate_text))
            continue
        try:
            old = json.loads(receipt.read_text("utf-8"))
            inputs = _input_paths(base, stage.get("inputs") or [])
            outputs = _output_paths(build, stage.get("outputs") or [])
            key = fingerprint([chain, snapshot(inputs, base)])
            state = "fresh" if old.get("key") == key and _outputs_unchanged(old, outputs, build) else "stale"
            chain = fingerprint([old.get("key"), old.get("outputs")])
        except (ValueError, KeyError, json.JSONDecodeError):
            state = "unreadable"
        rows.append((name, state, gate_text))
    width = max(len(name) for name, _, _ in rows)
    print(f"config: {config}")
    print(f"build:  {build}")
    for name, state, gate_text in rows:
        print(f"  {name:<{width}}  {state:<12}  gate: {gate_text}")
    return 0


def approve(config: Path, gate: str, by: str, note: str) -> int:
    """Record a person's decision for a gate; hashes the reviewed artifacts."""
    config, base, build, spec = load_config(config)
    gates = spec.get("gates") or {}
    matches = [spec_item for spec_item in gates.values() if _gate_spec(spec_item)[0] == gate]
    if not matches:
        known = sorted({_gate_spec(item)[0] for item in gates.values()})
        raise SystemExit(f"unknown gate '{gate}' (configured: {', '.join(known) or 'none'})")
    if not is_named_approver(by):
        raise SystemExit(f"--by must name a person, not {by!r}")
    name, reviewed = _gate_spec(matches[0])
    if not reviewed:
        raise SystemExit(f"gate '{gate}' declares no reviewed artifacts")
    hashes = {}
    for rel in reviewed:
        path = (build / rel).resolve()
        if not path.is_file():
            raise SystemExit(f"reviewed artifact is missing: {path}")
        hashes[rel] = digest(path)
    record = base / f"{gate}.approval.json"
    payload = {
        "gate": gate,
        "decision": "approved",
        "approver": by.strip(),
        "approved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sha256": hashes,
        "note": note,
    }
    record.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", "utf-8")
    print(f"recorded: {record}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("config", type=Path)
    parser.add_argument("--until", choices=STAGES, default="storyboard")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--status", action="store_true")
    parser.add_argument("--approve-gate", default="", help="gate name configured in the production config")
    parser.add_argument("--by", default="")
    parser.add_argument("--note", default="")
    args = parser.parse_args(argv)
    if args.status:
        return status(args.config)
    if args.approve_gate:
        return approve(args.config, args.approve_gate, args.by, args.note)
    run(args.config, args.until, args.force)
    return 0


if __name__ == "__main__":
    sys.exit(main())
