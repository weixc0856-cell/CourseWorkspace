"""Stage checkpoints and top-level build resume.

A checkpoint is only reusable when all of these hold:

* the stage finished with ``pass`` (skips are re-evaluated, not cached);
* the configuration fingerprint is unchanged;
* every recorded input file still has the same SHA-256;
* every recorded output file still exists with the same SHA-256.

Anything else re-runs the stage. A "stage says done" flag is never trusted on
its own: outputs are re-hashed before a stage is skipped.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from course_control.platform.atomic import write_json_atomic
from course_control.content.contracts import Status
from course_control.content.paths import LessonPaths, mix_source
from course_control.rendering.adapters.base import StageOutcome
from course_control.rendering.branding import BRAND_SPEC_REL, BrandError, check_mix, choose_master

STAGE_ORDER = [
    "capture_slides",
    "render:motion_canvas",
    "render:manim",
    "render:blender",
    "render:code_video",
    "collect",
    "compose",
    "burn_subtitles",
    "brand",
    "verify",
]

# The build is a DAG, not a line: every render reads the captured slides, and
# collect fans them back in.  STAGE_ORDER is the topological default path; this
# table is what decides which stages a change actually reaches.
STAGE_DEPS: dict[str, tuple[str, ...]] = {
    "capture_slides": (),
    "render:motion_canvas": ("capture_slides",),
    "render:manim": ("capture_slides",),
    "render:blender": ("capture_slides",),
    "render:code_video": ("capture_slides",),
    "collect": (
        "render:motion_canvas",
        "render:manim",
        "render:blender",
        "render:code_video",
    ),
    "compose": ("collect",),
    "burn_subtitles": ("compose",),
    "brand": ("burn_subtitles",),
    "verify": ("brand",),
}


def downstream(stage: str) -> set[str]:
    """Every stage that transitively depends on ``stage`` (not including it)."""
    if stage not in STAGE_DEPS:
        return set()
    result: set[str] = set()
    frontier = [stage]
    while frontier:
        current = frontier.pop()
        for name, deps in STAGE_DEPS.items():
            if current in deps and name not in result:
                result.add(name)
                frontier.append(name)
    return result


def affected_by(stage: str) -> set[str]:
    """``stage`` plus every stage downstream of it."""
    return {stage} | downstream(stage)


def is_affected(stage: str, origin: str) -> bool:
    return stage in affected_by(origin)


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def sha256_file(path: Path) -> str | None:
    try:
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()
    except OSError:
        return None


def _output_digest(path: Path) -> str | None:
    """Include directory members in the proof without changing the stage's output list."""
    if path.is_file():
        return sha256_file(path)
    if not path.is_dir():
        return None
    entries = []
    pending = [path]
    try:
        while pending:
            for child in pending.pop().iterdir():
                if child.is_symlink() or getattr(child, "is_junction", lambda: False)():
                    return None
                if child.is_dir():
                    pending.append(child)
                    continue
                digest = sha256_file(child) if child.is_file() else None
                if digest is None:
                    return None
                entries.append((child.relative_to(path).as_posix(), digest))
    except OSError:
        return None
    if not entries:
        return None
    payload = json.dumps(sorted(entries), separators=(",", ":")).encode()
    return "tree:" + hashlib.sha256(payload).hexdigest()


def hash_files(paths: LessonPaths, files) -> dict[str, str]:
    """Hash files under a stable key (workspace- or build-relative)."""
    result: dict[str, str] = {}
    for path in files:
        path = Path(path)
        if not path.is_file():
            continue
        try:
            resolved = path.resolve()
            try:
                key = resolved.relative_to(paths.workspace).as_posix()
            except ValueError:
                key = str(resolved)
        except OSError:
            continue
        digest = sha256_file(path)
        if digest:
            result[key] = digest
    return result


