"""Engineering number, unit, and term normalization for ASR alignment and subtitle display.

Design principles:
- Strictly value-preserving: different numbers or different physical units must never collide.
- Auditable: every transformation records which rule category fired so callers can keep both
  raw text and normalized tokens in alignment reports.
- Conservative subtitle formatting: only converts spoken numbers in clear numeric/engineering
  contexts so natural prose ("one thing", "two things") remains untouched.
"""

from __future__ import annotations

import re

_ONES = {
    "zero": 0, "oh": 0, "one": 1, "two": 2, "three": 3, "four": 4,
    "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
}
_TEENS = {
    "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
}
_TENS = {
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
    "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
}
_SMALL_NUM = {**_ONES, **_TEENS, **_TENS}

_DIGIT_WORDS = r"(?:zero|oh|one|two|three|four|five|six|seven|eight|nine)"
_ONES_NO_OH = r"(?:zero|one|two|three|four|five|six|seven|eight|nine)"
_UNDER_100 = (
    r"(?:(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)(?:[-\s]+(?:one|two|three|four|five|six|seven|eight|nine))?"
    r"|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen"
    r"|zero|one|two|three|four|five|six|seven|eight|nine)"
)

# Multi-word spoken integer phrases (e.g. "one thousand and thirty", "nine hundred and ninety",
# "a hundred and twenty", "eleven hundred", "twenty five").
_SPOKEN_COMPOUND_RE = re.compile(
    r"\b("
    r"(?:(?:a|one|two|three|four|five|six|seven|eight|nine)\s+thousand(?:\s+and)?(?:\s+"
    + _ONES_NO_OH
    + r"\s+hundred)?(?:\s+(?:and\s+)?"
    + _UNDER_100
    + r")?)"
    r"|(?:(?:a|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen)\s+hundred(?:\s+(?:and\s+)?"
    + _UNDER_100
    + r")?)"
    r"|(?:(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)[-\s]+(?:one|two|three|four|five|six|seven|eight|nine))"
    r")\b",
    re.IGNORECASE,
)

# "two and a half", "three and a half"
_AND_A_HALF_RE = re.compile(
    r"\b(" + _UNDER_100 + r")\s+and\s+a\s+half\b",
    re.IGNORECASE,
)

# "zero point four one", "one point seven eight", "sixteen point six", "two point seven"
_DECIMAL_PHRASE_RE = re.compile(
    r"\b(" + _UNDER_100 + r")\s+point\s+(" + _DIGIT_WORDS + r"(?:\s+" + _DIGIT_WORDS + r"){0,5})\b",
    re.IGNORECASE,
)

# Standalone spoken numbers (e.g. "twenty", "seventy", "eight", "six") used during ASR alignment
# or when adjacent to an explicit engineering unit/preposition in subtitles.
_STANDALONE_SPOKEN_RE = re.compile(
    r"\b(zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|"
    r"fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|"
    r"sixty|seventy|eighty|ninety)\b",
    re.IGNORECASE,
)

_ENGINEERING_UNIT_FOLLOW_RE = re.compile(
    r"^(?:\s*(?:km/h|km\s+per\s+hour|kilometers?\s+(?:per|an)\s+hour|m/s|meters?\s+per\s+second|"
    r"kw|kilowatts?|watts?|newtons?|mbar|millibars?|pascals?|kpa|percent|%|degrees?|°|"
    r"square\s+meters?|kg|kilograms?|km|kilometers?|seconds?|minutes?|hours?|times)\b)",
    re.IGNORECASE,
)

_TERM_VARIANTS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bair\s+speed\b", re.IGNORECASE), "airspeed"),
    (re.compile(r"\bcross\s+wind\b", re.IGNORECASE), "crosswind"),
    (re.compile(r"\bhead\s+wind\b", re.IGNORECASE), "headwind"),
    (re.compile(r"\btail\s+wind\b", re.IGNORECASE), "tailwind"),
    (re.compile(r"\bdown\s+force\b", re.IGNORECASE), "downforce"),
    (re.compile(r"\bper\s+cent\b", re.IGNORECASE), "percent"),
)

