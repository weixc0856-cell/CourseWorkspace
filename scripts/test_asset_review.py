import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from asset_review import check_blender


class BlenderIndexTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.bank = self.root / "asset-library/Blender-Hardware"
        self.bank.mkdir(parents=True)
        (self.bank / "kit.blend").touch()
        rows = [{"id": "kit", "paths": ["asset-library/Blender-Hardware/kit.blend"]}]
        self.index = {"collections": ["a", "b"], "assets": rows,
                      "volumes": {"kit.blend": "names.json"}}
        self.save("asset.json", self.index)
        self.save("names.json", ["a", {"name": "b"}])
        self.save("../reuse.json", rows)

    def save(self, name, data):
        (self.bank / name).write_text(json.dumps(data), encoding="utf8")

    def test_mixed_formats(self):
        self.assertEqual(check_blender(self.root), (1, 2))

    def test_missing_duplicate_or_drift(self):
        for names in ([], ["a", "a", "b"], ["a", "other"]):
            with self.subTest(names=names), self.assertRaises(ValueError):
                self.save("names.json", names)
                check_blender(self.root)

    def test_missing_reference(self):
        self.save("../reuse.json", [])
        with self.assertRaises(ValueError):
            check_blender(self.root)

    def test_external_manifest(self):
        self.index["volumes"]["kit.blend"] = "../reuse.json"
        self.save("asset.json", self.index)
        with self.assertRaisesRegex(ValueError, "external"):
            check_blender(self.root)
