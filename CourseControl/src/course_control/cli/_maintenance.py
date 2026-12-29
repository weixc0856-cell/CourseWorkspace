"""Local CLI counters and diagnostics. Never write to course content."""
from contextlib import closing, contextmanager
from datetime import datetime, timezone
import importlib.util
from pathlib import Path
import shutil
import sqlite3
import sys
from time import monotonic

import typer
import yaml

from ..platform.workspace_layout import content_root
from ..rendering.renderers import RENDERER_CAPABILITIES


@contextmanager
def track(root, action):
    start = monotonic()
    code = 1
    try:
        yield
        code = 0
    except typer.Exit as exc:
        code = exc.exit_code
        raise
    finally:
        try:
            now = datetime.now(timezone.utc).isoformat()
            folder = root / "runtime" / "maintenance"
            folder.mkdir(parents=True, exist_ok=True)
            with closing(sqlite3.connect(folder / "usage.sqlite3", timeout=2)) as db, db:
                db.execute("""CREATE TABLE IF NOT EXISTS usage(
                    action TEXT PRIMARY KEY, calls INTEGER, failures INTEGER,
                    last_call TEXT, last_success TEXT, last_code INTEGER, elapsed REAL)""")
                db.execute("""INSERT INTO usage VALUES (?,1,?,?,?,?,?)
                    ON CONFLICT(action) DO UPDATE SET calls=calls+1,
                    failures=failures+excluded.failures, last_call=excluded.last_call,
                    last_success=coalesce(excluded.last_success,last_success),
                    last_code=excluded.last_code, elapsed=excluded.elapsed""",
                    (action, int(code != 0), now, now if code == 0 else None,
                     code, round(monotonic()-start, 3)))
        except (OSError, sqlite3.Error) as error:
            typer.echo(f"Usage counters unavailable: {error}", err=True)


def usage(root, actions):
    path = root / "runtime/maintenance/usage.sqlite3"
    records = {}
    if path.is_file():
        with closing(sqlite3.connect(path.as_uri()+"?mode=ro", uri=True)) as db:
            db.row_factory = sqlite3.Row
            records = {row["action"]: dict(row) for row in db.execute("SELECT * FROM usage")}
    now = datetime.now(timezone.utc)
    for name in sorted(set(actions) | records.keys()):
        row = records.setdefault(name, {"calls": 0})
        if not row["calls"]:
            row["status"] = "unobserved"
        elif row["last_code"]:
            row["status"] = "last_call_failed"
        else:
            age = (now - datetime.fromisoformat(row["last_call"])).days
            row["status"] = "review_idle" if age >= 30 else "observed"
    return {"scope":"pipeline and external CLI only", "auto_retire":False, "actions":records}


def doctor(root, *, core=False):
    config = root / "config/local-paths.yaml"
    cfg = (yaml.safe_load(config.read_text("utf-8-sig")) or {}) if config.exists() else {}
    tools = ["node", "git", "ffmpeg", "ffprobe"]
    if not core:
        tools.append("uv")
    checks = {tool:bool(shutil.which(tool)) for tool in tools}
    checks["workspace"] = (root / cfg.get("workspace", ".")).resolve() == root
    checks["content_root"] = content_root(root).is_dir()
    for name, rel in [("course_control","CourseControl/src"),("ai_runtime","shared/ai_runtime/src"),
                      ("scene_expr","shared/scene_expr/src")]:
        spec = importlib.util.find_spec(name)
        checks[name] = bool(spec and spec.origin and Path(spec.origin).resolve().is_relative_to(root/rel))
    paths = ["RemotionStudio/node_modules/remotion/package.json"]
    if not core:
        paths.extend(["MotionStudio/node_modules/@motion-canvas/core/package.json",
                      "integrations/registry.json", "ManimSandbox/uv.lock"])
    for rel in paths:
        checks[rel] = (root/rel).is_file()
    missing = []
    def visit(data, prefix=""):
        for key, value in data.items():
            if isinstance(value, dict):
                visit(value, prefix+key+".")
            elif isinstance(value,str) and Path(value).is_absolute() and not Path(value).exists():
                missing.append(prefix+key)
    visit(cfg)
    return {"workspace":str(root), "python":sys.executable, "content":str(content_root(root)),
            "required":checks, "missing_config_paths":missing, "ok":all(checks.values())}


def overlap():
    return {engine:{"capabilities":sorted(caps),
                    "also_declared_by":{other: sorted(caps & theirs)
                        for other,theirs in RENDERER_CAPABILITIES.items() if engine != other and caps & theirs}}
            for engine,caps in RENDERER_CAPABILITIES.items()}