_UNIT_VARIANTS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"(?<=\d)\s*km\s*/?\s*h\b", re.IGNORECASE), " kilometers per hour"),
    (re.compile(r"(?<=\d)\s*km\s+per\s+hour\b", re.IGNORECASE), " kilometers per hour"),
    (re.compile(r"\bkilometers?\s+an\s+hour\b", re.IGNORECASE), "kilometers per hour"),
    (re.compile(r"\bkilometres?\s+(?:per|an)\s+hour\b", re.IGNORECASE), "kilometers per hour"),
    (re.compile(r"(?<=\d)\s*m\s*/\s*s\b", re.IGNORECASE), " meters per second"),
    (re.compile(r"(?<=\d)\s*m(?=\s+per second\b)", re.IGNORECASE), " meters"),
    (re.compile(r"(?<=\d)\s*k\s*w\b", re.IGNORECASE), " kilowatts"),
    (re.compile(r"\bkilowatt\b", re.IGNORECASE), "kilowatts"),
    (re.compile(r"(?<=\d)\s*mbar\b", re.IGNORECASE), " millibars"),
    (re.compile(r"\bmillibar\b", re.IGNORECASE), "millibars"),
    (re.compile(r"(?<=\d)\s*kpa\b", re.IGNORECASE), " kilopascals"),
    (re.compile(r"(?<=\d)\s*pa\b", re.IGNORECASE), " pascals"),
    (re.compile(r"(?<=\d)\s*m(?:2|²)\b", re.IGNORECASE), " square meters"),
    (re.compile(r"(?<=\d)\s*sq\.?\s*m\b", re.IGNORECASE), " square meters"),
    (re.compile(r"(?<=\d)\s*km\b", re.IGNORECASE), " kilometers"),
    (re.compile(r"(?<=\d)\s*kg\b", re.IGNORECASE), " kilograms"),
    (re.compile(r"(?<=\d)\s*n\b", re.IGNORECASE), " newtons"),
    (re.compile(r"(?<=\d)\s*%", re.IGNORECASE), " percent"),
    (re.compile(r"(?<=\d)\s*°", re.IGNORECASE), " degrees"),
    (re.compile(r"(?<=\d)\s*deg(?:rees?)?\b", re.IGNORECASE), " degrees"),
)


def _parse_under_100(phrase: str) -> int:
    parts = [p for p in re.split(r"[-\s]+", phrase.strip().lower()) if p]
    total = 0
    for part in parts:
        total += _SMALL_NUM[part]
    return total


def _parse_compound_int(phrase: str) -> int:
    tokens = [t for t in re.split(r"[-\s]+", phrase.strip().lower()) if t and t != "and"]
    total = 0
    current = 0
    for tok in tokens:
        if tok == "a":
            current = 1
        elif tok == "hundred":
            current = (current or 1) * 100
        elif tok == "thousand":
            total += (current or 1) * 1000
            current = 0
        else:
            current += _SMALL_NUM[tok]
    return total + current


