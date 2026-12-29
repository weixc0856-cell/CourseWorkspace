import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from typer.testing import CliRunner

from course_control.cli import app
from course_control.cli.pipeline import report_for, tasks


class PipelineTests(unittest.TestCase):
    @patch("course_control.cli.pipeline.vendor_command", side_effect=AssertionError("vendor invoked"))
    @patch("course_control.cli.pipeline.subprocess.run")
    @patch("course_control.cli.pipeline.doctor")
    def test_core_is_separate_from_full_check(self, doctor, run, vendor):
        doctor.return_value = {"ok": True, "missing_config_paths": ["tts.voice_ref"]}
        run.return_value = subprocess.CompletedProcess([], 0, "ok", "")
        with tempfile.TemporaryDirectory() as tmp, patch("course_control.cli.pipeline.ROOT", Path(tmp)):
            result = CliRunner().invoke(app, ["pipeline", "check", "--core"])
            self.assertEqual(result.exit_code, 0, result.output)
            self.assertIn("tts.voice_ref", result.stdout)
            doctor.assert_called_once_with(Path(tmp), core=True)
            run.assert_called_once()
            self.assertEqual(run.call_args.args[0], [*tasks("components")["components"], "--check"])
            folder = Path(tmp) / "runtime/pipeline-reports"
            report = json.loads(next(folder.glob("core-*.json")).read_text("utf8"))
            self.assertFalse(list(folder.glob("*.tmp")))
            self.assertFalse(report["release"])
            self.assertEqual(report["scope"], "core")
            self.assertEqual(set(report["checks"]), {"environment", "component_bundles"})

    @patch("course_control.cli.pipeline.subprocess.run")
    @patch("course_control.cli.pipeline.doctor")
    def test_core_failures_are_visible(self, doctor, run):
        doctor.side_effect = ValueError("invalid config")
        run.return_value = subprocess.CompletedProcess([], 0, "ok", "")
        report = report_for("check", core=True)
        self.assertFalse(report["ok"])
        self.assertEqual(report["checks"]["environment"]["error"], "invalid config")
        self.assertEqual(report["checks"]["component_bundles"]["status"], "passed")

    def test_no_core_shortcut_for_smoke(self):
        result = CliRunner().invoke(app, ["pipeline", "smoke", "--core"])
        self.assertEqual(result.exit_code, 2)
        self.assertIn("vendor_pins", tasks("check"))

    def test_interrupted_report_never_appears_as_final_json(self):
        with tempfile.TemporaryDirectory() as tmp, patch("course_control.cli.pipeline.ROOT", Path(tmp)), \
                patch("course_control.cli.pipeline.report_for", return_value={"ok": True}), \
                patch("course_control.platform.atomic.os.replace", side_effect=OSError("disk full")):
            folder = Path(tmp) / "runtime/pipeline-reports"
            folder.mkdir(parents=True)
            previous = folder / "check-previous.json"
            previous.write_text("{}", encoding="utf8")
            result = CliRunner().invoke(app, ["pipeline", "check"])
            self.assertIsInstance(result.exception, OSError)
            self.assertEqual(list(folder.glob("*.json")), [previous])
            self.assertFalse(list(folder.glob("*.tmp")))
            self.assertEqual(previous.read_text("utf8"), "{}")

    @patch("course_control.cli.pipeline.track")
    def test_routes(self, _track):
        for args, engine in [
            (["chart"], "remotion"), (["formula"], "manim"),
            (["chart", "--3d"], "blender"), (["canvas"], "code_video"),
            (["chart", "--existing-motion"], "motion_canvas"),
        ]:
            result = CliRunner().invoke(app, ["pipeline", "route", *args])
            self.assertEqual(result.exit_code, 0, result.output)
            self.assertEqual(json.loads(result.stdout)["engine"], engine)

    def test_queries_are_data(self):
        self.assertEqual(tasks("assets", "--pending")["assets"][-2:], ["--", "--pending"])
        self.assertEqual(tasks("media", "demo")["media"][-3:], ["inventory", "--", "demo"])
        for value in ("", "..", "../other", Path.cwd().as_posix()):
            with self.assertRaises(ValueError):
                tasks("media", value)

    def test_no_production_dispatch(self):
        for action in ("release", "prepare", "repair", "render", "baseline"):
            with self.assertRaises(ValueError):
                tasks(action)
        with self.assertRaises(ValueError):
            tasks("smoke", "episode")

    @patch("course_control.cli.pipeline.subprocess.run")
    def test_failure_skips_render_but_keeps_diagnostics(self, run):
        ok = subprocess.CompletedProcess([], 0, "ok", "")
        run.side_effect = [FileNotFoundError("missing"), subprocess.TimeoutExpired("test", 1),
                           subprocess.CompletedProcess([], 2, "", "failed"), ok]
        result = report_for("smoke")
        self.assertFalse(result["ok"])
        self.assertFalse(result["release"])
        self.assertEqual(run.call_count, 4)
        self.assertEqual(result["checks"]["synthetic_render"]["status"], "skipped")
        self.assertEqual(result["checks"]["vendor_pins"]["status"], "passed")

    @patch("course_control.cli.pipeline.subprocess.run")
    def test_pass_not_approval(self, run):
        run.return_value = subprocess.CompletedProcess([], 0, "ok", "")
        result = report_for("smoke")
        self.assertTrue(result["ok"])
        self.assertFalse(result["release"])
        self.assertEqual(run.call_count, 5)
        self.assertEqual(run.call_args.args[0][-1], "smoke")

    def test_compare_is_isolated(self):
        command = tasks("compare")["compare"]
        self.assertEqual(command[-1], "integrations/compare.py")
        with self.assertRaises(ValueError):
            tasks("compare", "episode")
