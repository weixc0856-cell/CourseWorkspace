from copy import deepcopy
import unittest

from course_control.authoring.section_copy import fingerprint, validate_copy


class SectionCopyTest(unittest.TestCase):
    def setUp(self):
        self.packet = dict(section="a", word_range=[5,12], values={"speed":42},
                           shots=[dict(id="A",slots=["speed"])])
        self.response = dict(revision=fingerprint(self.packet),lines=[
            dict(id="A",en="Set the speed to {speed} kilometers per hour.",
                 zh="把车速设为每小时 {speed} 公里。")])

    def test_bind_both_languages(self):
        result = validate_copy(self.packet, self.response)[0]
        self.assertIn("42",result["en"])
        self.assertIn("42",result["zh"])

    def test_refuse_model_changes_to_locked_fields(self):
        for change in [dict(id="B"), dict(scene="graph"), dict(en="Set the speed to 42."),
                       dict(en="According to the book, reach {speed}."),
                       dict(zh="换成 {other}。"),dict(zh="删掉结果。"),
                       dict(en="It is {speed.__class__}."),dict(zh="<b>{speed}</b>公里。"),
                       dict(zh="Try {speed}."),dict(en="Use {speed} and {speed}.")]:
            with self.subTest(change=change):
                candidate = deepcopy(self.response)
                candidate["lines"][0].update(change)
                with self.assertRaises(ValueError):
                    validate_copy(self.packet,candidate)

    def test_stale_or_truncated_response(self):
        for change in [dict(lines=[]),dict(revision="old"),dict(approved=True)]:
            with self.assertRaises(ValueError):
                validate_copy(self.packet,{**self.response, **change})
        self.packet["values"]["speed"] = 80
        with self.assertRaises(ValueError):
            validate_copy(self.packet,self.response)

    def test_budget(self):
        self.packet["word_range"] = [30,40]
        self.response["revision"] = fingerprint(self.packet)
        with self.assertRaisesRegex(ValueError, "English words"):
            validate_copy(self.packet,self.response)