def normalize_for_alignment(text: str) -> tuple[str, list[str]]:
    """Normalize English text for ASR alignment and return (normalized_text, applied_rules)."""
    rules: list[str] = []
    cleaned = text.lower()

    # 1. Rejoin split decimals ("76 .3" -> "76.3") and strip thousands commas ("1,100" -> "1100")
    s = re.sub(r"(?<=\d)\s+\.(?=\d)", ".", cleaned)
    s = re.sub(r"(?<=\d)\s*,(?=\d{3}(?!\d))", "", s)
    s = re.sub(r"(?<=\d)\s*[-–]\s*(?=\d+\s*%)", " to ", s)
    if s != cleaned:
        rules.append("numeric_punctuation")
        cleaned = s

    # 2. Spoken decimals ("zero point four one" -> "0.41") and halves ("two and a half" -> "2.5")
    def _rep_decimal(m: re.Match[str]) -> str:
        whole = _parse_under_100(m.group(1))
        frac = "".join(str(_ONES[w]) for w in m.group(2).lower().split())
        return f"{whole}.{frac}"

    s = _DECIMAL_PHRASE_RE.sub(_rep_decimal, cleaned)
    s = _AND_A_HALF_RE.sub(lambda m: f"{_parse_under_100(m.group(1))}.5", s)
    if s != cleaned:
        rules.append("decimal_phrase")
        cleaned = s

    # 3. Compound spoken integers ("a hundred and twenty" -> "120", "one thousand and thirty" -> "1030")
    s = _SPOKEN_COMPOUND_RE.sub(lambda m: str(_parse_compound_int(m.group(1))), cleaned)
    if s != cleaned:
        rules.append("spoken_number")
        cleaned = s

    # 4. Standalone spoken numbers (e.g. "twenty" -> "20", "six" -> "6")
    # Preserve "a" (article) and only convert explicit number words.
    s = _STANDALONE_SPOKEN_RE.sub(lambda m: str(_SMALL_NUM[m.group(1).lower()]), cleaned)
    if s != cleaned:
        if "spoken_number" not in rules:
            rules.append("spoken_number")
        cleaned = s

    # 5. Engineering unit variants
    unit_changed = False
    for pattern, replacement in _UNIT_VARIANTS:
        nxt = pattern.sub(replacement, cleaned)
        if nxt != cleaned:
            unit_changed = True
            cleaned = nxt
    if unit_changed:
        rules.append("unit_variant")

    # 6. Engineering term variants (compound words / spacing)
    term_changed = False
    for pattern, replacement in _TERM_VARIANTS:
        nxt = pattern.sub(replacement, cleaned)
        if nxt != cleaned:
            term_changed = True
            cleaned = nxt
    if term_changed:
        rules.append("term_variant")

    return cleaned, rules


def format_engineering_subtitle(text: str) -> str:
    """Conservatively standardize spoken engineering numbers in English display subtitles.

    Does not touch natural prose such as "one thing", "two things", or "a second".
    """
    out = text

    def _rep_decimal(m: re.Match[str]) -> str:
        whole = _parse_under_100(m.group(1))
        frac = "".join(str(_ONES[w]) for w in m.group(2).lower().split())
        return f"{whole}.{frac}"

    out = _DECIMAL_PHRASE_RE.sub(_rep_decimal, out)
    out = _AND_A_HALF_RE.sub(lambda m: f"{_parse_under_100(m.group(1))}.5", out)
    out = _SPOKEN_COMPOUND_RE.sub(lambda m: str(_parse_compound_int(m.group(1))), out)

    # Convert standalone spoken numbers ONLY when directly followed by an engineering unit
    # or preceded by "at / from / to / of / about / almost / nearly / by / reaches"
    # and NOT followed by generic nouns like "thing(s) / second / car / curve".
    def _rep_contextual(m: re.Match[str]) -> str:
        word = m.group(1)
        val = _SMALL_NUM[word.lower()]
        after = out[m.end():]
        before = out[:m.start()]
        if _ENGINEERING_UNIT_FOLLOW_RE.search(after):
            # Keep "one second" natural unless numeric comparison is explicit
            if word.lower() == "one" and re.match(r"^\s+second\b", after, re.IGNORECASE):
                return word
            return str(val)
        if val >= 2 and re.search(
            r"\b(?:from|to|at|of|almost|nearly|reaches)\s+$", before, re.IGNORECASE
        ):
            if re.match(r"^\s*(?:[.,;?!)]|$|\b(?:to|and|or|in|on|the|for)\b)", after, re.IGNORECASE):
                return str(val)
        return word

    out = _STANDALONE_SPOKEN_RE.sub(_rep_contextual, out)

    # Standardize common engineering unit spellings in subtitles after digits
    out = re.sub(r"(?<=\d)\s+kilometers\s+(?:per|an)\s+hour\b", " km/h", out, flags=re.IGNORECASE)
    out = re.sub(r"(?<=\d)\s+kilowatts?\b", " kW", out, flags=re.IGNORECASE)
    out = re.sub(r"(?<=\d)\s+millibars?\b", " mbar", out, flags=re.IGNORECASE)
    out = re.sub(r"(?<=\d)\s+percent\b", "%", out, flags=re.IGNORECASE)
    return out


