"""Regression tests for scripts/course_run.py (isolated temp fixtures only)."""
from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from course_run import approve, run, status

WRITER = """import pathlib, sys
out, log = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(pathlib.Path(sys.argv[3]).read_text() if len(sys.argv) > 3 else "o")
log.parent.mkdir(parents=True, exist_ok=True)
log.write_text(log.read_text() + "1" if log.exists() else "1")
"""


class Runner(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "writer.py").write_text(WRITER, "utf-8")
        (self.root / "input.txt").write_text("v1", "utf-8")
        self.config = self.root / "run.json"
        self.build = self.root / "build"

    def write(self, stages, gates=None, build="build"):
        spec = {"build": build, "stages": stages}
        if gates is not None:
            spec["gates"] = gates
        self.config.write_text(json.dumps(spec), "utf-8")
        return self.config

    def stage(self, output, inputs=("input.txt",), copy=None):
        command = ["{python}", "{lesson}/writer.py", "{build}/" + output, "{build}/runs.log"]
        if copy:
            command.append(copy)
        return {"inputs": list(inputs), "commands": [command], "outputs": [output]}

    def counts(self):
        return len((self.build / "runs.log").read_text("utf-8"))

    def pipeline(self):
        stages = {
            "evidence": self.stage("evidence.json"),
            "storyboard": self.stage("review.html", inputs=("input.txt", "build/evidence.json"),
                                     copy="{lesson}/input.txt"),
            "preflight": self.stage("preflight.json", inputs=("build/review.html",)),
        }
        gates = {"preflight": {"name": "storyboard", "reviewed": ["review.html"]}}
        return self.write(stages, gates)

    def test_fresh_run_then_cache_then_input_change(self):
        self.write({"evidence": self.stage("computed.json")})
        run(self.config, until="evidence")
        self.assertEqual((self.build / "computed.json").read_text(), "o")
        self.assertEqual(self.counts(), 1)
        self.assertTrue((self.build / "evidence.run.json").is_file())

        run(self.config, until="evidence")  # unchanged -> verified, not re-run
        self.assertEqual(self.counts(), 1)

        (self.root / "input.txt").write_text("v2", "utf-8")
        run(self.config, until="evidence")  # changed input -> rebuilt
        self.assertEqual(self.counts(), 2)

    def test_output_drift_forces_rebuild(self):
        self.write({"evidence": self.stage("computed.json")})
        run(self.config, until="evidence")
        (self.build / "computed.json").write_text("tampered", "utf-8")
        run(self.config, until="evidence")
        self.assertEqual(self.counts(), 2)
        self.assertEqual((self.build / "computed.json").read_text(), "o")

    def test_gate_blocks_until_a_person_approves(self):
        self.pipeline()
        run(self.config, until="storyboard")

        with self.assertRaises(SystemExit) as blocked:
            run(self.config, until="preflight")
        self.assertIn("blocked", str(blocked.exception))
        self.assertFalse((self.build / "preflight.json").exists())

        approve(self.config, "storyboard", "Wayne", "reviewed page by page")
        run(self.config, until="preflight")
        self.assertTrue((self.build / "preflight.json").is_file())

    def test_machine_and_role_approvers_are_refused(self):
        self.pipeline()
        run(self.config, until="storyboard")
        for name in ("AI", "Claude", "owner", "human", ""):
            with self.assertRaises(SystemExit):
                approve(self.config, "storyboard", name, "")
        self.assertFalse((self.root / "storyboard.approval.json").exists())

    def test_approved_artifact_change_blocks_again(self):
        self.pipeline()
        run(self.config, until="storyboard")
        approve(self.config, "storyboard", "Wayne", "")
        (self.root / "input.txt").write_text("v2", "utf-8")  # content of review.html changes
        with self.assertRaises(SystemExit) as blocked:
            run(self.config, until="preflight")
        self.assertIn("changed since", str(blocked.exception))

    def test_missing_output_fails_without_receipt(self):
        stages = {"evidence": self.stage("reported.json")}
        stages["evidence"]["commands"] = [
            ["{python}", "{lesson}/writer.py", "{build}/other.json", "{build}/runs.log"]
        ]
        self.write(stages)
        with self.assertRaises(SystemExit):
            run(self.config, until="evidence")
        self.assertFalse((self.build / "evidence.run.json").exists())

    def test_output_may_not_escape_build(self):
        stage = self.stage("x.json")
        stage["outputs"] = ["../escape.json"]
        self.write({"evidence": stage})
        with self.assertRaises(SystemExit) as error:
            run(self.config, until="evidence")
        self.assertIn("escapes", str(error.exception))
        self.assertFalse((self.root / "escape.json").exists())
        self.assertFalse((self.build / "runs.log").exists())

    def test_missing_stage_adapter_is_loud(self):
        self.write({"evidence": self.stage("evidence.json")})
        with self.assertRaises(SystemExit) as error:
            run(self.config, until="storyboard")
        self.assertIn("missing adapter", str(error.exception))

    def test_status_reports_states(self):
        self.write({"evidence": self.stage("computed.json")})
        self.assertEqual(status(self.config), 0)
        run(self.config, until="evidence")
        self.assertEqual(status(self.config), 0)
        self.assertEqual((self.build / "computed.json").read_text(), "o")


if __name__ == "__main__":
    unittest.main()
