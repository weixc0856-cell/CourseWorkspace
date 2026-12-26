"""Isolated input-contract tests. Requires no real course material."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import documentary_handoff as h


class HandoffTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = self.root / "projects/demo"
        self.card = self.root / "cards/A/card.yaml"
        self.card.parent.mkdir(parents=True)
        self.card.write_text("episode: A\nslug: sample", "utf8")
        (self.folder / "kit").mkdir(parents=True)
        for name in ("README.md", "HANDOFF.md", "SOP.md", "START.md"):
            (self.folder / name).write_text(name, "utf8")
        for name in ("map.md", "voice.yaml", "plan.json"):
            (self.root / name).write_text("{}", "utf8")
        self.write("project.yaml", {"project": {"id": "demo"}, "production": {"course": {
            "plan": "map.md", "cards_dir": "cards", "voice_profile": "voice.yaml"}}})
        self.write("kit/manifest.json", {"files": {}})
        self.write("pipeline.lock.json", {"version": "fixture", "files": {
            "kit/manifest.json": h.digest(self.folder / "kit/manifest.json")}})
        self.row = {"status": "active", "slug": "sample", "stage": "shots", "next": "test",
                    "inputs": {"plan.json": h.digest(self.root / "plan.json")}, "plan": "plan.json"}
        self.state = {"project": "demo", "kit": "kit", "episodes": {"A": self.row},
                      "pipeline_sha256": h.digest(self.folder / "pipeline.lock.json")}

    def write(self, name, obj):
        (self.folder / name).write_text(json.dumps(obj), "utf8")

    def invoke(self, token):
        self.write("handoff.json", self.state)
        argv = ["tool", "demo", "shots", "A", "--context-id", token,
                str(self.root / "plan.json"), "reply.json", "out.json"]
        with patch.object(h, "content_root", return_value=self.root), patch.object(h.sys, "argv", argv):
            h.main()

    def test_new_window(self):
        self.write("handoff.json", self.state)
        token = h.context(self.root, "demo")[1]["context_id"]
        with patch.object(h, "prepare_shots") as prepared:
            self.invoke(token)
            prepared.assert_called_once()
        self.card.write_text("episode: A\nslug: sample\ntitle: revised", "utf8")
        with self.assertRaisesRegex(ValueError, "Stale context"):
            self.invoke(token)

    def test_no_writes_on_inactive_episode(self):
        for state in ("paused", "frozen"):
            self.row["status"] = state
            with self.assertRaisesRegex(ValueError, "inactive"):
                self.invoke("unknown")

    def test_changed_director_plan(self):
        (self.root / "plan.json").write_text('{"edit":1}', "utf8")
        with self.assertRaisesRegex(ValueError, "Changed input"):
            self.invoke("old")

    def test_review_requires_master_inputs(self):
        self.row.update(stage="review", master="master")
        with self.assertRaisesRegex(ValueError, "Unpinned review"):
            self.invoke("old")

    def test_changed_amount_and_status(self):
        item = {"template": "ledger_split", "whole": "100", "parts": [
            {"value": "20", "label": "Now", "future": False},
            {"value": "80", "label": "Later", "future": True}]}
        plan = {"A": item}
        h.validate_reply(plan, plan)
        for patch_fields in ({"value": "700"}, {"future": False}, {"label": "Paid"}):
            reply = json.loads(json.dumps(plan))
            reply["A"]["parts"][1].update(patch_fields)
            with self.assertRaisesRegex(ValueError, "ledger"):
                h.validate_reply(plan, reply)

    def test_duplicate_and_missing_shots(self):
        self.card.write_text('{"A": {}, "A": {}}', "utf8")
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            h.read(self.card)
        with self.assertRaisesRegex(ValueError, "Missing"):
            h.validate_reply({"A": {}}, {})
