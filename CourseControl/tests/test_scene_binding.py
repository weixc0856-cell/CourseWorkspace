import json
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from course_control.rendering.scene_binding import check_scene


class SceneBindingTests(unittest.TestCase):
    def test_no_integer_pan_on_course_render_paths(self):
        workspace = Path(__file__).resolve().parents[2]
        for folder in ("CourseControl/src/course_control/rendering", "CourseControl/src/course_control/delivery",
                       "MotionStudio/scripts", "RemotionStudio/scripts", "scripts"):
            for file in (workspace / folder).rglob("*"):
                if file.suffix in {".py", ".js", ".mjs", ".cjs", ".ps1"} and "node_modules" not in file.parts:
                    self.assertNotRegex(file.read_text(encoding="utf8"), r"(?i)\bzoompan\s*=", str(file))

    def test_bound_only(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict("os.environ", {"EXPLAINER_VIDEO_ROOT": tmp}):
            root = Path(tmp)
            demo = root / "styles/example/demo/index.html"
            demo.parent.mkdir(parents=True)
            demo.write_text("ExplainerStage Fixture 42")
            spec = root / "SPEC.md"
            spec.write_text("Fixture 42")
            page = root / "index.html"
            page.write_text(demo.read_text())
            shot = SimpleNamespace(validation={})

            def check():
                return check_scene(root, spec, shot, (1920, 1080))

            with self.assertRaisesRegex(ValueError, "BINDING_REQUIRED"):
                check()
            shot.validation = {"explainer": {"template": "example", "facts": ["Fixture", "42"]}}
            with self.assertRaisesRegex(ValueError, "PREVIEW_ONLY"):
                check()
            page.write_text("Fixture 43")
            with self.assertRaisesRegex(ValueError, "FACT_MISMATCH"):
                check()
            page.write_text("<div>Fixture 42</div>")
            checker = root / "core/render/readcheck.mjs"
            checker.parent.mkdir(parents=True)
            checker.touch()
            self.assertEqual(check()[2], str(page.resolve()))
            (root / "PREVIEW_ONLY").touch()
            with self.assertRaisesRegex(ValueError, "PREVIEW_ONLY"):
                check()

    def test_fixture_browser(self):
        workspace = Path(__file__).resolve().parents[2]
        tools = workspace.parent / "explainer-video/core/render"
        if not (tools / "readcheck.mjs").exists():
            self.skipTest("external readcheck not installed")
        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp) / "index.html"
            page.write_text("""<body style="background:white;font-size:80px">Fixture 142
            <div id="block" style="width:600px;height:600px;background:black"></div>
            <script>
            window.DUR=1;
            window.seekTo=t=>block.style.transform='translateX('+1000*t+'px)';
            window.__EXPLAINER_READCHECK__=t=>{
              seekTo(t);
              return {width:1920,height:1080,texts:[{text:'Fixture 142',alpha:1,x0:40,y0:40,x1:600,y1:140}],obstacles:[]};
            };
            window.READY=true;
            </script>""")
            output = Path(tmp) / "fixture.mp4"
            def render(value):
                return subprocess.run(["node", str(workspace / "scripts/render-bound-scene.mjs"),
                    str(tools), str(page), "16:9", "0.25", json.dumps(["Fixture", value]),
                    "6", str(output), "1"], capture_output=True, text=True, timeout=75)
            bad = render("42")
            self.assertIn("Missing sampled scene facts", bad.stderr)
            self.assertFalse(output.exists())
            ok = render("142")
            self.assertEqual(ok.returncode, 0, ok.stderr)
            self.assertGreater(output.stat().st_size, 0)
