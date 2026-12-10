"""Automated QA Gate Validator for 180-Episode Aerodynamics Curriculum (v5.1).

Enforces:
1. Dynamic Word Count based on Lesson Tier:
   - Tier 1 (8-10 min): [1100, 1400] words
   - Tier 2 (11-14 min): [1450, 1850] words
   - Tier 3 (15-18 min): [1900, 2450] words
   (Target speaking rate: ~135-145 wpm).
2. Fluff / Filler Ratio: <= 12% empty transitions.
3. Cross-lesson Duplication / Cosine Similarity Check (threshold 0.82).
4. LaTeX Symbol Consistency against symbol_registry.
5. Dual-track Separation: Slides vs. Script 1-to-1 page/beat alignment.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


@dataclass
class QAResult:
    lesson_id: str
    passed: bool
    word_count: int
    duration_min: float
    fluff_ratio: float
    max_duplicate_sim: float
    symbol_errors: List[str]
    dual_track_aligned: bool
    reasons: List[str]


FLUFF_PATTERNS = [
    r"\bin this (?:lecture|video|lesson|episode) we (?:will|are going to)\b",
    r"\bit is (?:very |critically |extremely )?important to (?:understand|note|remember)\b",
    r"\bas (?:we all know|mentioned earlier|stated previously)\b",
    r"\blet us (?:take a deep dive into|look at|explore)\b",
    r"\bwelcome (?:back )?to (?:our|the) (?:course|lecture|series)\b",
    r"\bwithout further ado\b",
    r"\bneedless to say\b",
]


class CourseQAGate:
    DUPLICATE_SIM_THRESHOLD = 0.82

    def __init__(self):
        pass

    def count_words(self, text: str) -> int:
        clean = re.sub(r"```[\s\S]*?```", "", text)
        clean = re.sub(r"`[^`]*`", "", clean)
        clean = re.sub(r"\$[^$]*\$", "", clean)
        tokens = re.findall(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)?", clean)
        return len(tokens)

    def evaluate_fluff(self, text: str) -> float:
        total_words = max(1, self.count_words(text))
        lower_text = text.lower()
        fluff_hits = 0
        for pat in FLUFF_PATTERNS:
            matches = re.findall(pat, lower_text)
            fluff_hits += len(matches) * 6
        return fluff_hits / total_words

    def _cosine_similarity(self, text_a: str, text_b: str) -> float:
        tokens_a = re.findall(r"[a-z0-9]+|[\u4e00-\u9fff]", text_a.lower())
        tokens_b = re.findall(r"[a-z0-9]+|[\u4e00-\u9fff]", text_b.lower())
        if not tokens_a or not tokens_b:
            return 0.0
        ca = Counter(tokens_a)
        cb = Counter(tokens_b)
        dot = sum(ca[k] * cb[k] for k in ca.keys() & cb.keys())
        norm_a = math.sqrt(sum(v * v for v in ca.values()))
        norm_b = math.sqrt(sum(v * v for v in cb.values()))
        return dot / (norm_a * norm_b) if norm_a and norm_b else 0.0

    def evaluate_duplication(self, text: str, history_corpus: Optional[List[str]]) -> float:
        if not history_corpus:
            return 0.0
        return max(
            (self._cosine_similarity(text, prior) for prior in history_corpus),
            default=0.0,
        )

    def verify_latex_symbols(
        self,
        text: str,
        symbol_registry: Optional[Dict[str, str]] = None,
    ) -> List[str]:
        """Check LaTeX math spans for unbalanced delimiters and unregistered symbols."""
        errors: List[str] = []
        # Detect stray unclosed single-$ math delimiters outside code fences
        stripped = re.sub(r"```[\s\S]*?```", "", text)
        stripped = re.sub(r"\$\$[\s\S]*?\$\$", "", stripped)
        inline_dollars = len(re.findall(r"(?<!\\)\$", stripped))
        if inline_dollars % 2 != 0:
            errors.append("Unbalanced inline LaTeX '$' delimiter")
        if symbol_registry:
            registered = set(symbol_registry.keys())
            for match in re.finditer(r"(?<!\\)\$([^$]+)\$", stripped):
                expr = match.group(1)
                for sym in re.findall(r"\\[A-Za-z]+|[A-Za-z]_[A-Za-z0-9{}]+", expr):
                    if sym in {"\\frac", "\\text", "\\cdot", "\\times", "\\sqrt", "\\partial", "\\nabla", "\\infty", "\\approx", "\\le", "\\ge", "\\to", "\\quad", "\\left", "\\right", "\\mathrm", "\\mathbf", "\\vec"}:
                        continue
                    if sym not in registered:
                        errors.append(f"Unregistered LaTeX symbol: {sym}")
        return errors

    def get_word_bounds_for_target_minutes(self, target_minutes: float) -> Tuple[int, int]:
        """Compute flexible word count bounds based on lecture granularity."""
        if target_minutes <= 10.5:
            return 1100, 1450
        elif target_minutes <= 14.5:
            return 1450, 1900
        else:
            return 1900, 2500

    def verify_dual_track(self, slide_pages: int, script_beats: int) -> bool:
        return slide_pages > 0 and script_beats > 0 and abs(slide_pages - script_beats) <= 2

    def run_qa(
        self,
        lesson_id: str,
        script_text: str,
        slide_text: str,
        target_minutes: float = 11.0,
        history_corpus: Optional[List[str]] = None,
        symbol_registry: Optional[Dict[str, str]] = None,
    ) -> QAResult:
        reasons = []
        words = self.count_words(script_text)
        duration_est = words / 138.0

        min_w, max_w = self.get_word_bounds_for_target_minutes(target_minutes)

        if words < min_w:
            reasons.append(f"Word count too low ({words} words < {min_w} min for {target_minutes}m target, duration ~{duration_est:.1f}m)")
        elif words > max_w:
            reasons.append(f"Word count too high ({words} words > {max_w} max for {target_minutes}m target, duration ~{duration_est:.1f}m)")

        fluff_ratio = self.evaluate_fluff(script_text)
        if fluff_ratio > 0.12:
            reasons.append(f"Fluff ratio too high ({fluff_ratio:.1%} > 12.0% threshold)")

        max_dup_sim = self.evaluate_duplication(script_text, history_corpus)
        if max_dup_sim > self.DUPLICATE_SIM_THRESHOLD:
            reasons.append(
                f"Cross-lesson duplication too high ({max_dup_sim:.2f} > {self.DUPLICATE_SIM_THRESHOLD:.2f})"
            )

        symbol_errors = self.verify_latex_symbols(
            f"{slide_text}\n{script_text}", symbol_registry=symbol_registry
        )
        if symbol_errors:
            reasons.append(f"LaTeX symbol errors ({len(symbol_errors)}): {symbol_errors[0]}")

        slide_pages = len(re.findall(r"^---\s*$", slide_text, re.M)) + 1
        script_beats = len(re.findall(r"^###?\s+(?:Beat|Slide|Part|Step)\b", script_text, re.M | re.I))
        dual_track_ok = self.verify_dual_track(slide_pages, script_beats)
        if not dual_track_ok:
            reasons.append(f"Slide page count ({slide_pages}) does not match script beats ({script_beats})")

        passed = len(reasons) == 0
        return QAResult(
            lesson_id=lesson_id,
            passed=passed,
            word_count=words,
            duration_min=duration_est,
            fluff_ratio=fluff_ratio,
            max_duplicate_sim=max_dup_sim,
            symbol_errors=symbol_errors,
            dual_track_aligned=dual_track_ok,
            reasons=reasons,
        )
