"""Unified production and maintenance CLI for CourseWorkspace and Content Root.

Mirrors the industrial physical separation architecture:
- Code Workspace (./ -> Git Remote)
- Content Root   (Resolved via config/local-paths.yaml or ./content_data)

Usage:
  python scripts/course_pipeline.py status
  python scripts/course_pipeline.py init-lesson T3-02 --dry-run
  python scripts/course_pipeline.py --course automotive-aerodynamics sync --all
  python scripts/course_pipeline.py clean-build --dry-run
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

# Ensure workspace root is in sys.path
WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
if str(WORKSPACE_ROOT) not in sys.path:
    sys.path.insert(0, str(WORKSPACE_ROOT))

import yaml

from scripts.check_build_layout import repo_root_audit
from scripts.resolve_paths import (
    get_content_root,
    get_course_map_path,
    get_episodes_dir,
    get_project_yaml_path,
    get_workspace_root,
)
from scripts.sync_episode_cards import sync_cards


PROTECTED_BUILD_DIRS = ("south-sea-bubble-8act", "tulip-mania", "mississippi-bubble")


def git_inventory(workspace: Path) -> list[str]:
    result = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=workspace, capture_output=True, check=True,
    )
    return [os.fsdecode(path) for path in result.stdout.split(b"\0") if path]


def cmd_status(args: argparse.Namespace) -> None:
    workspace = get_workspace_root()
    content_root = get_content_root(workspace)

    print("================================================================================")
    print(" Course Production Pipeline Status (Dual-Root Physical Separation Architecture) ")
    print("================================================================================")

    # 1. Roots & Junction
    print(f"\n[1. Workspace & Content Roots]")
    print(f"  • Code Workspace (Git Repo) : {workspace}")
    print(f"  • Content Root (Media/Data) : {content_root} {'[OK]' if content_root.exists() else '[NOT FOUND]'}")

    junction = workspace / "content_data"
    junction_ok = content_root.is_dir() and junction.is_dir() and junction.samefile(content_root)
    junction_msg = f"{junction} -> {junction.resolve()} (expected {content_root})"
    print(f"  • Directory Junction        : {'[OK]' if junction_ok else '[WARN]'} {junction_msg}")

    # Multi-root workspace file
    workspace_file = workspace / "CourseStudio.code-workspace"
    print(f"  • Multi-root Workspace File : {'[OK]' if workspace_file.exists() else '[MISSING]'} {workspace_file.name}")

    # 2. Course Project Status
    course_id = args.course
    print(f"\n[2. Course Project: {course_id}]")
    proj_yaml = get_project_yaml_path(course_id, workspace)
    if proj_yaml.exists():
        try:
            data = yaml.safe_load(proj_yaml.read_text(encoding="utf-8")) or {}
            course_cfg = data.get("production", {}).get("course", {})
            target_eps = course_cfg.get("lesson_count", {}).get("target", "N/A")
            sec_range = course_cfg.get("lesson_seconds", {})
            print(f"  • project.yaml              : [OK] (Target: {target_eps} episodes, Duration: {sec_range.get('min', 0)}s–{sec_range.get('max', 0)}s)")
        except Exception as e:
            print(f"  • project.yaml              : [ERROR reading: {e}]")
    else:
        print(f"  • project.yaml              : [NOT FOUND at {proj_yaml}]")

    # COURSE_MAP.md check
    course_map = get_course_map_path(course_id, workspace)
    if course_map.exists():
        map_text = course_map.read_text(encoding="utf-8")
        rows = [line for line in map_text.splitlines() if line.strip().startswith("|") and re_is_episode_row(line)]
        print(f"  • COURSE_MAP.md             : [OK] ({len(rows)} verified episodes)")
    else:
        rows = []
        print(f"  • COURSE_MAP.md             : [NOT FOUND at {course_map}]")

    # Episodes card directory
    episodes_dir = get_episodes_dir(course_id, workspace)
    if episodes_dir.exists():
        cards = list(episodes_dir.glob("*/card.yaml"))
        print(f"  • Episode Cards (card.yaml) : [OK] ({len(cards)} active slots)")
        if len(rows) > 0 and len(cards) < len(rows):
            print(f"    ↳ Notice: {len(rows) - len(cards)} episodes in map do not have cards yet. Run `python scripts/course_pipeline.py sync`.")
    else:
        print(f"  • Episode Cards             : [NOT FOUND at {episodes_dir}]")

    # 3. Git Boundary & Large File Security Audit
    print(f"\n[3. Git Isolation & Large File Security Audit]")
    failed = not content_root.is_dir() or (os.path.lexists(junction) and not junction_ok)
    root_errors = repo_root_audit(workspace)
    if root_errors:
        failed = True
        print(f"  • Repo Root Cleanliness     : [FAIL] course artifacts in the code workspace:")
        for line in root_errors:
            print(f"    ↳ {line}")
    else:
        print(f"  • Repo Root Cleanliness     : [PASS] No course artifacts at the code workspace root.")
    try:
        paths = git_inventory(workspace)
        forbidden_media_exts = {".mp4", ".mov", ".wav", ".mp3", ".gguf", ".safetensors", ".blend1"}
        leaked_media = [p for p in paths if Path(p).suffix.lower() in forbidden_media_exts]
        leaked_content = [p for p in paths if p.split("/")[0].lower() == "content_data"]

        if not leaked_media and not leaked_content:
            print(f"  • Large File Leak Guard     : [PASS] Zero media or content_data files tracked by Git.")
        else:
            failed = True
            if leaked_media:
                print(f"  • Large File Leak Guard     : [FAIL] Leaked media files detected: {leaked_media}")
            if leaked_content:
                print(f"  • Junction Leak Guard       : [FAIL] content_data is leaking into Git!")
        print(f"  • Git inventory             : {len(paths)} tracked or unignored paths.")
    except (OSError, subprocess.CalledProcessError) as e:
        failed = True
        print(f"  • Git Audit                 : [FAIL] Git check error: {e}")

    # 4. Storage & Build Directory Footprint
    print(f"\n[4. Content Storage Footprint]")
    build_dir = content_root / "build"
    deliver_dir = content_root / "deliver"
    if not getattr(args, "footprint", False):
        print("  Use status --footprint to scan build and deliver.")
    elif build_dir.exists():
        build_mb = sum(f.stat().st_size for f in build_dir.rglob("*") if f.is_file()) / (1024 * 1024)
        print(f"  • build/ (Intermediate)     : {build_mb:.1f} MiB (includes protected sources)")
    if getattr(args, "footprint", False) and deliver_dir.exists():
        deliver_mb = sum(f.stat().st_size for f in deliver_dir.rglob("*") if f.is_file()) / (1024 * 1024)
        print(f"  • deliver/ (Final Masters)  : {deliver_mb:.1f} MiB (permanent deliverables)")

    print("\n================================================================================")
    if failed:
        sys.exit(1)


def re_is_episode_row(line: str) -> bool:
    import re
    return bool(re.match(r"^\|\s*T\d+-\d{2}\s*\|", line))


def cmd_sync(args: argparse.Namespace) -> None:
    course_id = args.course
    modules = None if args.all or not args.modules else [m.strip().upper() for m in args.modules.split(",")]
    scope_str = "ALL 180 episodes" if modules is None else f"modules {modules}"
    print(f"Synchronizing episode cards with COURSE_MAP.md for course: {course_id} ({scope_str})...")
    sync_cards(course_id, modules=modules)
    print("Sync completed successfully.")


CACHE_DIRS = ("_engine-cache", "_logs", "_shared/tmp")
HISTORICAL = re.compile(r"^(?:aero-ch1-s1-1-poc$|t[01]-|t2-(?:0[1-9]|1[0-9])(?:-|$))", re.I)


def cmd_clean_build(args: argparse.Namespace) -> None:
    content_root = get_content_root().resolve()
    build_dir = (content_root / "build").resolve()
    if not build_dir.is_dir():
        print(f"build directory does not exist at {build_dir}")
        return
    if build_dir == content_root or not build_dir.is_relative_to(content_root):
        raise SystemExit(f"Refusing to clean build directory outside content root: {build_dir}")

    if build_dir != content_root / "build":
        raise SystemExit("Refusing to clean a redirected build root")
    dry_run = getattr(args, "dry_run", False)
    protected_roots = [(build_dir / slug).resolve() for slug in PROTECTED_BUILD_DIRS]
    for entry in build_dir.iterdir():
        if HISTORICAL.match(entry.name):
            protected_roots.append(entry.resolve())
            if dry_run:
                print(f"  Historical source, keep: {entry}")
    for relative in CACHE_DIRS:
        target_path = build_dir / relative
        if not target_path.exists():
            continue
        resolved = target_path.resolve()
        # Compare resolved paths so a cache junction cannot lead into a film's source files.
        if any(resolved.is_relative_to(root) or root.is_relative_to(resolved) for root in protected_roots):
            print(f"  Keeping protected source: {target_path} -> {resolved}")
            continue
        if (resolved != target_path or not resolved.is_relative_to(build_dir)
                or not resolved.is_dir() or target_path.parent.resolve() != target_path.parent):
            print(f"  Skipping redirected cache: {target_path} -> {resolved}")
            continue
        if dry_run:
            print(f"  Would clean: {resolved}")
            continue
        print(f"  Removing: {resolved}")
        shutil.rmtree(resolved)
        resolved.mkdir(parents=True, exist_ok=True)
    print("Dry run complete. No files changed." if dry_run else "Build cache cleanup complete.")


def main() -> None:
    # Redirected stdout on Windows defaults to the ANSI codepage (GBK here);
    # the status report prints bullets and en-dashes that it cannot encode.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Course Production Pipeline CLI")
    parser.add_argument("--course", default="automotive-aerodynamics", help="Course ID")
    subparsers = parser.add_subparsers(dest="command")

    status = subparsers.add_parser("status", help="Inspect pipeline, junction, git isolation and course status")
    status.add_argument("--footprint", action="store_true", help="Also scan build and deliver sizes")
    init = subparsers.add_parser("init-lesson", help="Start a new lesson from the signed course master and its card")
    init.add_argument("episode")
    init.add_argument("--dry-run", action="store_true")
    sync_parser = subparsers.add_parser("sync", help="Synchronize COURSE_MAP.md to episode cards")
    sync_parser.add_argument("--modules", default=None, help="Comma-separated module IDs to sync (e.g. T1,T2,T3,T4). If omitted or with --all, syncs all.")
    sync_parser.add_argument("--all", action="store_true", help="Sync all 180 episodes across all modules")
    clean = subparsers.add_parser("clean-build", help="Clean only the three shared caches")
    clean.add_argument("--dry-run", action="store_true", help="Show targets without deleting anything")

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(1)

    if args.command == "init-lesson":
        # ProjectSpec needs the same Pydantic version as CourseControl.
        venv = WORKSPACE_ROOT / "CourseControl/.venv"
        python = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        if python.is_file() and Path(sys.prefix).resolve() != venv.resolve():
            sys.exit(subprocess.call([str(python), "-B", __file__, *sys.argv[1:]]))
        sys.path.insert(0, str(WORKSPACE_ROOT / "CourseControl/src"))
        from course_control.production.master import initialize, needs_reference
        root = get_content_root().resolve()
        target, policy = initialize(root, args.course, args.episode, args.dry_run)
        print("Would initialize" if args.dry_run else "Initialized", target,
              policy["version"], policy["theme"], policy["voice_bible"])
        if needs_reference(args.course, args.episode):
            folder = root / "projects" / args.course
            course = yaml.safe_load((folder / "project.yaml").read_text(encoding="utf8"))["production"]["course"]
            ref = course["production_reference"]
            print("Accepted reference", ref["episode"], ref["edition"], folder / ref["guide"])
        guide = root / "templates/render-standard/书籍拆解课程制作指南.md"
        if guide.is_file():
            print("Book-based course guide", guide)
    elif args.command == "status":
        cmd_status(args)
    elif args.command == "sync":
        cmd_sync(args)
    elif args.command == "clean-build":
        cmd_clean_build(args)


if __name__ == "__main__":
    main()
