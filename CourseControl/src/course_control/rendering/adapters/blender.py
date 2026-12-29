from __future__ import annotations

import time
from pathlib import Path

from course_control.rendering.blender_task import BlenderTaskError, load_blender_task
from course_control.content.contracts import Status
from course_control.content.paths import LessonPaths
from course_control.platform.timeouts import resolve_timeout
from course_control.platform.utils import run_command, which_command
from course_control.rendering.adapters.base import StageOutcome, reusable_by_time, selected, verify_media


def run(paths: LessonPaths) -> StageOutcome:
    shots = [shot for shot in paths.storyboard.shots if selected(paths, shot.id) and shot.engine == "blender"]
    if not shots:
        return StageOutcome("render:blender", Status.NOT_APPLICABLE)

    started = time.monotonic()
    log_dir = paths.build_root / "logs"
    outputs: list[Path] = []
    warnings: list[str] = []
    errors: list[str] = []

    def check_output(shot, output: Path, *, record_errors: bool = True) -> bool:
        if not output.is_file():
            if record_errors:
                errors.append(f"{shot.id}: blender output missing: {output}")
            return False
        if output.suffix.lower() in {".mp4", ".mov", ".webm", ".mkv"}:
            try:
                _, shot_warnings = verify_media(
                    output,
                    width=paths.lesson.outputs.resolution[0],
                    height=paths.lesson.outputs.resolution[1],
                    fps=float(paths.lesson.outputs.fps),
                    expected_duration_s=shot.expected_duration_s,
                )
            except Exception as exc:  # noqa: BLE001
                if record_errors:
                    errors.append(f"{shot.id}: {exc}")
                return False
            warnings.extend(f"{shot.id}: {item}" for item in shot_warnings)
        return True

    for shot in shots:
        task_path = paths.blend_task_path(shot)
        if task_path is None or not task_path.is_file():
            errors.append(f"{shot.id}: blend task not found: {shot.blend_task}")
            continue
        try:
            task = load_blender_task(task_path, paths.workspace)
            output = task.output
        except BlenderTaskError as exc:
            errors.append(f"{shot.id}: {exc}")
            continue
        # Reuse a valid output that is newer than the task file.  Rendering is
        # expensive and the output is already covered by the same media check.
        if reusable_by_time(paths, output, task_path.stat().st_mtime):
            if check_output(shot, output, record_errors=False):
                outputs.append(output)
                continue
        command = [
            *which_command("powershell"),
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(paths.workspace / "scripts" / "blender-render.ps1"),
            "-Lesson",
            paths.slug,
            "-Task",
            str(task_path),
        ]
        result = run_command(
            command,
            paths.workspace,
            timeout=resolve_timeout(paths, "render:blender"),
            log_path=log_dir / f"blender-{shot.id}.log",
        )
        if result.exit_code != 0:
            detail = result.stderr[-1000:]
            ps_log = log_dir / f"blender-{task_path.stem}.log"
            if ps_log.is_file():
                detail += chr(10) + ps_log.read_text(encoding="utf-8-sig", errors="replace")[-1500:]
            errors.append(
                f"{shot.id}: blender exited {result.exit_code}: {detail}"
            )
            continue
        if check_output(shot, output):
            outputs.append(output)

    duration_ms = int((time.monotonic() - started) * 1000)
    if errors:
        return StageOutcome(
            "render:blender",
            Status.FAIL,
            outputs=outputs,
            warnings=warnings,
            errors=errors,
            duration_ms=duration_ms,
        )
    return StageOutcome(
        "render:blender", Status.PASS, outputs=outputs, warnings=warnings, duration_ms=duration_ms
    )
