from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from course_control.delivery.publish_bundle import (
    COVER_MAX_BYTES,
    build_publish_bundle,
    parse_chapters,
    parse_publish_copy,
    verify_publish_bundle,
)
from course_control.platform.utils import NO_CONSOLE

LESSON = """schema_version: 1
lesson_id: demo
course_id: demo-course
title_en: Demo Episode
title_zh: 演示课时
status: draft
content:
  slides: slides.md
outputs:
  fps: 30
  resolution: [64, 64]
engines: [manim]
compose:
  mode: deck
"""

COPY = """# Demo 发布文案

## YouTube

### Title
Why a Cylinder Spins

### Description
```text
A spinning cylinder changes its surface speed. Why does the force balance read sideways?

⏱️ Chapters
00:00 A cylinder in the flow
00:20 Surface speed shift
00:40 Pressure integral

📚 Primary Reference
T. Schütz, Aerodynamics of Road Vehicles, 5th ed., ch. 2.
```

### Tags
Automotive aerodynamics, Fluid mechanics, Magnús effect, CFD, Mechanical engineering, Kutta Joukowski lift

## 哔哩哔哩

### 标题
旋转圆柱为什么受横向力？环量与升力

### 简介
```text
风洞里的圆柱一转，天平就可能读到横向载荷。环量怎样改变两侧压力？

英文口播｜中英字幕
```

### 标签
汽车空气动力学、流体力学、马格努斯效应、环量
"""

SRT = """1
00:00:00,000 --> 00:00:02,000
A spinning cylinder
旋转的圆柱

2
00:00:02,000 --> 00:00:04,500
reads a sideways force
读到横向的力
"""


def _ffmpeg(*args: str) -> None:
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args],
        check=True,
        creationflags=NO_CONSOLE,
    )


