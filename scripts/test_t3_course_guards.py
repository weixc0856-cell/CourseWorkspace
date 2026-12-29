"""Isolated unit tests for scripts/t3_course_guards.py."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from t3_course_guards import (
    check_fact_bindings,
    compute_shot_fingerprints,
    plan_incremental_render,
)


def _sample_data() -> dict:
    return {
        "rho": 1.225,
        "cd": 0.26,
        "A": 2.42,
        "series": {
            "aero": ["kW", ["100 km/h", "120 km/h"], [8.26, 14.27], 2],
            "large": ["growth (%)", ["Linear", "Exact"], [60.0, 72.8], 1],
        },
    }


def _sample_plan() -> dict:
    return {
        "fps": 30,
        "shots": [
            {
                "id": "V01.01",
                "section": "P01",
                "action": "Hook",
                "start": 0,
                "frames": 3,
                "motion": [0, 0],
                "events": [1],
                "numbers": [],
                "en": "From 100 to 120 km/h, drag power rises by 72.8% to 14.27 kW.",
                "zh": "从 100 到 120 公里每小时，功率上升 72.8% 到 14.27 千瓦。",
                "parts": [{"offset": 0, "en": "From 100 to 120 km/h", "zh": "从100到120"}],
            },
            {
                "id": "V01.02",
                "section": "P02",
                "action": "Baseline",
                "start": 3,
                "frames": 2,
                "motion": [0, 0],
                "events": [],
                "numbers": [],
                "en": "Air density is 1.225 and cd is 0.26.",
                "zh": "空气密度 1.225，风阻系数 0.26。",
                "parts": [{"offset": 0, "en": "Air density 1.225", "zh": "空气密度1.225"}],
            },
        ],
    }


class FactBindingTests(unittest.TestCase):
    def test_pass_when_required_facts_visible_and_no_placeholders(self) -> None:
        obs = {
            "shots": [
                {"id": "V01.01", "samples": [{"at": 0, "visible_text": "14.27 kW  +72.8%  8.26 kW"}]},
                {"id": "V01.02", "samples": [{"at": 0, "visible_text": "rho = 1.225  cd = 0.26  A = 2.42"}]},
            ]
        }
        report = check_fact_bindings(
            obs,
            _sample_data(),
            _sample_plan(),
            required_facts={"V01.01": ["14.27 kW", "72.8%"]},
        )
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(report["placeholder_hits"], [])
        self.assertEqual(report["missing_facts"], [])
        self.assertIn("14.27", report["matched_core_tokens"])

    def test_fail_on_placeholder_or_missing_fact(self) -> None:
        obs = {
            "shots": [
                {"id": "V01.01", "samples": [{"at": 0, "visible_text": "TODO kW"}]},
                {"id": "V01.02", "samples": [{"at": 0, "visible_text": "rho = 1.225"}]},
            ]
        }
        report = check_fact_bindings(
            obs,
            _sample_data(),
            _sample_plan(),
            required_facts={"V01.01": ["14.27 kW"]},
        )
        self.assertEqual(report["status"], "FAIL")
        self.assertEqual(len(report["placeholder_hits"]), 1)
        self.assertEqual(len(report["missing_facts"]), 1)


class IncrementalRenderPlanTests(unittest.TestCase):
    def test_frame_identity(self):
        plan = _sample_plan()
        original = compute_shot_fingerprints(plan, "a", "b")
        plan["fps"] = 60
        revised = compute_shot_fingerprints(plan, "a", "b")
        self.assertNotEqual(original["V01.01"]["visual_hash"], revised["V01.01"]["visual_hash"])
        plan["shots"].append(plan["shots"][0])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            compute_shot_fingerprints(plan, "a", "b")
        plan["shots"][0]["frames"] = 0
        with self.assertRaisesRegex(ValueError, "Invalid"):
            compute_shot_fingerprints(plan, "a", "b")

    def test_voice_only_change_reuses_frames_while_force_and_visual_rerender(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            frames = Path(tmp)
            for i in range(5):
                (frames / f"{i}.png").write_bytes(b"png")

            plan_v1 = _sample_plan()
            prev = compute_shot_fingerprints(plan_v1, "data-sha-1", "bundle-sha-1")

            # Change voice only on V01.01; keep V01.02 identical
            plan_v2 = _sample_plan()
            plan_v2["shots"][0]["en"] = "Updated natural narration without changing visuals."
            curr = compute_shot_fingerprints(plan_v2, "data-sha-1", "bundle-sha-1")

            decision = plan_incremental_render(prev, curr, frames)
            self.assertEqual(decision["render"], [])
            self.assertEqual(decision["voice_only"], ["V01.01"])
            self.assertEqual(decision["skip"], ["V01.02"])

            # Explicit force overrides skip even when frames exist and hashes match
            forced = plan_incremental_render(prev, curr, frames, force_shots={"V01.02"})
            self.assertEqual(forced["render"], ["V01.02"])
            self.assertEqual(forced["voice_only"], ["V01.01"])

            # Missing frame triggers render
            (frames / "4.png").write_bytes(b"")
            self.assertEqual(plan_incremental_render(prev, curr, frames)["render"], ["V01.02"])
            (frames / "4.png").unlink()
            missing = plan_incremental_render(prev, curr, frames)
            self.assertEqual(missing["render"], ["V01.02"])


if __name__ == "__main__":
    unittest.main()
