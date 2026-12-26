"""Enforce the build/ layout contract (docs/生产流水线-阶段与中间交付物.md §5).

Managed roots group lessons by project ID alongside shared tools and navigation::

    build/_engine-cache/   engine caches (rebuildable)
    build/_shared/         cross-lesson tool output, one subdirectory per tool
    build/_logs/           regression and run logs
    build/<series>/<slug>/          one directory per lesson

Loose files and ad-hoc folders fail: they are how three narration directories
ended up side by side with no way to tell which was current.

Inside a lesson the canonical stage directories are advisory; anything else is
listed so it can be migrated under build/<series>/<slug>/tmp/ in the next round.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

SHARED = {"_engine-cache", "_shared", "_logs"}
# Content-root directories that must never appear in the code workspace.
# Before the dual-root split, runtime/ lived at the repo root; a stray
# elevated run left ACL-locked tmp dirs there that ordinary users could
# not delete.  The code repo holds code, fixtures and docs only.
REPO_ROOT_FORBIDDEN = {
    "runtime", "build", "deliver", "scratch", "archive",
    "knowledge", "audio", "projects", "references",
}
LESSON_DIRS = {
    "authoring", "slides", "scenes", "animation", "blender", "narration",
    "tts", "subtitles", "contracts", "timeline", "design", "director",
    "animatic", "preview", "previews", "audio", "sound", "quality", "review",
    "final", "producer", "production", "runtime", "logs", "tmp", "storyboard",
    "qa", "brand", "reports", "release", "analysis", "probe", "frames",
    "stills", "contact", "episode", "public", "provenance", "code", "voice",
    "tools", "blueprint", "retime", "_review", "static-hold", "sample-frames",
    "pilot",
}


def is_link(path: Path) -> bool:
    """True for a symlink or a Windows junction; never follow it."""
    if path.is_symlink():
        return True
    checker = getattr(path, "is_junction", None)
    if callable(checker):
        try:
            return bool(checker())
        except OSError:
            return False
    return False


def tree_size(path: Path) -> int:
    """Bytes under a directory, without following links or junctions."""
    total = 0
    for current, dirnames, filenames in os.walk(path, followlinks=False):
        base = Path(current)
        for name in list(dirnames):
            if is_link(base / name):
                dirnames.remove(name)
        for name in filenames:
            item = base / name
            if is_link(item):
                continue
            total += item.stat().st_size
    return total


def project_ids(projects: Path | None) -> set[str]:
    if projects is None or not projects.is_dir():
        return set()
    ids = set()
    for manifest in projects.rglob("project.yaml"):
        try:
            data = yaml.safe_load(manifest.read_text(encoding="utf-8")) or {}
        except (OSError, yaml.YAMLError):
            continue
        value = str((data.get("project") or {}).get("id") or "").strip()
        if value:
            ids.add(value)
    return ids


def audit(
    build: Path,
    lessons: Path,
    fixtures: Path | None = None,
    projects: Path | None = None,
) -> tuple[list[str], list[str], int]:
    slugs = {p.name for p in lessons.iterdir() if p.is_dir()} if lessons.is_dir() else set()
    # Test fixtures are lessons too: check.ps1 rebuilds their media in the
    # content root before validating them.  Their slugs are declared by the
    # fixture directory, never guessed from a name prefix.
    fixture_slugs = (
        {p.name for p in fixtures.iterdir() if p.is_dir()}
        if fixtures is not None and fixtures.is_dir()
        else set()
    )
    project_slugs = project_ids(projects if projects is not None else build.parent / "projects")
    managed = bool(project_slugs & {"economic-stories", "automotive-aerodynamics", "ai-physics-system-engineering"})
    errors: list[str] = []
    advice: list[str] = []
    seen_lessons = 0
    for entry in sorted(build.iterdir()):
        if is_link(entry):
            # A junction at the top level can make an outside tree look like a
            # build area, and a size walk through it would count other data.
            errors.append(
                f"{entry.name} is a junction or symlink, not a real directory"
            )
            continue
        if managed:
            if entry.is_file() and entry.name in {"index.html", "package.json", "pnpm-lock.yaml"}:
                continue
            if entry.is_dir():
                if entry.name in {"css", "fonts", "katex", "node_modules"}:
                    continue
                if entry.name in project_slugs or entry.name == "_experiments":
                    for child in entry.iterdir():
                        if is_link(child) or child.suffix.lower() == ".lnk":
                            errors.append(f"{entry.name}/{child.name} must not be a link")
                        elif child.is_dir() and child.name in slugs:
                            seen_lessons += 1
                    continue
                if entry.name in slugs and entry.name not in fixture_slugs:
                    errors.append(f"{entry.name} belongs under its series directory")
                    continue
        if entry.is_dir():
            if (
                entry.name in SHARED
                or entry.name in slugs
                or entry.name in fixture_slugs
                or entry.name in project_slugs
            ):
                if entry.name in slugs:
                    seen_lessons += 1
                    for child in sorted(entry.iterdir()):
                        if is_link(child):
                            advice.append(
                                f"{entry.name}/{child.name}/ is a link and was not followed"
                            )
                        elif child.is_dir() and child.name not in LESSON_DIRS:
                            advice.append(f"{entry.name}/{child.name}/")
                continue
            size = tree_size(entry) / 1e6
            errors.append(
                f"{entry.name}/  ({size:.1f} MB) is neither a lesson slug, a project id "
                "nor a shared area"
            )
        else:
            errors.append(f"{entry.name} is a loose file at the build/ top level")
    if seen_lessons == 0 and slugs:
        advice.append("no lesson build directory exists yet")
    return errors, advice, len(slugs)


CACHE_ALLOWED_DIRS = {"webpack", "__pycache__"}
CACHE_FORBIDDEN_MEDIA_EXTS = {
    ".png", ".jpg", ".jpeg", ".webp", ".gif",
    ".mp4", ".mov", ".webm", ".mkv",
    ".wav", ".mp3", ".flac", ".m4a",
}


def repo_root_audit(workspace: Path) -> list[str]:
    """Course artifacts belong to the content root, never the code workspace."""
    errors: list[str] = []
    for name in sorted(REPO_ROOT_FORBIDDEN):
        if (workspace / name).exists():
            errors.append(
                f"{name}/ at the repo root belongs to the content root "
                "(config/local-paths.yaml content_root)"
            )
    if (workspace / "debug.log").exists():
        errors.append("debug.log is a stray run log; logs go to <content_root>/build/_logs/")
    lessons = workspace / "lessons"
    if lessons.is_dir():
        for entry in sorted(lessons.iterdir()):
            if entry.name != "README.md":
                errors.append(
                    f"lessons/{entry.name} is course content; it belongs under <content_root>/lessons/"
                )
    cache_dir = workspace / ".cache"
    if cache_dir.is_dir() and not is_link(cache_dir):
        for entry in sorted(cache_dir.iterdir()):
            if entry.is_dir() and entry.name in CACHE_ALLOWED_DIRS:
                continue
            if entry.is_dir():
                errors.append(
                    f".cache/{entry.name}/ is not an engine cache; course artifacts belong under <content_root>/build/"
                )
            elif entry.is_file() and (
                entry.suffix.lower() in CACHE_FORBIDDEN_MEDIA_EXTS
                or entry.suffix.lower() in {".py", ".ps1", ".txt", ".md", ".json", ".yaml"}
            ):
                errors.append(
                    f".cache/{entry.name} is a stray workspace file; put scratch work under <content_root>/build/"
                )
    return errors


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if "--selftest" in args:
        return selftest()
    if "--repo-root" in args:
        idx = args.index("--repo-root")
        workspace = Path(args[idx + 1]) if len(args) > idx + 1 else Path.cwd()
        errors = repo_root_audit(workspace)
        if errors:
            print(f"{len(errors)} course artifact(s) at the code workspace root:")
            for line in errors:
                print(f"  {line}")
            return 1
        print("repo root ok (no course artifacts in the code workspace)")
        return 0
    args = [a for a in args if not a.startswith("--")]
    build = Path(args[0]) if len(args) > 0 else Path("build")
    lessons = Path(args[1]) if len(args) > 1 else Path("lessons")
    fixtures = Path(args[2]) if len(args) > 2 else None
    projects = Path(args[3]) if len(args) > 3 else None
    if not build.is_dir():
        print(f"skip build layout (no {build})")
        return 0
    errors, advice, lesson_count = audit(build, lessons, fixtures, projects)
    if errors:
        print(f"{len(errors)} entry/entries at build/ top level break the layout contract:")
        for line in errors:
            print(f"  {line}")
        print("Use declared project directories, shared assets and registered test fixtures.")
        print("put transient output under build/_shared/<tool>/ or build/<series>/<slug>/tmp/")
        return 1
    print(f"build layout ok ({lesson_count} lesson dirs, {len(SHARED)} shared areas)")
    if advice:
        print(f"advisory: {len(advice)} non-canonical lesson subdirectories")
        for line in advice[:10]:
            print(f"  {line}")
        if len(advice) > 10:
            print(f"  ... and {len(advice) - 10} more")
    return 0


def _make_junction(link: Path, target: Path) -> bool:
    result = subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(link), str(target)],
        capture_output=True,
        text=True,
    )
    return result.returncode == 0 and is_link(link)


def selftest() -> int:
    """A check that cannot go red is not a check."""
    root = Path(tempfile.mkdtemp(prefix="build-layout-"))
    try:
        (root / "lessons" / "demo").mkdir(parents=True)
        build = root / "build"
        (build / "demo" / "final").mkdir(parents=True)
        (build / "_shared" / "golden").mkdir(parents=True)
        if audit(build, root / "lessons", root / "lessons")[0]:
            print("selftest FAIL: a clean tree was rejected")
            return 1
        projects = root / "projects"
        (projects / "topic").mkdir(parents=True)
        (projects / "topic" / "project.yaml").write_text(
            "project:\n  id: topic-demo\n", encoding="utf-8"
        )
        (build / "topic-demo" / "preview").mkdir(parents=True)
        if audit(build, root / "lessons", root / "lessons", projects)[0]:
            print("selftest FAIL: a declared project id was rejected")
            return 1
        managed_root = root / "managed"
        (managed_root / "economic-stories" / "demo").mkdir(parents=True)
        (managed_root / "index.html").touch()
        (projects / "series").mkdir()
        manifest = projects / "series" / "project.yaml"
        manifest.write_text("project: {id: economic-stories}", encoding="utf-8")
        if audit(managed_root, root / "lessons", projects=projects)[0]:
            return 1
        (managed_root / "demo").mkdir()
        if not audit(managed_root, root / "lessons", projects=projects)[0]:
            return 1
        manifest.unlink()
        (build / "demo" / "stills-old").mkdir()
        clean_errors, advice, _ = audit(build, root / "lessons", root / "lessons", projects)
        if clean_errors or "demo/stills-old/" not in advice:
            print("selftest FAIL: a non-canonical lesson subdirectory was not reported")
            return 1
        (build / "stray-run").mkdir()
        (build / "loose.log").write_text("x", encoding="utf-8")
        errors, _, _ = audit(build, root / "lessons", root / "lessons", projects)
        if len(errors) != 2 or not any("stray-run" in e for e in errors) or not any("loose.log" in e for e in errors):
            print(f"selftest FAIL: expected a stray directory and a loose file, got {errors}")
            return 1
        (build / "stray-run").rmdir()
        (build / "loose.log").unlink()

        outside = root / "outside"
        outside.mkdir()
        (outside / "payload.bin").write_bytes(b"payload")
        top_link = build / "linked"
        inner_link = build / "demo" / "linked-inner"
        made_top = _make_junction(top_link, outside) if os.name == "nt" else False
        made_inner = _make_junction(inner_link, outside) if os.name == "nt" else False
        try:
            if made_top:
                errors, _, _ = audit(build, root / "lessons", root / "lessons", projects)
                if not any("linked" in e and "junction" in e for e in errors):
                    print(f"selftest FAIL: a top-level junction was accepted: {errors}")
                    return 1
            else:
                print(
                    "selftest FAIL: the top-level junction case could not run; "
                    "the junction safety proof is unavailable"
                )
                return 1
            if is_link(top_link):
                os.rmdir(top_link)
            if made_inner:
                errors, advice, _ = audit(build, root / "lessons", root / "lessons", projects)
                if errors or not any("demo/linked-inner" in item for item in advice):
                    print(
                        "selftest FAIL: a junction inside a lesson was followed: "
                        f"errors={errors} advice={advice}"
                    )
                    return 1
            else:
                print(
                    "selftest FAIL: the lesson junction case could not run; "
                    "the junction safety proof is unavailable"
                )
                return 1
        finally:
            for link in (top_link, inner_link):
                if is_link(link):
                    os.rmdir(link)
        repo = root / "repo"
        (repo / "lessons").mkdir(parents=True)
        (repo / "lessons" / "README.md").write_text("pointer", encoding="utf-8")
        if repo_root_audit(repo):
            print("selftest FAIL: a clean code workspace was rejected")
            return 1
        (repo / "runtime").mkdir()
        (repo / "lessons" / "demo").mkdir()
        (repo / "debug.log").write_text("x", encoding="utf-8")
        repo_errors = repo_root_audit(repo)
        if len(repo_errors) != 3 or not any("runtime" in e for e in repo_errors):
            print(f"selftest FAIL: repo-root artifacts were accepted: {repo_errors}")
            return 1
        (repo / "runtime").rmdir()
        (repo / "lessons" / "demo").rmdir()
        (repo / "debug.log").unlink()
        if repo_root_audit(repo):
            print("selftest FAIL: a cleaned code workspace was still rejected")
            return 1
        print("build layout selftest PASS")
        return 0
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