def hash_tree(paths: LessonPaths, root: Path, *, skip: tuple[str, ...] = ()) -> dict[str, str]:
    if not root.is_dir():
        return {}
    files = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if any(part in skip for part in path.parts):
            continue
        files.append(path)
    return hash_files(paths, files)


def _content_files(paths: LessonPaths, *, subtitles: bool = False) -> list[Path]:
    lesson = paths.lesson
    files = [paths.lesson_dir / "lesson.yaml"]
    files.append(paths.content_path(lesson.content.slides))
    files.append(paths.content_path(lesson.content.notes))
    if lesson.content.outline:
        files.append(paths.content_path(lesson.content.outline))
    if paths.storyboard_source is not None:
        files.append(Path(paths.storyboard_source))
    else:
        files.append(paths.lesson_dir / lesson.content.storyboard)
    if paths.production_source is not None:
        files.append(Path(paths.production_source))
    if subtitles and lesson.content.subtitles:
        files.append(paths.content_path(lesson.content.subtitles))
    return files


def _shot_files(paths: LessonPaths, engine: str) -> list[Path]:
    files: list[Path] = []
    for shot in paths.storyboard.shots:
        if shot.engine != engine:
            continue
        scene, _ = paths.scene_path(shot)
        if engine == "code_video":
            project = scene.parent
            if project.is_dir():
                files.extend(
                    path
                    for path in project.rglob("*")
                    if path.is_file()
                    and "node_modules" not in path.parts
                    and "out" not in path.parts
                    # The per-shot copy is a build artifact; the canonical
                    # vendor file below is the input that matters.
                    and path.name != "three.module.js"
                )
        else:
            files.append(scene)
        blend = paths.blend_task_path(shot)
        if blend is not None:
            files.append(blend)
        inputs = getattr(shot, "inputs", None) or {}
        for key in ("simulation_spec", "data", "dataset"):
            value = inputs.get(key)
            if value:
                candidate = (paths.workspace / str(value)).resolve()
                files.append(candidate)
    return files


def stage_inputs(paths: LessonPaths, stage: str) -> dict[str, str]:
    """Files whose change must invalidate a stage checkpoint."""
    common = _content_files(paths)
    blocked = None
    files: list[Path] = list(common)
    if stage.startswith("render:"):
        engine = stage.split(":", 1)[1]
        files = list(common) + _shot_files(paths, engine)
        if engine in {"code_video", "motion_canvas"}:
            files.append(paths.workspace / "scripts/shared-browser.mjs")
            override = os.getenv("COURSE_CHROME_EXECUTABLE")
            browser = Path(override) if override else (
                Path(os.getenv("AI_ROOT") or Path(paths.workspace.anchor) / "AI")
                / "cache/browsers/chrome-headless-shell/win64/chrome-headless-shell-win64/chrome-headless-shell.exe"
            )
            if override and not browser.is_file():
                blocked = f"Missing COURSE_CHROME_EXECUTABLE: {override}"
            files.append(browser)
        if engine == "motion_canvas":
            files.append(paths.workspace / "MotionStudio/scripts/render-headless.mjs")
        if engine == "code_video":
            files.append(paths.workspace / "scripts/render-bound-scene.mjs")
            files.append(paths.workspace / "CourseControl/src/course_control/rendering/scene_binding.py")
            files.append(
                paths.engine_home("code_video")
                / "skills"
                / "code-video"
                / "scripts"
                / "capture.mjs"
            )
            files.append(paths.workspace / "CodeVideoStudio" / "vendor" / "three" / "three.module.js")
        files.append(paths.workspace / "config" / "tools.yaml")
    elif stage in {"collect", "compose"}:
        root = paths.build_root
        voice = paths.lesson.narration
        captions = paths.lesson.subtitles
        mode = paths.lesson.compose.mode
        if voice.enabled and voice.source:
            # Replacing the take need not change the duration or timeline JSON.
            files.append(paths.narration_path(voice.source))
        if mode == "recording":
            base = paths.base_video_path()
            if base is not None and not base.is_relative_to(root / "slides"):
                files.append(base)
        if stage == "collect":
            if voice.timing == "measured" and mode != "shots":
                files.append(root / "narration/narration.meta.json")
            source = paths.subtitles_path()
            if source is not None:
                files.append(source)
            if captions.enabled and captions.mode == "word":
                files.append(paths.build_path(captions.word_source or "quality/asr-alignment.json"))
            if captions.enabled and captions.render == "burn_in":
                files.append(root / "subtitles/bilingual.draft.json")
        else:
            files.extend([root / "shots.json", root / "contracts/timeline.spec.json"])
            if captions.enabled and captions.render == "remotion":
                files.append(root / "subtitles.srt")
                if captions.mode == "word":
                    files.append(root / "subtitles.words.json")
        inputs = hash_files(paths, files)
        inputs.update(hash_tree(paths, root / "animation"))
        inputs.update(hash_tree(paths, root / "slides"))
        if mode == "scene":
            inputs.update(hash_tree(paths, root / "scenes"))
        return inputs
    elif stage == "burn_subtitles":
        files.extend([paths.build_root / "subtitles.ass", paths.build_root / "final/course-video.mp4"])
    elif stage == "brand":
        try:
            check_mix(paths)
        except (BrandError, OSError) as exc:
            blocked = str(exc)
        files.append(paths.workspace / BRAND_SPEC_REL)
        master = choose_master(paths.build_root, source=mix_source(paths))
        if master:
            files.append(paths.build_root / "final" / master)
        if master == "course-video-mixed.mp4":
            files.extend([mix_source(paths), paths.build_root / "audio/mix.json"])
    inputs = hash_files(paths, files)
    if blocked:
        inputs["!resume_blocked"] = blocked
    return inputs


