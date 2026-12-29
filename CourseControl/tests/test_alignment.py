from __future__ import annotations

import unittest

import tempfile
from pathlib import Path
from types import SimpleNamespace

from course_control.voice.alignment import Word, _load_cues, align_cues
from course_control.voice.engineering_text import (
    format_engineering_subtitle,
    format_engineering_zh_subtitle,
)


def word(start: int, end: int, text: str) -> Word:
    return Word(start_ms=start, end_ms=end, text=text, probability=0.95)


class AlignmentTests(unittest.TestCase):
    def test_spoken_numbers_decimals_units_and_terms_align_with_audit(self) -> None:
        cases = [
            (
                "what happens at a hundred and twenty",
                "what happens at 120",
                "spoken_number",
            ),
            (
                "raising pressure from nine hundred and ninety to one thousand and thirty",
                "raising pressure from 990 to 1030",
                "spoken_number",
            ),
            (
                "a headwind of twenty brings the relative airspeed up to a hundred and twenty",
                "a headwind of 20 brings the relative air speed up to 120",
                "term_variant",
            ),
            (
                "the points two and a half degrees either",
                "the points 2.5 degrees either",
                "decimal_phrase",
            ),
            (
                "same drag coefficient zero point four one",
                "same drag coefficient 0.41",
                "decimal_phrase",
            ),
            (
                "moving to a hundred and ten adds about two point seven kilowatts",
                "moving to 110 adds about 2.7 kw",
                "unit_variant",
            ),
            (
                "nearly nine point four kilowatts sixteen point six percent",
                "nearly 9.4 kw 16.6 percent",
                "unit_variant",
            ),
            (
                "at a hundred ninety it is close to eleven hundred",
                "at 190 it is close to 1100",
                "spoken_number",
            ),
        ]
        for idx, (cue_text, asr_text, expected_rule) in enumerate(cases, start=1):
            cue = {"index": idx, "start_ms": 0, "end_ms": 2000, "en": cue_text}
            result = align_cues([cue], [word(0, 1500, asr_text)])
            self.assertEqual(result["mismatches"], [], f"unexpected mismatch for {cue_text!r}")
            self.assertEqual(result["mean_coverage"], 1.0, f"expected 1.0 for {cue_text!r}")
            audit = result["normalization_audit"]
            self.assertEqual(audit["normalized_cues"], 1)
            self.assertIn(expected_rule, audit["rule_counts"])
            self.assertEqual(audit["samples"][0]["raw_cue"], cue_text)
            self.assertEqual(audit["samples"][0]["raw_asr"], asr_text)

    def test_normalization_never_hides_wrong_numbers_or_wrong_units(self) -> None:
        cue = {"index": 1, "start_ms": 0, "end_ms": 2000, "en": "about two point seven kilowatts"}
        for wrong in ("about 2.8 kw", "about 2.7 kg", "about 2.7 mbar"):
            result = align_cues([cue], [word(0, 1500, wrong)])
            self.assertLess(result["mean_coverage"], 1.0, f"should not match {wrong!r}")

        bad = align_cues(
            [{"index": 2, "start_ms": 0, "end_ms": 2000, "en": "from nine hundred and ninety to one thousand"}],
            [word(0, 1500, "completely unrelated words here")],
        )
        self.assertEqual(len(bad["mismatches"]), 1)
        self.assertEqual(bad["mismatches"][0]["raw_cue"], "from nine hundred and ninety to one thousand")
        self.assertEqual(bad["mismatches"][0]["raw_asr"], "completely unrelated words here")
        self.assertIn("spoken_number", bad["mismatches"][0]["applied_rules"])

    def test_engineering_subtitle_formatter_preserves_natural_prose(self) -> None:
        self.assertEqual(
            format_engineering_subtitle("At a hundred kilometers an hour, the wheels supply about eight kilowatts."),
            "At 100 km/h, the wheels supply about 8 kW.",
        )
        self.assertEqual(
            format_engineering_subtitle("Raising pressure from nine hundred and ninety to one thousand and thirty millibars."),
            "Raising pressure from 990 to 1030 mbar.",
        )
        self.assertEqual(
            format_engineering_subtitle("Same drag coefficient zero point four one and two and a half degrees."),
            "Same drag coefficient 0.41 and 2.5 degrees.",
        )
        # Natural prose must not be altered
        prose = "Two things happen in that same one second."
        self.assertEqual(format_engineering_subtitle(prose), prose)
        self.assertEqual(
            format_engineering_zh_subtitle("无风巡航时，这辆车以每小时一百公里行驶，", "At 100 km/h,"),
            "无风巡航时，这辆车以每小时100公里行驶，",
        )
        self.assertEqual(
            format_engineering_zh_subtitle("同一秒里其实发生了两件事：", "Two things happen in that same second:"),
            "同一秒里其实发生了两件事：",
        )

    def test_numeric_unit_variants_preserve_values(self) -> None:
        cue = {"index": 1, "start_ms": 0, "end_ms": 1500,
               "en": "76.3 kilometers per hour"}
        for variant in ("76 .3 km/h", "76.3kmh", "76.3 km per hour"):
            result = align_cues([cue], [word(0, 1200, variant)])
            self.assertEqual(result["mean_coverage"], 1.0)
        for different in ("76 .8 km/h", "76.3 kg", "76.3 m per second"):
            result = align_cues([cue], [word(0, 1200, different)])
            self.assertLess(result["mean_coverage"], 1.0)

    def test_exact_match_has_full_coverage(self) -> None:
        cues = [{"index": 1, "start_ms": 0, "end_ms": 2000, "en": "self attention starts here"}]
        words = [
            word(0, 400, "self"),
            word(400, 800, "attention"),
            word(800, 1200, "starts"),
            word(1200, 1600, "here"),
        ]
        result = align_cues(cues, words)
        self.assertEqual(result["mismatches"], [])
        self.assertEqual(result["mean_coverage"], 1.0)
        self.assertEqual(result["uncovered_speech"], [])

    def test_paragraph_mismatch_is_reported(self) -> None:
        cues = [{"index": 1, "start_ms": 0, "end_ms": 1500, "en": "query key value vector"}]
        words = [word(0, 500, "banana"), word(500, 1000, "orange")]
        result = align_cues(cues, words)
        self.assertEqual(len(result["mismatches"]), 1)
        self.assertLess(result["mismatches"][0]["coverage"], 0.6)

    def test_uncovered_speech_is_reported(self) -> None:
        cues = [{"index": 1, "start_ms": 0, "end_ms": 1000, "en": "hello"}]
        words = [
            word(0, 400, "hello"),
            word(3000, 3500, "this"),
            word(3500, 4000, "is"),
            word(4000, 4500, "missing"),
            word(4500, 5000, "speech"),
        ]
        result = align_cues(cues, words)
        self.assertEqual(len(result["uncovered_speech"]), 1)
        self.assertGreaterEqual(
            result["uncovered_speech"][0]["end_s"] - result["uncovered_speech"][0]["start_s"],
            1.5,
        )


    def test_loader_prefers_accepted_srt_over_stale_draft(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            srt = root / "subtitles.srt"
            srt.write_text(
                "1\n00:00:00,000 --> 00:00:02,000\nHello world\n你好世界\n",
                encoding="utf-8",
            )
            draft_dir = root / "build" / "demo" / "subtitles"
            draft_dir.mkdir(parents=True)
            (draft_dir / "bilingual.draft.json").write_text(
                '{"cues":[{"index":1,"start_ms":0,"end_ms":9999,"en":"stale"}]}',
                encoding="utf-8",
            )
            paths = SimpleNamespace(
                subtitles_path=lambda: srt,
                build_root=root / "build" / "demo",
            )
            cues, error = _load_cues(paths)
            self.assertIsNone(error)
            self.assertEqual(cues[0]["en"], "Hello world")
            self.assertEqual(cues[0]["end_ms"], 2000)

    def test_subtitle_mentions_missing_from_speech(self) -> None:
        cues = [{"index": 1, "start_ms": 0, "end_ms": 1500, "en": "query key value vector"}]
        words = [word(0, 400, "query"), word(400, 800, "key")]
        result = align_cues(cues, words)
        self.assertEqual(len(result["mismatches"]), 1)


if __name__ == "__main__":
    unittest.main()
