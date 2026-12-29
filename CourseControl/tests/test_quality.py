from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from course_control.voice.audio_mix import bgm_source, mix_lesson
from course_control.rendering.branding import BrandError, check_mix
from course_control.content.contracts import Status
from course_control.quality.media_qc import INCOMPLETE, _parse_srt, run_media_qc
from course_control.content.paths import LessonPaths
from course_control.quality.quality import BLOCKED, INCOMPLETE as Q_INCOMPLETE, PASS, build_quality_report
from course_control.direction.teaching_qa import run_teaching_qa


LESSON_YAML = """schema_version: 1
lesson_id: demo
title_en: Demo
title_zh: 演示
status: draft
content:
  slides: slides.md
  notes: notes.md
  outline: null
  storyboard: storyboard.yaml
  assets: assets/
  subtitles: subtitles.srt
outputs:
  fps: 30
  resolution: [1920, 1080]
  slides_canvas: [1280, 720]
  animation_canvas: [1920, 1080]
engines: [manim]
compose:
  mode: deck
  base_video: null
  renderer: timeline
subtitles:
  enabled: true
  render: burn_in
  top_language: en
  bottom_language: zh-Hans
authoring:
  script: authoring/narration.script.json
  approval: authoring/approval.json
duration:
  profile: standard
  target_seconds: 10
  min_seconds: 5
  max_seconds: 20
"""


class DemoCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.workspace = Path(self._tmp.name)
        self.lesson_dir = self.workspace / "lessons" / "demo"
        (self.lesson_dir / "assets").mkdir(parents=True)
        (self.lesson_dir / "authoring").mkdir(parents=True)
        (self.lesson_dir / "lesson.yaml").write_text(LESSON_YAML, encoding="utf-8")
        for name in ("slides.md", "notes.md", "subtitles.srt"):
            (self.lesson_dir / name).write_text("", encoding="utf-8")
        (self.lesson_dir / "storyboard.yaml").write_text(
            """schema_version: 1
lesson: demo
shots:
- id: shot_001
  slide: 1
  engine: manim
  scene: demo.py::DemoScene
  cue_seconds: 5.0
""",
            encoding="utf-8",
        )
        (self.lesson_dir / "authoring" / "narration.script.json").write_text("{}", encoding="utf-8")
        (self.lesson_dir / "authoring" / "approval.json").write_text("{}", encoding="utf-8")
        self.paths = LessonPaths.load(self.workspace, self.lesson_dir)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_bgm_source_uses_local_root(self) -> None:
        config = self.workspace / "config"
        config.mkdir()
        root = self.workspace / "music"
        root.mkdir()
        (root / "track.wav").write_bytes(b"RIFF")
        (config / "local-paths.yaml").write_text(f"bgm_root: {root.as_posix()}\n", encoding="utf-8")
        self.assertEqual(bgm_source(self.workspace, "bgm_track"), root / "track.wav")
        self.assertIsNone(bgm_source(self.workspace, "bgm_missing"))

    def test_brand_rechecks_track_and_resume(self):
        import hashlib
        import json
        from course_control.content.contracts import BgmCue
        from course_control.content.paths import mix_source
        from course_control.platform.checkpoint import stage_inputs
        from course_control.voice.audio_plan import build_audio_plan

        root = self.paths.build_root
        self.paths.lesson.audio.bgm.append(BgmCue(
            track_id="test", start_s=0, end_s=1, license_status="public_domain",
            commercial_allowed=True))
        with self.assertRaisesRegex(BrandError, "mixed master missing"):
            check_mix(self.paths)
        library = self.workspace / "music"
        library.mkdir()
        (self.workspace / "config").mkdir()
        (self.workspace / "config/local-paths.yaml").write_text(
            f"bgm_root: {library.as_posix()}\n", encoding="utf8")
        track = library / "test.wav"
        track.write_bytes(b"fixture")
        (root / "final").mkdir(parents=True, exist_ok=True)
        mix_source(self.paths).write_bytes(b"fixture")
        (root / "final/course-video-mixed.mp4").write_bytes(b"fixture")
        digest = hashlib.sha256(b"fixture").hexdigest()
        (root / "audio").mkdir(exist_ok=True)
        (root / "audio/mix.json").write_text(json.dumps({
            "status": "pass", "plan": build_audio_plan(self.paths.lesson).model_dump(mode="json"),
            "source_sha256": digest, "output_sha256": digest, "source_asset": {"sha256": digest},
        }), encoding="utf8")
        self.assertEqual(check_mix(self.paths), [])
        track.write_bytes(b"changed")
        with self.assertRaisesRegex(BrandError, "BGM changed"):
            check_mix(self.paths)
        self.assertIn("!resume_blocked", stage_inputs(self.paths, "brand"))

    def test_mix_is_skipped_without_final_video(self) -> None:
        result = mix_lesson(self.workspace, self.paths)
        self.assertEqual(result.status, Status.SKIPPED)
        self.assertTrue(result.report_path.is_file())

    def test_mix_normalises_loudness_without_bgm(self) -> None:
        import shutil
        import subprocess

        from course_control.platform.utils import NO_CONSOLE

        if not shutil.which("ffmpeg"):
            self.skipTest("ffmpeg is not available")
        final_dir = self.paths.build_root / "final"
        final_dir.mkdir(parents=True, exist_ok=True)
        source = final_dir / "course-video.mp4"
        subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-y",
                "-f", "lavfi", "-i", "color=c=black:s=64x64:d=1:r=30",
                "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
                "-shortest", str(source),
            ],
            check=True,
            capture_output=True,
            creationflags=NO_CONSOLE,
        )
        result = mix_lesson(self.workspace, self.paths)
        self.assertEqual(result.status, Status.PASS, result.errors)
        self.assertEqual(result.report.get("mode"), "loudness_only")
        self.assertIsNotNone(result.output)
        self.assertTrue(result.output.is_file())
        self.assertEqual(check_mix(self.paths), [])
        saved = result.report_path.read_bytes()
        result.report_path.unlink()
        with self.assertRaisesRegex(BrandError, "Missing mix report"):
            check_mix(self.paths)
        result.report_path.write_bytes(saved)
        from course_control.content.contracts import BgmCue
        self.paths.lesson.audio.bgm.append(BgmCue(track_id="changed", start_s=0, end_s=1))
        with self.assertRaisesRegex(BrandError, "Audio plan"):
            check_mix(self.paths)
        self.paths.lesson.audio.bgm.clear()
        captioned = final_dir / "course-video-captioned.mp4"
        captioned.write_bytes(b"new burn")
        with self.assertRaisesRegex(BrandError, "Mix source changed"):
            check_mix(self.paths)
        captioned.unlink()
        original = source.read_bytes()
        source.write_bytes(b"replacement")
        with self.assertRaisesRegex(BrandError, "Mix source changed"):
            check_mix(self.paths)
        source.write_bytes(original)
        result.output.write_bytes(b"other master")
        with self.assertRaisesRegex(BrandError, "differs from the mix report"):
            check_mix(self.paths)

    def test_teaching_qa_never_claims_learner_evidence(self) -> None:
        report, target = run_teaching_qa(self.workspace, self.paths)
        self.assertEqual(report["status"], "WARN")
        self.assertEqual(report["learner_evidence"], "missing")
        self.assertTrue(target.is_file())

    def test_media_qc_is_incomplete_without_video(self) -> None:
        report, target = run_media_qc(self.workspace, self.paths)
        self.assertEqual(report["status"], INCOMPLETE)
        self.assertTrue(target.is_file())

    def test_srt_parser_reads_cues(self) -> None:
        text = "1\n00:00:00,000 --> 00:00:01,500\nhello\n你好\n\n2\n00:00:02,000 --> 00:00:03,000\nworld\n世界\n"
        cues = _parse_srt(text)
        self.assertEqual(len(cues), 2)
        self.assertEqual(cues[0]["end_ms"], 1500)
        self.assertEqual(cues[1]["text"], "world\n世界")


