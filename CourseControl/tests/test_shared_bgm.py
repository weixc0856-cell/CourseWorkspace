import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from course_control.voice.audio_mix import bgm_source


class SharedMusicTest(unittest.TestCase):
    def test_manifest_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bgm = root / "assets/audio/bgm"
            bgm.mkdir(parents=True)
            (root / "config").mkdir()
            (root / "config/local-paths.yaml").write_text(
                f"ai_root: {root.as_posix()}\nbgm_root: {bgm.as_posix()}\n", encoding="utf8")
            clip = bgm / "different.wav"
            clip.write_bytes(b"fixture")
            row = dict(id="bgm_test", path="assets/audio/bgm/different.wav", commercial_allowed=True,
                       sha256=hashlib.sha256(b"fixture").hexdigest())
            for status in ("REVOKED", "REJECTED", "APPROVED"):
                row["status"] = status
                (bgm.parent / "manifest.json").write_text(json.dumps({"assets":[row]}))
                self.assertEqual(bgm_source(root, "bgm_test"), clip.resolve() if status=="APPROVED" else None)
            clip.write_bytes(b"changed")
            self.assertIsNone(bgm_source(root, "bgm_test"))
            self.assertIsNone(bgm_source(root, "bgm_../test"))
            (root / "config/local-paths.yaml").write_text(
                f"bgm_root: {bgm.as_posix()}\n", encoding="utf8")
            self.assertIsNone(bgm_source(root, "bgm_different"))
