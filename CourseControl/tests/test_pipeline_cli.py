import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

from typer.testing import CliRunner

from course_control.cli import app
from course_control.cli.pipeline import report_for, tasks


class PipelineTests(unittest.TestCase):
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