class QualityReportTests(DemoCase):
    def _write(self, relative: str, payload: dict) -> None:
        path = self.paths.build_root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload), encoding="utf-8")

    def test_missing_reports_are_incomplete_not_pass(self) -> None:
        report, target = build_quality_report(self.workspace, self.paths)
        statuses = {item["id"]: item["status"] for item in report["dimensions"]}
        self.assertEqual(statuses["Q1"], Q_INCOMPLETE)
        self.assertEqual(statuses["Q2"], Q_INCOMPLETE)
        self.assertEqual(statuses["Q3"], Q_INCOMPLETE)
        self.assertEqual(statuses["Q4"], Q_INCOMPLETE)
        self.assertEqual(statuses["Q5"], BLOCKED)
        self.assertFalse(report["states"]["BUILD_PASS"])
        self.assertTrue(report["states"]["VERIFY_INCOMPLETE"])
        self.assertFalse(report["states"]["VERIFY_PASS"])
        self.assertTrue(target.is_file())

    def test_build_pass_still_not_quality_pass(self) -> None:
        self._write("final/build-report.json", {"verdict": "pass", "stages": [{"name": "compose", "status": "pass"}]})
        self._write("quality/media-qc.json", {"status": PASS})
        final = self.paths.build_root / "final" / "course-video.mp4"
        final.write_bytes(b"fake")
        narration = self.paths.build_root / "narration" / "narration.wav"
        narration.parent.mkdir(parents=True, exist_ok=True)
        narration.write_bytes(b"fake")
        report, _ = build_quality_report(self.workspace, self.paths)
        self.assertEqual(report["dimensions"][3]["status"], PASS)
        self.assertTrue(report["states"]["BUILD_PASS"])
        self.assertFalse(report["states"]["QUALITY_PASS"])
        self.assertFalse(report["states"]["RELEASE_APPROVED"])

    def test_skipped_build_stage_is_incomplete(self) -> None:
        self._write(
            "final/build-report.json",
            {"verdict": "pass", "stages": [{"name": "render", "status": "skipped"}]},
        )
        report, _ = build_quality_report(self.workspace, self.paths)
        self.assertEqual(report["dimensions"][3]["status"], Q_INCOMPLETE)
        self.assertFalse(report["states"]["VERIFY_PASS"])
        self.assertTrue(report["states"]["VERIFY_INCOMPLETE"])

    def test_incomplete_build_verdict_is_not_pass(self) -> None:
        self._write(
            "final/build-report.json",
            {"verdict": "incomplete", "stages": [{"name": "render", "status": "pass"}]},
        )
        report, _ = build_quality_report(self.workspace, self.paths)
        self.assertEqual(report["dimensions"][3]["status"], Q_INCOMPLETE)
        self.assertFalse(report["states"]["VERIFY_PASS"])

    def test_report_hash_is_stable_when_inputs_do_not_change(self) -> None:
        first, target = build_quality_report(self.workspace, self.paths)
        before = target.read_bytes()
        second, _ = build_quality_report(self.workspace, self.paths)
        self.assertEqual(before, target.read_bytes())
        self.assertEqual(first["generated_at"], second["generated_at"])

    def _write_full_approval(self, name: str, stage: str, content_sha: str) -> None:
        import hashlib

        build = self.paths.build_root
        build_report_sha = hashlib.sha256(
            (build / "final" / "build-report.json").read_bytes()
        ).hexdigest()
        final_sha = hashlib.sha256(
            (build / "final" / "course-video.mp4").read_bytes()
        ).hexdigest()
        self._write(
            f"quality/{name}",
            {
                "schema_version": 2,
                "lesson": "demo",
                "stage": stage,
                "decision": "approved",
                "approved_by": "Wei Chen",
                "build_report_sha256": build_report_sha,
                "final_video_sha256": final_sha,
                "quality_report_content_sha256": content_sha,
            },
        )

    def test_verified_warns_need_review_and_release_signoff(self) -> None:
        self._write("final/build-report.json", {"verdict": "pass", "stages": [{"name": "compose", "status": "pass"}]})
        self._write("quality/media-qc.json", {"status": PASS})
        self._write("quality/teaching-qa.json", {"status": PASS, "summary": "structural"})
        self._write("review/review.json", {"status": "completed", "findings": []})
        final = self.paths.build_root / "final" / "course-video.mp4"
        final.write_bytes(b"fake")
        narration = self.paths.build_root / "narration" / "narration.wav"
        narration.parent.mkdir(parents=True, exist_ok=True)
        narration.write_bytes(b"fake")
        report, _ = build_quality_report(self.workspace, self.paths)
        self.assertTrue(report["states"]["VERIFY_PASS"])
        self.assertTrue(report["states"]["VERIFY_WARN"])
        self.assertFalse(report["states"]["QUALITY_VERIFIED"])
        self.assertFalse(report["states"]["REVIEW_APPROVED"])
        content_sha = report["content_sha256"]
        self._write_full_approval("review-approval.json", "review", content_sha)
        report, _ = build_quality_report(self.workspace, self.paths)
        self.assertTrue(report["states"]["REVIEW_APPROVED"])
        self.assertFalse(report["states"]["RELEASE_APPROVED"])
        self.assertEqual(report["content_sha256"], content_sha)
        self._write_full_approval("release-approval.json", "release", content_sha)
        report, _ = build_quality_report(self.workspace, self.paths)
        self.assertTrue(report["states"]["RELEASE_APPROVED"])
        self.assertEqual(report["content_sha256"], content_sha)

    def test_content_sha256_is_stable_across_approvals(self) -> None:
        self._write("final/build-report.json", {"verdict": "pass", "stages": [{"name": "compose", "status": "pass"}]})
        self._write("quality/media-qc.json", {"status": PASS})
        final = self.paths.build_root / "final" / "course-video.mp4"
        final.write_bytes(b"fake")
        narration = self.paths.build_root / "narration" / "narration.wav"
        narration.parent.mkdir(parents=True, exist_ok=True)
        narration.write_bytes(b"fake")
        report, _ = build_quality_report(self.workspace, self.paths)
        hashes = [report["content_sha256"]]
        self._write_full_approval("review-approval.json", "review", hashes[0])
        report, _ = build_quality_report(self.workspace, self.paths)
        hashes.append(report["content_sha256"])
        self._write_full_approval("release-approval.json", "release", hashes[0])
        report, _ = build_quality_report(self.workspace, self.paths)
        hashes.append(report["content_sha256"])
        self.assertEqual(len(set(hashes)), 1, hashes)

if __name__ == "__main__":
    unittest.main()