@dataclass
class Checkpoint:
    stage: str
    status: str
    config_fingerprint: str
    inputs: dict[str, str] = field(default_factory=dict)
    outputs: dict[str, str] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    run_id: str = ""
    created_at: str = ""

    def as_dict(self) -> dict:
        return {
            "schema_version": 1,
            "stage": self.stage,
            "status": self.status,
            "config_fingerprint": self.config_fingerprint,
            "inputs": self.inputs,
            "outputs": self.outputs,
            "warnings": self.warnings,
            "run_id": self.run_id,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Checkpoint":
        return cls(
            stage=str(data.get("stage") or ""),
            status=str(data.get("status") or ""),
            config_fingerprint=str(data.get("config_fingerprint") or ""),
            inputs=dict(data.get("inputs") or {}),
            outputs=dict(data.get("outputs") or {}),
            warnings=list(data.get("warnings") or []),
            run_id=str(data.get("run_id") or ""),
            created_at=str(data.get("created_at") or ""),
        )


class CheckpointStore:
    def __init__(self, build_root: Path, fingerprint: str):
        self.build_root = build_root.resolve()
        self.root = self.build_root / "runtime" / "checkpoints"
        self.fingerprint = fingerprint

    def _path(self, stage: str) -> Path:
        return self.root / (stage.replace(":", "-") + ".json")

    def load(self, stage: str) -> Checkpoint | None:
        path = self._path(stage)
        if not path.is_file():
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or data.get("schema_version") != 1 or data.get("stage") != stage:
                return None
            if not all(isinstance(data.get(key), dict) for key in ("inputs", "outputs")):
                return None
            return Checkpoint.from_dict(data)
        except (OSError, ValueError, TypeError):
            return None

    def _output_path(self, relative: str) -> Path:
        candidate = Path(relative)
        return candidate if candidate.is_absolute() else (self.build_root / candidate)

    def check(self, stage: str, inputs: dict[str, str]) -> tuple[bool, list[str]]:
        checkpoint, reasons = self.validated(stage, inputs)
        return checkpoint is not None, reasons

    def validated(self, stage: str, inputs: dict[str, str]) -> tuple[Checkpoint | None, list[str]]:
        if "!resume_blocked" in inputs:
            return None, [inputs["!resume_blocked"]]
        checkpoint = self.load(stage)
        if checkpoint is None:
            return None, ["no checkpoint"]
        if checkpoint.status != Status.PASS.value:
            return None, [f"checkpoint status={checkpoint.status}"]
        if checkpoint.config_fingerprint != self.fingerprint:
            return None, ["configuration fingerprint changed"]
        if checkpoint.inputs != inputs:
            changed = sorted(
                key
                for key in set(checkpoint.inputs) | set(inputs)
                if checkpoint.inputs.get(key) != inputs.get(key)
            )
            return None, ["inputs changed: " + ", ".join(changed[:6])]
        if not checkpoint.outputs:
            return None, ["no recorded outputs"]
        if stage == "capture_slides" and "slides" not in checkpoint.outputs:
            return None, ["slide directory not recorded"]
        missing: list[str] = []
        for relative, digest in checkpoint.outputs.items():
            path = self._output_path(relative)
            if not path.exists():
                missing.append(f"missing output: {relative}")
            elif not digest or _output_digest(path) != digest:
                missing.append(f"output hash changed: {relative}")
        if missing:
            return None, missing[:6]
        return checkpoint, []

    def save(self, outcome: StageOutcome, inputs: dict[str, str], run_id: str) -> Checkpoint:
        outputs: dict[str, str] = {}
        for path in outcome.outputs:
            candidate = Path(path)
            try:
                relative = candidate.resolve().relative_to(self.build_root).as_posix()
            except (OSError, ValueError):
                relative = str(candidate.resolve())
            # Never silently drop a declared output. Empty digests cannot pass validation.
            outputs[relative] = _output_digest(candidate) or ""
        checkpoint = Checkpoint(
            stage=outcome.name,
            status=outcome.status.value,
            config_fingerprint=self.fingerprint,
            inputs=inputs,
            outputs=outputs,
            warnings=list(outcome.warnings),
            run_id=run_id,
            created_at=_now(),
        )
        write_json_atomic(self._path(outcome.name), checkpoint.as_dict())
        return checkpoint

    def invalidate(self, stage: str) -> None:
        self._path(stage).unlink(missing_ok=True)

    def invalidate_from(self, stage: str) -> None:
        if stage not in STAGE_DEPS:
            return
        for name in STAGE_ORDER:
            if name in affected_by(stage):
                self.invalidate(name)


def resumed_outcome(checkpoint: Checkpoint, build_root: Path) -> StageOutcome:
    outputs = [build_root / relative for relative in checkpoint.outputs]
    return StageOutcome(
        checkpoint.stage,
        Status.PASS,
        outputs=outputs,
        warnings=[*checkpoint.warnings, f"resumed from checkpoint {checkpoint.run_id}: {checkpoint.stage}"],
        reason="resumed_from_checkpoint",
    )


def run_stage(
    name: str,
    inputs: dict[str, str],
    action,
    store: CheckpointStore,
    *,
    resume: bool,
    run_id: str = "",
    force: bool = False,
) -> tuple[StageOutcome, bool, list[str]]:
    """Run ``action`` unless a valid checkpoint lets us reuse it.

    Returns ``(outcome, reused, reasons)`` where ``reasons`` explains why a
    checkpoint was not reused.
    """
    reasons: list[str] = []
    if resume and not force:
        checkpoint, reasons = store.validated(name, inputs)
        if checkpoint is not None:
            return resumed_outcome(checkpoint, store.build_root), True, []
    store.invalidate(name)
    outcome = action()
    if outcome.status == Status.PASS:
        store.save(outcome, inputs, run_id)
    return outcome, False, reasons


__all__ = [
    "Checkpoint",
    "CheckpointStore",
    "STAGE_ORDER",
    "hash_files",
    "hash_tree",
    "resumed_outcome",
    "run_stage",
    "sha256_file",
    "stage_inputs",
]
