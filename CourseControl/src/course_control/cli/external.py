"""Workspace-relative entry point for the isolated integration tools."""
from pathlib import Path
import subprocess
import sys

import typer

from . import app
from ._maintenance import track


@app.command("external")
def external(action: str = typer.Argument("list"), name: str = typer.Argument("")) -> None:
    """List, verify, audit, catalog, probe, preview or smoke-test external candidates."""
    command = vendor_command(action, name)
    with track(ROOT, "external."+action):
        raise typer.Exit(subprocess.call(command, cwd=ROOT))


EXTERNAL_ACTIONS = ("list", "verify", "audit", "catalog", "probe", "smoke", "preview")
ROOT = Path(__file__).resolve().parents[4]


def vendor_command(action: str, name: str = "") -> list[str]:
    if action not in EXTERNAL_ACTIONS:
        raise typer.BadParameter("Use list, verify, audit, catalog, probe, preview or smoke")
    args = [sys.executable, "-B", "-X", "utf8", str(ROOT / "integrations/vendor.py"), action]
    if name:
        if action == "preview":
            args.append("--template")
        args.append(name)
    return args