class PublishBundleTest(unittest.TestCase):
    def setUp(self) -> None:
        if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
            self.skipTest("ffmpeg/ffprobe is not available")
        self._tmp = tempfile.TemporaryDirectory()
        self.workspace = Path(self._tmp.name)
        lesson = self.workspace / "lessons" / "demo"
        lesson.mkdir(parents=True)
        (lesson / "lesson.yaml").write_text(LESSON, encoding="utf-8")

        self.deliver = self.workspace / "deliver" / "demo"
        self.deliver.mkdir(parents=True)
        (self.deliver / "发布文案.md").write_text(COPY, encoding="utf-8")
        for suffix in ("en", "zh", "bilingual"):
            (self.deliver / f"demo.{suffix}.srt").write_text(SRT, encoding="utf-8")
        Image.new("RGB", (1920, 1080), (237, 231, 218)).save(self.deliver / "cover.png")
        for name in ("demo.mp4", "demo-clean.mp4"):
            _ffmpeg(
                "-f", "lavfi", "-i", "color=c=white:s=320x180:d=5:r=25",
                "-f", "lavfi", "-i", "sine=frequency=440:duration=5",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
                str(self.deliver / name),
            )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_bundle_is_complete_and_verifiable(self) -> None:
        manifest, root = build_publish_bundle(self.deliver, workspace=self.workspace)

        self.assertEqual(manifest["verdict"], "pass", manifest["problems"])
        self.assertEqual(verify_publish_bundle(root), [])

        expected = {
            "final_youtube.mp4",
            "final_bilibili.mp4",
            "cover_youtube.jpg",
            "cover_bilibili.jpg",
            "meta_youtube.json",
            "meta_bilibili.json",
            "publish_meta.md",
            "subtitles_youtube.en.srt",
            "subtitles_youtube.zh-Hans.srt",
            "subtitles_bilibili.srt",
            "pinned_comment.txt",
            "dynamic_post.txt",
        }
        self.assertTrue(expected.issubset({item["path"] for item in manifest["files"]}))
        for name in expected | {"manifest.json"}:
            self.assertTrue((root / name).is_file(), name)

        self.assertLessEqual((root / "cover_youtube.jpg").stat().st_size, COVER_MAX_BYTES)
        self.assertEqual(manifest["short"]["status"], "not_applicable")
        self.assertEqual(
            manifest["upload_status"], {"bilibili": "pending", "youtube": "pending"}
        )

    def test_platform_contracts_carry_limits(self) -> None:
        manifest, root = build_publish_bundle(self.deliver, workspace=self.workspace)
        self.assertEqual(manifest["verdict"], "pass", manifest["problems"])

        youtube = json.loads((root / "meta_youtube.json").read_text(encoding="utf-8"))
        self.assertEqual(youtube["platform"], "youtube")
        self.assertEqual(youtube["category_id"], "27")
        self.assertIs(youtube["made_for_kids"], False)
        self.assertIs(youtube["contains_synthetic_media"], False)
        self.assertEqual(youtube["default_language"], "en")
        self.assertEqual(len(youtube["chapters"]), 3)
        self.assertEqual([item["language"] for item in youtube["captions"]], ["en", "zh-Hans"])

        bili = json.loads((root / "meta_bilibili.json").read_text(encoding="utf-8"))
        self.assertEqual(bili["platform"], "bilibili")
        self.assertEqual(bili["copyright"], 1)
        self.assertEqual(bili["tid"], "201")
        self.assertLessEqual(len(bili["tags"]), 10)
        self.assertEqual(bili["subtitle_file"], "subtitles_bilibili.srt")
        self.assertTrue(bili["dynamic"])

    def test_derived_engagement_copy_is_marked_derived(self) -> None:
        manifest, root = build_publish_bundle(self.deliver, workspace=self.workspace)
        records = {item["path"]: item for item in manifest["files"]}
        self.assertEqual(records["pinned_comment.txt"]["origin"], "derived")
        text = (root / "pinned_comment.txt").read_text(encoding="utf-8")
        self.assertIn("Why does the force balance read sideways?", text)
        self.assertIn("环量怎样改变两侧压力？", text)

    def test_over_limit_copy_makes_the_bundle_incomplete(self) -> None:
        (self.deliver / "发布文案.md").write_text(
            COPY.replace("旋转圆柱为什么受横向力？环量与升力", "长" * 81),
            encoding="utf-8",
        )
        manifest, root = build_publish_bundle(self.deliver, workspace=self.workspace)
        self.assertEqual(manifest["verdict"], "incomplete")
        self.assertTrue(
            any("Bilibili title" in item for item in manifest["problems"]),
            manifest["problems"],
        )
        problems = verify_publish_bundle(root)
        self.assertTrue(any(item.startswith("INCOMPLETE:") for item in problems))

    def test_tampering_is_detected(self) -> None:
        _manifest, root = build_publish_bundle(self.deliver, workspace=self.workspace)
        (root / "meta_youtube.json").write_text("{}", encoding="utf-8")
        self.assertIn("changed: meta_youtube.json", verify_publish_bundle(root))

    def test_missing_copy_blocks_metadata(self) -> None:
        (self.deliver / "发布文案.md").unlink()
        manifest, _root = build_publish_bundle(self.deliver, workspace=self.workspace)
        self.assertEqual(manifest["verdict"], "incomplete")
        self.assertTrue(
            any("发布文案.md" in item for item in manifest["problems"]), manifest["problems"]
        )

    def test_authored_sections_override_derived_copy(self) -> None:
        text = COPY.replace(
            "### Tags\nAutomotive aerodynamics",
            "### Pinned Comment\nEN: Which term should I derive next?\n"
            "ZH: 你更想先看哪个推导？\n\n### Tags\nAutomotive aerodynamics",
        ).replace(
            "### 标签\n汽车空气动力学",
            "### 动态\n新一期上线了。\n\n### 标签\n汽车空气动力学",
        )
        (self.deliver / "发布文案.md").write_text(text, encoding="utf-8")
        manifest, root = build_publish_bundle(self.deliver, workspace=self.workspace)
        self.assertEqual(manifest["verdict"], "pass", manifest["problems"])
        records = {item["path"]: item for item in manifest["files"]}
        self.assertEqual(records["pinned_comment.txt"]["origin"], "authored")
        self.assertEqual(records["dynamic_post.txt"]["origin"], "authored")
        self.assertIn(
            "Which term should I derive next?",
            (root / "pinned_comment.txt").read_text(encoding="utf-8"),
        )
        self.assertIn(
            "你更想先看哪个推导？",
            (root / "pinned_comment.txt").read_text(encoding="utf-8"),
        )

    def test_verify_rejects_empty_hash_traversal_and_missing_media_entries(self) -> None:
        _manifest, root = build_publish_bundle(self.deliver, workspace=self.workspace)
        manifest_path = root / "manifest.json"
        data = json.loads(manifest_path.read_text(encoding="utf-8"))

        # Empty sha256 must fail verification
        tampered = json.loads(json.dumps(data))
        tampered["files"][0]["sha256"] = ""
        manifest_path.write_text(json.dumps(tampered), encoding="utf-8")
        self.assertTrue(any("missing sha256" in p for p in verify_publish_bundle(root)))

        # Path traversal entry must fail verification
        tampered = json.loads(json.dumps(data))
        tampered["files"].append({"path": "../发布文案.md", "sha256": "deadbeef"})
        manifest_path.write_text(json.dumps(tampered), encoding="utf-8")
        self.assertTrue(any("unsafe" in p for p in verify_publish_bundle(root)))

        # Removing required video from manifest must fail verification
        tampered = json.loads(json.dumps(data))
        tampered["files"] = [f for f in tampered["files"] if f["path"] != "final_youtube.mp4"]
        manifest_path.write_text(json.dumps(tampered), encoding="utf-8")
        self.assertIn(
            "manifest does not list required: final_youtube.mp4",
            verify_publish_bundle(root),
        )

    def test_explicit_missing_short_and_too_few_chapters_fail(self) -> None:
        text = COPY.replace("00:40 Pressure integral\n", "")
        (self.deliver / "发布文案.md").write_text(text, encoding="utf-8")
        manifest, _root = build_publish_bundle(
            self.deliver,
            workspace=self.workspace,
            short=self.deliver / "does-not-exist.mp4",
        )
        self.assertEqual(manifest["verdict"], "incomplete")
        self.assertTrue(any("--short" in p for p in manifest["problems"]), manifest["problems"])
        self.assertTrue(any("at least 3" in p for p in manifest["problems"]), manifest["problems"])

    def test_decimal_sentence_not_split_in_derived_question(self) -> None:
        text = COPY.replace(
            "Why does the force balance read sideways?",
            "At 36.1 m/s, why does the force balance read sideways?",
        )
        (self.deliver / "发布文案.md").write_text(text, encoding="utf-8")
        manifest, root = build_publish_bundle(self.deliver, workspace=self.workspace)
        self.assertEqual(manifest["verdict"], "pass", manifest["problems"])
        self.assertIn(
            "At 36.1 m/s, why does the force balance read sideways?",
            (root / "pinned_comment.txt").read_text(encoding="utf-8"),
        )


class ParsingTest(unittest.TestCase):
    def test_chapters_are_read_in_order(self) -> None:
        chapters = parse_chapters("⏱️ Chapters\n00:00 Intro\n01:03 Measure\n10:57 Close")
        self.assertEqual(
            chapters,
            [
                {"start_s": 0, "title": "Intro"},
                {"start_s": 63, "title": "Measure"},
                {"start_s": 657, "title": "Close"},
            ],
        )

    def test_copy_parser_reads_both_platforms(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "发布文案.md"
            path.write_text(COPY, encoding="utf-8")
            copy = parse_publish_copy(path)
        self.assertEqual(copy["youtube"]["title"], "Why a Cylinder Spins")
        self.assertEqual(copy["bilibili"]["title"], "旋转圆柱为什么受横向力？环量与升力")
        self.assertEqual(copy["bilibili"]["partition"], "知识 · 科学科普")
        self.assertEqual(len(copy["bilibili"]["tags"]), 4)


if __name__ == "__main__":
    unittest.main()
