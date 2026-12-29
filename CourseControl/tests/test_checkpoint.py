from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from course_control.rendering.adapters.base import StageOutcome
from course_control.platform.checkpoint import CheckpointStore, run_stage, stage_inputs
from course_control.content.paths import LessonPaths
from course_control.content.contracts import Status


def outcome(name: str, output: Path, status: Status = Status.PASS) -> StageOutcome:
    return StageOutcome(name, status, outputs=[output], warnings=["rendered"])


class MediaResumeTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        workspace = Path(__file__).resolve().parents[2]
        fixture = workspace / "CourseControl/tests/fixtures/lesson-smoke"
        self.paths = LessonPaths.load(workspace, fixture)
        self.paths.build_root_override = self.root

    def assert_consumers(self, relative, *expected):
        stages = ("capture_slides", "render:blender", "collect", "compose", "burn_subtitles", "brand")
        file = self.root / relative
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(b"first")
        before = {name: stage_inputs(self.paths, name) for name in stages}
        file.write_bytes(b"other")
        affected = {name for name in stages if before[name] != stage_inputs(self.paths, name)}
        self.assertEqual(affected, set(expected), relative)

    def test_browser_dependencies(self):
        from unittest.mock import patch
        browser = self.root / "browser.exe"
        with patch.dict("os.environ", COURSE_CHROME_EXECUTABLE=str(browser)):
            for stage in ("render:code_video", "render:motion_canvas"):
                browser.unlink(missing_ok=True)
                self.assertIn("!resume_blocked", stage_inputs(self.paths, stage))
                browser.write_bytes(b"first")
                inputs = stage_inputs(self.paths, stage)
                self.assertIn("scripts/shared-browser.mjs", inputs)
                browser.write_bytes(b"second")
                self.assertNotEqual(inputs, stage_inputs(self.paths, stage))

    def test_custom_narration_same_duration(self):
        self.paths.lesson.narration.source = "revision.wav"
        self.assert_consumers("narration/revision.wav", "collect", "compose")
        self.assert_consumers("narration/narration.wav")

    def test_measured_only(self):
        self.assert_consumers("narration/narration.meta.json")
        self.paths.lesson.narration.timing = "measured"
        self.assert_consumers("narration/narration.meta.json", "collect")

    def test_word_alignment_and_generated_captions(self):
        self.paths.lesson.subtitles.mode = "word"
        self.paths.lesson.subtitles.word_source = "quality/words-v2.json"
        self.assert_consumers("quality/words-v2.json", "collect")
        self.assert_consumers("subtitles.words.json", "compose")

    def test_burn_inputs(self):
        self.paths.lesson.subtitles.render = "burn_in"
        self.assert_consumers("subtitles/bilingual.draft.json", "collect")
        self.assert_consumers("subtitles.ass", "burn_subtitles")
        self.assert_consumers("final/course-video-captioned.mp4", "brand")

    def test_recording_outside_slides(self):
        self.paths.lesson.compose.base_video = "recordings/base.mp4"
        self.assert_consumers("recordings/base.mp4", "collect", "compose")

    def test_scene_assets_and_manifest(self):
        self.paths.lesson.compose.mode = "scene"
        self.assert_consumers("scenes/manifest.json", "collect", "compose")
        self.assert_consumers("scenes/page-1.mp4", "collect", "compose")

    def test_generated_brand_plan_is_not_an_input(self):
        self.assert_consumers("brand/plan.json")

    def test_mix_tracks_the_active_master_and_report(self):
        self.assert_consumers("final/course-video-mixed.mp4", "brand")
        self.assert_consumers("audio/mix.json", "brand")
        self.assert_consumers("final/course-video-captioned.mp4")
        self.assert_consumers("final/course-video.mp4", "burn_subtitles", "brand")
        self.paths.lesson.subtitles.render = "burn_in"
        self.assert_consumers("final/course-video-captioned.mp4", "brand")

    def test_stale_captioned_file_does_not_override_clean_mode(self):
        self.assert_consumers("final/course-video-captioned.mp4")
        self.assert_consumers("final/course-video.mp4", "burn_subtitles", "brand")


