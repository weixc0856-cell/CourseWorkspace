from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from course_control.content.contracts import BuildReport, LessonConfig, ShotsFile, Storyboard
from course_control.delivery.project import ProjectSpec
from course_control.delivery.schema import DeliveryManifest, ProductionOrder, ProductionState
from course_control.direction.animation_direction import AnimationDirection
from course_control.direction.beats import BeatSheet
from course_control.direction.narrative import NarrativePlan
from course_control.direction.schema import DirectorPlan
from course_control.platform.session import EvidenceManifest, SessionSpec
from course_control.production.contracts import (
    SCHEMA_FILES as PRODUCTION_SCHEMA_FILES,
    export_schemas as export_production_schemas,
)
from course_control.production.short_storyboard import ShortStoryboard
from course_control.production.visual_events import VisualEventPlan
from course_control.rendering.blender_scene import BlenderSceneTask
from course_control.rendering.formulas import FormulaSpec
from course_control.rendering.layout.schema import LayoutTemplate
from course_control.rendering.simulation import SimulationSpec
from course_control.voice.audio.lexicon import Lexicon
from course_control.voice.audio.voice_bible import VoiceBible
from course_control.voice.audio_plan import AudioPlan

WORKSPACE = Path(__file__).resolve().parents[2]

SCHEMA_MODELS = {
    "lesson": LessonConfig,
    "storyboard": Storyboard,
    "shots": ShotsFile,
    "build-report": BuildReport,
    "blender-scene-task": BlenderSceneTask,
    "session": SessionSpec,
    "evidence": EvidenceManifest,
    "formula": FormulaSpec,
    "animation-direction": AnimationDirection,
    "beats": BeatSheet,
    "audio-plan": AudioPlan,
    "narrative-plan": NarrativePlan,
    "director-plan": DirectorPlan,
    "production-order": ProductionOrder,
    "production-state": ProductionState,
    "project-spec": ProjectSpec,
    "delivery-manifest": DeliveryManifest,
    "layout-template": LayoutTemplate,
    "simulation-spec": SimulationSpec,
    "voice-bible": VoiceBible,
    "lexicon": Lexicon,
    "visual-events": VisualEventPlan,
    "short-storyboard": ShortStoryboard,
}


class SchemaSyncTest(unittest.TestCase):
    def test_all_committed_course_control_schemas_match_models(self):
        schema_dir = WORKSPACE / "shared" / "schemas"
        for name, model in SCHEMA_MODELS.items():
            with self.subTest(schema=name):
                path = schema_dir / f"{name}.schema.json"
                self.assertTrue(path.is_file(), f"missing schema file: {path}")
                self.assertEqual(
                    json.loads(path.read_text(encoding="utf-8")),
                    model.model_json_schema(),
                    f"schema drift in {path.name}; re-export with `course-control schemas`",
                )

    def test_production_contract_schemas_match_committed_files(self):
        schema_dir = WORKSPACE / "shared" / "schemas"
        with tempfile.TemporaryDirectory() as tmp:
            export_production_schemas(Path(tmp))
            for filename in PRODUCTION_SCHEMA_FILES.values():
                with self.subTest(schema=filename):
                    committed = schema_dir / filename
                    generated = Path(tmp) / filename
                    self.assertTrue(committed.is_file(), f"missing schema file: {committed}")
                    self.assertEqual(
                        json.loads(committed.read_text(encoding="utf-8")),
                        json.loads(generated.read_text(encoding="utf-8")),
                        f"schema drift in {filename}; re-export with `course-control contract-schemas`",
                    )


if __name__ == "__main__":
    unittest.main()
