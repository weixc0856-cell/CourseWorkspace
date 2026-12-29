from __future__ import annotations

import os
import time
from pathlib import Path

from course_control.content.contracts import Status
from course_control.content.paths import LessonPaths
from course_control.platform.timeouts import resolve_timeout
from course_control.platform.utils import MediaInfo, run_command, which_command
from course_control.rendering.adapters.base import StageOutcome, reusable_by_time, selected, verify_media

MAX_ATTEMPTS = 2
DEFAULT_VITE_PORT = 4173
DEFAULT_SINK_PORT = 4174


def expected_output(paths: LessonPaths, scene_path: Path) -> Path:
    return paths.build_root / "animation" / f"{scene_path.stem}.mp4"


def scene_id(scene_path: Path) -> str:
    return scene_path.stem.replace("_", "-")


def _render_once(
    paths: LessonPaths,
    shot_id: str,
    scene_path: Path,
    target: Path,
    attempt: int,
) -> tuple[bool, str]:
    log_dir = paths.build_root / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    width, height = paths.lesson.outputs.animation_canvas
    command = [
        *which_command("node"),
        "scripts/render-headless.mjs",
        "--scene",
        scene_id(scene_path),
        "--fps",
        str(paths.lesson.outputs.fps),
        "--width",
        str(width),
        "--height",
        str(height),
        "--out",
        str(target),
        "--run-root",
        str(paths.build_root / "tmp" / "motion-canvas"),
        "--vite-port",
        os.environ.get("MOTION_CANVAS_VITE_PORT", str(DEFAULT_VITE_PORT)),
        "--sink-port",
        os.environ.get("MOTION_CANVAS_SINK_PORT", str(DEFAULT_SINK_PORT)),
    ]
    fail_at = os.environ.get("MOTION_CANVAS_FAIL_AT")
    if fail_at:
        command += ["--fail-at", fail_at]
    result = run_command(
        command,
        # Execute from the engine HOME (scripts/ lives there); engine_root is
        # where scenes live, which may be the content root with no scripts/.
        paths.engine_home("motion_canvas"),
        timeout=resolve_timeout(paths, "render:motion_canvas"),
        log_path=log_dir / f"motion-canvas-{shot_id}-attempt{attempt}.log",
    )
    if result.exit_code != 0:
        return False, f"headless render exited {result.exit_code}: {result.stderr[-1500:]}"
    if not target.is_file() or target.stat().st_size == 0:
        return False, f"headless render produced no media: {target}"
    return True, ""


def _verify(target: Path, paths: LessonPaths, expected_duration_s: float | None = None) -> tuple[MediaInfo, list[str]]:
    width, height = paths.lesson.outputs.animation_canvas
    return verify_media(
        target,
        width=width,
        height=height,
        fps=float(paths.lesson.outputs.fps),
        expected_duration_s=expected_duration_s,
    )


def run(paths: LessonPaths) -> StageOutcome:
    shots = [
        shot
        for shot in paths.storyboard.shots
        if selected(paths, shot.id) and shot.engine == "motion_canvas"
    ]
    if not shots:
        return StageOutcome("render:motion_canvas", Status.NOT_APPLICABLE)

    started = time.monotonic()
    warnings: list[str] = []
    errors: list[str] = []
    outputs: list[Path] = []

    for shot in shots:
        scene_path, _ = paths.scene_path(shot)
        target = expected_output(paths, scene_path)
        target.parent.mkdir(parents=True, exist_ok=True)

        # Reuse a valid, newer-than-source render. Otherwise render headlessly.
        if reusable_by_time(paths, target, scene_path.stat().st_mtime):
            try:
                info, shot_warnings = _verify(target, paths, shot.expected_duration_s)
                warnings.extend(f"{shot.id}: {item}" for item in shot_warnings)
                if shot.expected_duration_s and info.duration:
                    delta = abs(info.duration - shot.expected_duration_s)
                    if delta > max(1.0, shot.expected_duration_s * 0.10):
                        warnings.append(
                            f"{shot.id}: duration {info.duration:.2f}s differs from "
                            f"expected {shot.expected_duration_s:.2f}s"
                        )
                outputs.append(target)
                continue
            except Exception:  # noqa: BLE001 - stale/invalid media is re-rendered
                target.unlink(missing_ok=True)

        last_error = ""
        for attempt in range(1, MAX_ATTEMPTS + 1):
            target.unlink(missing_ok=True)
            ok, error = _render_once(paths, shot.id, scene_path, target, attempt)
            if not ok:
                target.unlink(missing_ok=True)
                last_error = error
                warnings.append(f"{shot.id}: attempt {attempt} failed")
                continue
            try:
                info, shot_warnings = _verify(target, paths, shot.expected_duration_s)
            except Exception as exc:  # noqa: BLE001
                last_error = str(exc)
                target.unlink(missing_ok=True)
                continue
            warnings.extend(f"{shot.id}: {item}" for item in shot_warnings)
            if shot.expected_duration_s and info.duration:
                delta = abs(info.duration - shot.expected_duration_s)
                if delta > max(1.0, shot.expected_duration_s * 0.10):
                    warnings.append(
                        f"{shot.id}: duration {info.duration:.2f}s differs from "
                        f"expected {shot.expected_duration_s:.2f}s"
                    )
            outputs.append(target)
            last_error = ""
            break
        if last_error:
            errors.append(f"{shot.id}: {last_error}")

    duration_ms = int((time.monotonic() - started) * 1000)
    if errors:
        return StageOutcome(
            "render:motion_canvas",
            Status.FAIL,
            outputs=outputs,
            warnings=warnings,
            errors=errors,
            duration_ms=duration_ms,
        )
    return StageOutcome(
        "render:motion_canvas",
        Status.PASS,
        outputs=outputs,
        warnings=warnings,
        duration_ms=duration_ms,
    )