class CheckpointStoreTest(unittest.TestCase):
    def test_slide_directory_is_verified_and_reused_with_original_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            build = Path(tmp).resolve()
            folder = build / "slides"
            folder.mkdir()
            manifest = build / "manifest.json"
            manifest.write_text("{}")
            page = folder / "1.png"
            page.write_bytes(b"page")
            store = CheckpointStore(build, "config")
            stage = StageOutcome("capture_slides", Status.PASS, outputs=[manifest, folder])
            store.save(stage, {}, "first")
            restored, reused, _ = run_stage(stage.name, {}, self.fail, store, resume=True)
            self.assertTrue(reused)
            self.assertEqual(restored.outputs, stage.outputs)
            page.write_bytes(b"edit")
            self.assertFalse(store.check(stage.name, {})[0])
            page.unlink()
            self.assertFalse(store.check(stage.name, {})[0])

    def test_missing_second_output_is_not_silently_dropped(self):
        with tempfile.TemporaryDirectory() as tmp:
            build = Path(tmp)
            good = build / "ok.mp4"
            good.touch()
            store = CheckpointStore(build, "config")
            stage = StageOutcome("render:manim", Status.PASS, outputs=[good, build / "missing.mp4"])
            store.save(stage, {}, "first")
            self.assertFalse(store.check(stage.name, {})[0])

    def test_interrupted_forced_retry_does_not_reuse_old_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            build = Path(tmp)
            file = build / "shot.mp4"
            file.touch()
            store = CheckpointStore(build, "config")
            stage = outcome("render:manim", file)
            store.save(stage, {}, "first")
            def interrupted():
                raise RuntimeError("interrupted")

            with self.assertRaises(RuntimeError):
                run_stage(stage.name, {}, interrupted, store, resume=True, force=True)
            self.assertFalse(store.check(stage.name, {})[0])
            self.assertTrue(file.is_file())

    def test_pass_checkpoint_is_reused_only_while_inputs_and_outputs_match(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            build = Path(tmp)
            output = build / "animation" / "shot.mp4"
            output.parent.mkdir(parents=True)
            output.write_bytes(b"first")
            store = CheckpointStore(build, "fingerprint")
            inputs = {"lesson.yaml": "abc"}

            store.save(outcome("render:manim", output), inputs, "run-1")
            valid, reasons = store.check("render:manim", inputs)
            self.assertTrue(valid, reasons)

            output.write_bytes(b"changed")
            valid, reasons = store.check("render:manim", inputs)
            self.assertFalse(valid)
            self.assertTrue(any("hash changed" in item for item in reasons))

    def test_input_change_and_fingerprint_change_invalidate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            build = Path(tmp)
            output = build / "animation" / "shot.mp4"
            output.parent.mkdir(parents=True)
            output.write_bytes(b"video")
            store = CheckpointStore(build, "fingerprint")
            store.save(outcome("render:manim", output), {"a": "1"}, "run-1")

            valid, reasons = store.check("render:manim", {"a": "2"})
            self.assertFalse(valid)
            self.assertTrue(any("inputs changed" in item for item in reasons))

            other = CheckpointStore(build, "another")
            valid, reasons = other.check("render:manim", {"a": "1"})
            self.assertFalse(valid)
            self.assertIn("configuration fingerprint changed", reasons)

    def test_non_pass_checkpoint_is_not_reused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            build = Path(tmp)
            output = build / "animation" / "shot.mp4"
            output.parent.mkdir(parents=True)
            output.write_bytes(b"video")
            store = CheckpointStore(build, "fingerprint")
            store.save(outcome("render:manim", output, Status.FAIL), {}, "run-1")
            valid, _ = store.check("render:manim", {})
            self.assertFalse(valid)


    def test_subtitles_only_invalidate_consuming_stages(self) -> None:
        workspace = Path(__file__).resolve().parents[2]
        fixture = workspace / "CourseControl" / "tests" / "fixtures" / "lesson-smoke"
        paths = LessonPaths.load(workspace, fixture)
        subtitle_key = "CourseControl/tests/fixtures/lesson-smoke/subtitles.srt"
        self.assertNotIn(subtitle_key, stage_inputs(paths, "capture_slides"))
        self.assertNotIn(subtitle_key, stage_inputs(paths, "render:blender"))
        self.assertIn(subtitle_key, stage_inputs(paths, "collect"))

    def test_run_stage_skips_the_action_when_checkpoint_is_valid(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            build = Path(tmp)
            output = build / "animation" / "shot.mp4"
            output.parent.mkdir(parents=True)
            output.write_bytes(b"video")
            store = CheckpointStore(build, "fingerprint")
            inputs = {"lesson.yaml": "abc"}
            calls = []

            def action():
                calls.append(1)
                return outcome("render:manim", output)

            first, reused, _ = run_stage(
                "render:manim", inputs, action, store, resume=True, run_id="run-1"
            )
            self.assertFalse(reused)
            self.assertEqual(first.status, Status.PASS)
            second, reused, reasons = run_stage(
                "render:manim", inputs, action, store, resume=True, run_id="run-2"
            )
            self.assertTrue(reused)
            self.assertEqual(second.reason, "resumed_from_checkpoint")
            self.assertEqual(len(calls), 1)

    def test_force_reruns_even_when_checkpoint_is_valid(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            build = Path(tmp)
            output = build / "animation" / "shot.mp4"
            output.parent.mkdir(parents=True)
            output.write_bytes(b"video")
            store = CheckpointStore(build, "fingerprint")
            calls = []

            def action():
                calls.append(1)
                return outcome("render:manim", output)

            run_stage("render:manim", {}, action, store, resume=True, run_id="run-1")
            run_stage(
                "render:manim",
                {},
                action,
                store,
                resume=True,
                run_id="run-2",
                force=True,
            )
            self.assertEqual(len(calls), 2)


if __name__ == "__main__":
    unittest.main()


class StageDagTest(unittest.TestCase):
    def test_dependencies_are_declared_in_topological_order(self) -> None:
        from course_control.platform.checkpoint import STAGE_DEPS, STAGE_ORDER

        self.assertEqual(set(STAGE_DEPS), set(STAGE_ORDER))
        for name, deps in STAGE_DEPS.items():
            for dependency in deps:
                self.assertIn(dependency, STAGE_ORDER)
                self.assertLess(STAGE_ORDER.index(dependency), STAGE_ORDER.index(name))

    def test_a_render_change_does_not_touch_its_siblings(self) -> None:
        from course_control.platform.checkpoint import affected_by, downstream

        affected = downstream("render:manim")
        self.assertIn("collect", affected)
        self.assertIn("verify", affected)
        self.assertNotIn("render:blender", affected)
        self.assertNotIn("render:code_video", affected)
        self.assertNotIn("capture_slides", affected)
        self.assertEqual(affected_by("verify"), {"verify"})
        self.assertEqual(affected_by("capture_slides"), set(STAGE_ORDER_ALL))

    def test_invalidate_from_keeps_sibling_checkpoints(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = CheckpointStore(Path(tmp), "fingerprint")
            store.root.mkdir(parents=True)
            for stage in STAGE_ORDER_ALL:
                (store.root / (stage.replace(":", "-") + ".json")).write_text("{}", encoding="utf-8")
            store.invalidate_from("render:manim")
            remaining = {path.stem for path in store.root.glob("*.json")}
            self.assertIn("render-blender", remaining)
            self.assertIn("render-code_video", remaining)
            self.assertIn("capture_slides", remaining)
            self.assertNotIn("render-manim", remaining)
            self.assertNotIn("collect", remaining)
            self.assertNotIn("verify", remaining)


STAGE_ORDER_ALL = [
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
