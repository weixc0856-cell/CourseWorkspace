from __future__ import annotations

import shutil
import time
from pathlib import Path

from course_control.content.contracts import Status
from course_control.content.paths import LessonPaths
from course_control.platform.timeouts import resolve_timeout
from course_control.platform.utils import probe_media, run_command, which_command
from course_control.rendering.adapters.base import StageOutcome, reusable_by_time, selected, verify_media


def run(paths: LessonPaths) -> StageOutcome:
    shots = [shot for shot in paths.storyboard.shots if selected(paths, shot.id) and shot.engine == "manim"]
    if not shots:
        return StageOutcome("render:manim", Status.NOT_APPLICABLE)

    started = time.monotonic()
    log_dir = paths.build_root / "logs"
    media_dir = paths.build_root / "tmp" / "manim-media"
    outputs: list[Path] = []
    warnings: list[str] = []
    errors: list[str] = []

    for shot in shots:
        scene_path, _scene_root, class_name = paths.scene_target(shot)
        if not class_name:
            errors.append(f"{shot.id}: manim scene must use <file>.py::<ClassName>")
            continue
        target = paths.build_root / "animation" / f"{scene_path.stem}.mp4"
        if reusable_by_time(paths, target, scene_path.stat().st_mtime):
            try:
                _, shot_warnings = verify_media(
                    target,
                    width=paths.lesson.outputs.resolution[0],
                    height=paths.lesson.outputs.resolution[1],
                    fps=float(paths.lesson.outputs.fps),
                    expected_duration_s=shot.expected_duration_s,
                )
            except Exception:  # noqa: BLE001 - invalid cache is re-rendered
                target.unlink(missing_ok=True)
            else:
                warnings.extend(f"{shot.id}: {item}" for item in shot_warnings)
                outputs.append(target)
                continue
        command = [
            *which_command("uv"),
            "run",
            "manim",
            "render",
            "-r",
            f"{paths.lesson.outputs.resolution[0]},{paths.lesson.outputs.resolution[1]}",
            "--fps",
            str(paths.lesson.outputs.fps),
            "--media_dir",
            str(media_dir),
            str(scene_path),
            class_name,
        ]
        result = run_command(
            command,
            paths.engine_home("manim"),
            timeout=resolve_timeout(paths, "render:manim"),
            log_path=log_dir / f"manim-{shot.id}.log",
            env={
                "STRICT_LAYOUT": "1"
                if paths.lesson.build.strict_layout
                else "0",
                # Scenes may live under the content root; common/ stays with the project.
                "PYTHONPATH": str(paths.engine_home("manim")),
            },
        )
        if result.exit_code != 0:
            errors.append(f"{shot.id}: manim exited {result.exit_code}: {result.stderr[-1500:]}")
            continue
        candidates = sorted(media_dir.glob(f"videos/**/{class_name}.mp4"), key=lambda p: p.stat().st_mtime)
        if not candidates:
            errors.append(f"{shot.id}: rendered file for {class_name} not found under {media_dir}")
            continue
        target = paths.build_root / "animation" / f"{scene_path.stem}.mp4"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(candidates[-1], target)
        try:
            _, shot_warnings = verify_media(
                target,
                width=paths.lesson.outputs.resolution[0],
                height=paths.lesson.outputs.resolution[1],
                fps=float(paths.lesson.outputs.fps),
                expected_duration_s=shot.expected_duration_s,
            )
        except Exception as exc:  # noqa: BLE001
            target.unlink(missing_ok=True)
            errors.append(f"{shot.id}: {exc}")
            continue
        warnings.extend(f"{shot.id}: {item}" for item in shot_warnings)
        outputs.append(target)

    duration_ms = int((time.monotonic() - started) * 1000)
    if errors:
        return StageOutcome(
            "render:manim",
            Status.FAIL,
            outputs=outputs,
            warnings=warnings,
            errors=errors,
            duration_ms=duration_ms,
        )
    return StageOutcome(
        "render:manim", Status.PASS, outputs=outputs, warnings=warnings, duration_ms=duration_ms
    )