_ZH_DIGITS = {"零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
_ZH_NUM_CHARS = r"[零〇一二两三四五六七八九十百千]"
_ZH_DEC_CHARS = r"[零〇一二三四五六七八九]"


def _parse_zh_int(s: str) -> int:
    total = 0
    num = 0
    for ch in s:
        if ch in _ZH_DIGITS:
            num = _ZH_DIGITS[ch]
        elif ch == "十":
            total += (num if num else 1) * 10
            num = 0
        elif ch == "百":
            total += (num if num else 1) * 100
            num = 0
        elif ch == "千":
            total += (num if num else 1) * 1000
            num = 0
    return total + num


def _parse_zh_number(s: str) -> str:
    if "点" in s:
        whole_s, frac_s = s.split("点", 1)
        whole = _parse_zh_int(whole_s) if whole_s else 0
        frac = "".join(str(_ZH_DIGITS[c]) for c in frac_s if c in _ZH_DIGITS)
        return f"{whole}.{frac}"
    return str(_parse_zh_int(s))


def format_engineering_zh_subtitle(text: str, en_text: str = "") -> str:
    """Standardize Chinese engineering numbers to Arabic digits while keeping natural prose.

    When *en_text* is supplied, standalone small Chinese numbers are only converted if their
    numeric value actually appears as digits in *en_text*, preventing prose like '一辆车' or
    '同一秒' from being turned into '1 辆车'.
    """
    en_nums = set(re.findall(r"\d+(?:\.\d+)?", en_text)) if en_text else None
    out = text

    # 1. Percentages: 百分之七十二点八 -> 72.8%
    out = re.sub(
        r"百分之(" + _ZH_NUM_CHARS + r"+(?:点" + _ZH_DEC_CHARS + r"+)?)",
        lambda m: _parse_zh_number(m.group(1)) + "%",
        out,
    )

    # 2. Explicit decimals: 一点三四 -> 1.34, 零点八 -> 0.8
    out = re.sub(
        r"(" + _ZH_NUM_CHARS + r"+点" + _ZH_DEC_CHARS + r"+)",
        lambda m: _parse_zh_number(m.group(1)),
        out,
    )

    # 3. Compound Chinese integers (>= 100 or containing 百/千, or >= 10 with 十):
    # e.g. 一百二十 -> 120, 九百九十 -> 990, 一千零三十 -> 1030, 六十 -> 60, 五十 -> 50
    def _rep_compound(m: re.Match[str]) -> str:
        raw = m.group(1)
        val = _parse_zh_int(raw)
        if en_nums is not None and str(val) not in en_nums:
            return raw
        return str(val)

    out = re.sub(
        r"([一二两三四五六七八九]?[百千]" + _ZH_NUM_CHARS + r"*|[二三四五六七八九]十[一二三四五六七八九]?|十[一二三四五六七八九]?)",
        _rep_compound,
        out,
    )

    # 4. Half expressions: 二点五 / 三点五 already handled; 两度半 / 三倍半
    out = re.sub(
        r"([一二两三四五六七八九])(度|倍|个)半",
        lambda m: f"{_ZH_DIGITS[m.group(1)]}.5 {m.group(2)}"
        if (en_nums is None or f"{_ZH_DIGITS[m.group(1)]}.5" in en_nums)
        else m.group(0),
        out,
    )

    # 5. Single-digit engineering quantities before explicit units (千瓦/牛/帕/毫巴/度/公里/米/分钟/小时/秒/倍/成)
    def _rep_unit_digit(m: re.Match[str]) -> str:
        raw_num, unit = m.group(1), m.group(2)
        val = _ZH_DIGITS[raw_num]
        if en_nums is not None and str(val) not in en_nums:
            return m.group(0)
        return f"{val} {unit}"

    out = re.sub(
        r"([零一二三四五六七八九])(千瓦时|千瓦|牛顿|牛|帕斯卡|帕|毫巴|摄氏度|度|公里|千米|米|分钟|小时|倍)",
        _rep_unit_digit,
        out,
    )
    return out
