from pathlib import Path
from types import SimpleNamespace
import hashlib
import json
import shutil
import subprocess
import unittest
import tempfile

from PIL import Image, ImageDraw
from course_control.quality.frame_collision import audit, inspect, samples, selection
from course_control.quality.quality_gates import incomplete_checks
from course_control.voice.subtitle_bands import BandError, final_bands, DEFAULT_BANDS

ROOT = Path(__file__).resolve().parents[2]


class FrameCheck(unittest.TestCase):
    def setUp(self):
        self.bands = final_bands(ROOT / DEFAULT_BANDS)
        self.body = Image.new("RGB", (1920,1080), self.bands["background"])
        ImageDraw.Draw(self.body).rectangle((100,100,600,350), fill="white")
        self.layers = {}
        for key,y in [("footer",928),("en",970),("zh",1020)]:
            layer = Image.new("RGBA", self.body.size)
            ImageDraw.Draw(layer).rectangle((200,y,600,y+12), fill="white")
            self.layers[key] = layer
        self.actual = self.body.copy()
        for layer in self.layers.values():
            self.actual.paste(layer, mask=layer.getchannel("A"))

    def status(self):
        return inspect(self.body, self.layers, self.actual, self.bands)[0]

    def test_clear(self):
        self.assertEqual(self.status(), "PASS")

    def test_light_theme_uses_its_own_background_with_the_same_safe_area(self):
        bands = final_bands(ROOT / DEFAULT_BANDS, "analysis_light")
        self.assertEqual(bands["areas"], self.bands["areas"])
        self.assertEqual(bands["background"], "#FFFFFF")
        body = Image.new("RGB", self.body.size, bands["background"])
        ImageDraw.Draw(body).rectangle((100,100,600,350), fill=bands["colors"]["ink"])
        for layer in self.layers.values():
            layer.paste(bands["colors"]["ink"], (0,0,*layer.size), layer.getchannel("A"))
        actual = body.copy()
        for layer in self.layers.values():
            actual.paste(layer, mask=layer.getchannel("A"))
        self.assertEqual(inspect(body, self.layers, actual, bands)[0], "PASS")
        ImageDraw.Draw(body).rectangle((210,970,390,990), fill="navy")
        self.assertEqual(inspect(body, self.layers, actual, bands)[0], "FAIL")
        with self.assertRaises(BandError):
            final_bands(ROOT / DEFAULT_BANDS, "typo")

    def test_body_intrusion(self):
        ImageDraw.Draw(self.body).rectangle((210,970,390,990),fill="white")
        self.assertEqual(self.status(),"FAIL")

    def test_footer_collision(self):
        self.layers["en"] = self.layers["footer"]
        self.assertEqual(self.status(),"FAIL")

    def test_missing_burn(self):
        self.actual = self.body
        self.assertEqual(self.status(),"FAIL")

    def test_missing_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(audit(ROOT, Path(tmp), Path(tmp)/"none.mp4")["status"],"INCOMPLETE")

    def test_sample_positions(self):
        self.assertEqual(list(samples([dict(id="x",start=0,frames=10,events=[2])])),[0,2,5,9])
        with self.assertRaises(ValueError):
            samples([])

    @unittest.skipUnless(shutil.which("ffmpeg"), "requires FFmpeg")
    def test_ffmpeg_can_select_120_nonconsecutive_frames(self):
        frames = range(0, 240, 2)
        raw = subprocess.check_output([
            "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=16x16:d=8:r=30",
            "-vf", "select=" + selection(frames), "-fps_mode", "passthrough",
            "-f", "rawvideo", "-pix_fmt", "gray", "-"
        ], timeout=15)
        self.assertEqual(len(raw), len(frames) * 16 * 16)

    def test_caption_switch_is_always_sampled(self):
        parts = [dict(offset=0, layer="a"), dict(offset=3, layer="b")]
        plan = samples([dict(id="S01", start=0, frames=12, captions=parts)])
        self.assertEqual([(k, v["layer"]) for k, v in plan.items()],
                         [(0, "a"), (3, "b"), (6, "b"), (11, "b")])

    def test_report_must_match_current_video(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = SimpleNamespace(build_root=root, lesson_dir=root)
            quality = root / "quality"
            quality.mkdir()
            self.assertEqual(incomplete_checks(paths), [])
            (root / "final-composition.json").write_text("{}")
            self.assertTrue(incomplete_checks(paths))
            video = root / "preview.mp4"
            video.write_bytes(b"fixture")
            record = {"id": "media.frame_collision", "status": "PASS"}
            (quality / "media-qc.json").write_text(json.dumps(dict(video=str(video), checks=[record])))
            result = dict(status="PASS", required=1, samples=[record],
                          sha256=hashlib.sha256(video.read_bytes()).hexdigest())
            (quality / "frame-collision.json").write_text(json.dumps(result))
            self.assertEqual(incomplete_checks(paths), [])
            video.write_bytes(b"changed")
            self.assertTrue(incomplete_checks(paths))
