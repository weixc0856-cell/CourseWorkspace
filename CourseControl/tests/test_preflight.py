import unittest

from course_control.quality.preflight import digits, validate
from course_control.voice.alignment import _tokens


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.s = dict(id="S01", start=0, frames=120, spoken_frames=109,
                      events=[0, 14], numbers=[32], en="About 60 km/h.", zh="约60公里每小时。",
                      parts=[dict(offset=0, en="About 60 km/h.", zh="约60公里每小时。")])
        self.plan = dict(shots=[self.s], fps=30, total=120)
        self.config = dict(objectives={"direction": ["S01"]}, proofs={
            "S01": dict(visual="free_body", active=["m", "g"], forces=["t", "D", "R"])})
        self.samples = [dict(at=t, visual=["free_body"], active=["g", "m"],
                             forces=["t", "R", "D"], issues=[]) for t in [0, 14, 32, 60, 119]]

    def check(self):
        validate(self.plan, [{"id": "S01", "samples": self.samples}], self.config, 120)

    def test_valid(self):
        self.check()

    def test_empty_or_unknown_visual_assertion(self):
        for rule in ({}, {"visual": " "}, {"visul": "chart"}, {"forces": "none"}):
            with self.subTest(rule=rule), self.assertRaisesRegex(ValueError, "S01"):
                self.config["proofs"]["S01"] = rule
                self.check()

    def test_spoken_range_and_grouped_number(self):
        self.assertEqual(_tokens("80 -95%"), _tokens("80 to 95 percent"))
        self.assertEqual(_tokens("2 ,200 kg"), _tokens("2200 kilograms"))
        self.assertEqual(digits("2 ,200 kg, 50, 70 km/h"), ["2200", "50", "70"])

    def test_missing_visual_or_stale_highlight(self):
        for field, value in [("active", ["m"]), ("visual", ["chart"]), ("issues", ["clip"])]:
            with self.subTest(field=field):
                self.samples[1][field] = value
                with self.assertRaisesRegex(ValueError, "S01"):
                    self.check()
                self.samples[1][field] = self.samples[0][field]

    def test_wrong_forces(self):
        self.samples[-1]["forces"].append("H")
        with self.assertRaisesRegex(ValueError, "forces"):
            self.check()

    def test_missing_reveal(self):
        self.samples.pop(2)
        with self.assertRaisesRegex(ValueError, "keyframes"):
            self.check()

    def test_incomplete_and_stale_objectives(self):
        for targets in [{}, {"direction": ["wrong"]}]:
            self.config["objectives"] = targets
            with self.assertRaises(ValueError):
                self.check()

    def test_split_phrase_and_mistranslation(self):
        self.s["parts"] = [dict(offset=0, en="About 60", zh="约60"),
                           dict(offset=60, en="km/h.", zh="公里每小时。")]
        with self.assertRaisesRegex(ValueError, "split"):
            self.check()
        self.s["zh"] = "约70公里每小时。"
        self.s["parts"][0]["zh"] = "约70"
        with self.assertRaisesRegex(ValueError, "numeric"):
            self.check()
