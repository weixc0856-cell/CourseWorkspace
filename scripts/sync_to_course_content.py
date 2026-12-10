"""Live synchronization script from a local slide directory to <content_root>/build/<slug>/.

Watches a source slide directory and mirrors every new or updated file to
<content_root>/build/<slug>/ immediately, ensuring all process assets
and deliverables live strictly inside the configured content root.
"""
from __future__ import annotations

import argparse
import shutil
import sys
import time
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
if str(WORKSPACE_ROOT) not in sys.path:
    sys.path.insert(0, str(WORKSPACE_ROOT))

from scripts.resolve_paths import get_content_root


def sync_once(src_dir: Path, dst_dir: Path) -> int:
    if not src_dir.exists():
        return 0
    copied = 0
    for src_path in src_dir.rglob("*"):
        if src_path.is_file():
            rel = src_path.relative_to(src_dir)
            dst_path = dst_dir / rel
            if (
                (not dst_path.exists())
                or (src_path.stat().st_mtime > dst_path.stat().st_mtime)
                or (src_path.stat().st_size != dst_path.stat().st_size)
            ):
                dst_path.parent.mkdir(parents=True, exist_ok=True)
                try:
                    shutil.copy2(src_path, dst_path)
                    copied += 1
                except OSError:
                    pass
    return copied


def run_loop(src_dir: Path, dst_dir: Path, interval_sec: float = 3.0) -> None:
    print("=" * 60)
    print(f"Live Sync to {dst_dir}")
    print(f"Source: {src_dir}")
    print(f"Target: {dst_dir}")
    print("=" * 60)

    initial = sync_once(src_dir, dst_dir)
    print(f"[Initial Sync] {initial} files copied/updated.")

    while True:
        c = sync_once(src_dir, dst_dir)
        if c > 0:
            print(f"[{time.strftime('%H:%M:%S')}] Synced {c} updated files to Content Root.")
        time.sleep(interval_sec)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Live-sync a slide source directory into <content_root>/build/<lesson>.")
    parser.add_argument("--lesson", default="t1-01-why-aerodynamics", help="Lesson slug")
    parser.add_argument("--src", type=Path, required=True, help="Source directory to watch")
    parser.add_argument("--interval", type=float, default=3.0, help="Polling interval in seconds")
    args = parser.parse_args()
    target = get_content_root(WORKSPACE_ROOT) / "build" / args.lesson
    run_loop(args.src, target, args.interval)
