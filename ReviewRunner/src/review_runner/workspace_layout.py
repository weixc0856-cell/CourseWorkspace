"""Resolve the CourseWorkspace content root.

Mirrors ``CourseControl/src/course_control/platform/workspace_layout.py``;
ReviewRunner is a standalone package, so the small resolver is mirrored rather
than imported.
Order: dev mode > ``COURSEWORKSPACE_CONTENT_ROOT`` > ``config/local-paths.yaml``
> ``content_data/`` junction > workspace.
"""

from __future__ import annotations

import os
from pathlib import Path

import yaml

CONFIG_REL = Path("config/local-paths.yaml")
ENV_VAR = "COURSEWORKSPACE_CONTENT_ROOT"
MODE_ENV = "COURSEWORKSPACE_MODE"
DEV_ROOT_ENV = "COURSEWORKSPACE_DEV_ROOT"
DEV_WORKSPACE_ENV = "COURSEWORKSPACE_DEV_WORKSPACE"
KEY = "content_root"


def content_root(workspace: Path) -> Path:
    workspace = Path(workspace).resolve()
    if os.environ.get(MODE_ENV, "").strip().lower() == "dev":
        dev_root = os.environ.get(DEV_ROOT_ENV)
        dev_workspace = os.environ.get(DEV_WORKSPACE_ENV)
        if not dev_root or not dev_workspace:
            raise RuntimeError(
                "dev mode requires COURSEWORKSPACE_DEV_ROOT and COURSEWORKSPACE_DEV_WORKSPACE"
            )
        if workspace == Path(dev_workspace).resolve():
            return Path(dev_root).expanduser().resolve()
    env = os.environ.get(ENV_VAR)
    if env:
        return Path(env).expanduser().resolve()
    config = workspace / CONFIG_REL
    value = None
    if config.is_file():
        try:
            data = yaml.safe_load(config.read_text(encoding="utf-8")) or {}
        except (OSError, yaml.YAMLError):
            data = {}
        if isinstance(data, dict):
            value = data.get(KEY)
    if value:
        candidate = Path(str(value)).expanduser()
        return candidate.resolve() if candidate.is_absolute() else (workspace / candidate).resolve()
    content_data = workspace / "content_data"
    if content_data.is_dir() and (content_data / "projects").exists():
        return content_data.resolve()
    return workspace
