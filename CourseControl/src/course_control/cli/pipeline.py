"""Thin, non-publishing facade over existing workspace operations."""
from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
from time import monotonic
from uuid import uuid4

import typer

from . import app
from .external import EXTERNAL_ACTIONS, vendor_command
from ._maintenance import doctor, overlap, track, usage
from ..platform.atomic import write_json_atomic
from ..rendering.engine_router import VisualRequirement, route_engine

ROOT = Path(__file__).resolve().parents[4]
MAINTENANCE = {"doctor":"Check workspace paths and tool availability",
               "usage":"Show local command counts and idle flags",
               "overlap":"Compare declared renderer capabilities"}
ACTIONS = {
    **MAINTENANCE,
    "route": "Recommend an existing engine for a shot kind",
    "assets": "Find reusable assets by keyword",
    "media": "Read a lesson's media inventory by slug",
    "components": "List standalone Remotion previews",
    "templates": "List candidate Explainer templates",
    "check": "Check assets, bundles and vendor pins. Use --core for environment and bundles only",
    "compare": "Compare three isolated animation paths over two runs",
    "smoke": "Run checks then isolated synthetic render and look QA",
}


def tasks(action: str, value: str = "") -> dict[str, list[str]]:
    py = [sys.executable, "-B", "-X", "utf8"]
    assets = [*py, "scripts/asset_review.py"]
    gallery = ["node", "RemotionStudio/scripts/preview-gallery.cjs"]
    if action == "assets":
        return {"assets": [*assets, "--", value] if value else assets}
    if action == "media":
        if not value or value in {".", ".."} or any(c in value for c in "/\\:"):
            raise ValueError("Expected a lesson slug")
        return {"media": [*py, "scripts/media_review.py", "inventory", "--", value]}
    if value:
        raise ValueError("Unexpected extra argument")
    if action == "components":
        return {"components": gallery}
    if action == "templates":
        return {"templates": vendor_command("catalog", "explainer-video")}
    if action == "compare":
        return {"compare": [*py, "integrations/compare.py"]}
    if action not in {"check", "smoke"}:
        raise ValueError("Unknown pipeline action")
    checks = {
        "asset_inventory": assets,
        "asset_index": [*assets, "--check-blender"],
        "component_bundles": [*gallery, "--check"],
        "vendor_pins": vendor_command("verify"),
    }
    if action == "smoke":
        checks["synthetic_render"] = vendor_command("smoke")
    return checks


def report_for(action: str, *, core: bool = False) -> dict:
    if core and action != "check":
        raise ValueError("--core requires check")
    report = {"action": action, "scope": "core" if core else "full",
              "release": False, "started": datetime.now(timezone.utc).isoformat(),
              "checks": {}, "ok": True}
    if core:
        start = monotonic()
        try:
            env = doctor(ROOT, core=True)
            report["ok"] = env["ok"]
            report["checks"]["environment"] = dict(env, status="passed" if env["ok"] else "failed")
        except Exception as exc:
            report["ok"] = False
            report["checks"]["environment"] = {"status": "failed", "error": str(exc)}
        report["checks"]["environment"]["seconds"] = round(monotonic() - start, 3)
        commands = {"component_bundles": [*tasks("components")["components"], "--check"]}
    else:
        commands = tasks(action)
    for name, command in commands.items():
        if name == "synthetic_render" and not report["ok"]:
            report["checks"][name] = {"status": "skipped", "reason": "preflight failed"}
            continue
        start = monotonic()
        try:
            result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True,
                                    encoding="utf8", errors="replace", timeout=180)
            row = {"status": "passed" if result.returncode == 0 else "failed",
                   "code": result.returncode, "stdout": result.stdout, "stderr": result.stderr}
        except (OSError, subprocess.TimeoutExpired) as exc:
            row = {"status": "failed", "error": str(exc)}
        row["seconds"] = round(monotonic() - start, 3)
        report["checks"][name] = row
        report["ok"] &= row["status"] == "passed"
    return report


@app.command("pipeline")
def pipeline(action: str = typer.Argument("list"), value: str = typer.Argument(""),
             core: bool = typer.Option(False, "--core", help="Only check the core environment and Remotion bundles"),
             needs_3d: bool = typer.Option(False, "--3d"),
             existing_motion: bool = typer.Option(False, "--existing-motion")) -> None:
    """Inspect routing, assets and previews or run isolated checks. Never publishes."""
    if core and (action != "check" or value):
        raise typer.BadParameter("--core requires check without extra arguments")
    if action != "route" and (needs_3d or existing_motion):
        raise typer.BadParameter("Routing flags require route")
    if action == "list" and not value:
        typer.echo(json.dumps(ACTIONS, indent=2))
        return
    if action in MAINTENANCE and not value:
        keys = ["pipeline."+key for key in ACTIONS if key not in MAINTENANCE]
        keys.append("pipeline.check.core")
        keys.extend("external."+key for key in EXTERNAL_ACTIONS)
        data = {"doctor": lambda: doctor(ROOT), "usage": lambda: usage(ROOT, keys),
                "overlap": overlap}[action]()
        typer.echo(json.dumps(data, indent=2, ensure_ascii=False))
        if action == "doctor" and not data["ok"]:
            raise typer.Exit(1)
        return
    if action not in ACTIONS or action in MAINTENANCE:
        raise typer.BadParameter("Invalid action or extra argument")
    with track(ROOT, "pipeline.check.core" if core else "pipeline."+action):
        dispatch(action, value, needs_3d, existing_motion, core=core)


def dispatch(action, value, needs_3d, existing_motion, *, core=False):
    if action == "route":
        if not value.strip():
            raise typer.BadParameter("Expected a shot kind")
        requirement = VisualRequirement(kind=value, needs_3d=needs_3d,
                                        has_existing_motion_asset=existing_motion)
        typer.echo(json.dumps(asdict(route_engine(requirement)), indent=2))
        return
    if action not in {"check", "smoke"}:
        try:
            commands = tasks(action, value)
        except ValueError as exc:
            raise typer.BadParameter(str(exc)) from exc
        raise typer.Exit(subprocess.call(next(iter(commands.values())), cwd=ROOT))
    if value:
        raise typer.BadParameter("Unexpected extra argument")
    report = report_for(action, core=core)
    folder = ROOT / "runtime/pipeline-reports"
    folder.mkdir(parents=True, exist_ok=True)
    prefix = "core" if core else action
    path = folder / f"{prefix}-{uuid4().hex}.json"
    write_json_atomic(path, report)
    for key, row in report["checks"].items():
        typer.echo(f"{key}  {row['status']}")
        if row.get("missing_config_paths"):
            typer.echo("Missing configured paths: " + ", ".join(row["missing_config_paths"]))
    typer.echo(str(path))
    raise typer.Exit(0 if report["ok"] else 1)
