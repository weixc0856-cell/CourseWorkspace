"""Validate untrusted bilingual copy against a trusted, model-independent shot list."""
from __future__ import annotations

from collections import Counter
from hashlib import sha256
import json
import re

SLOT = re.compile(r"\{([a-z][a-z_0-9]*)\}")
ENGLISH = re.compile(r"[a-zA-Z]+(?:[-'][a-zA-Z]+)*|\d+(?:\.\d+)?")
CJK = re.compile(r"[\u3400-\u9fff]")


def fingerprint(packet: dict) -> str:
    payload = json.dumps(packet, sort_keys=True, ensure_ascii=False, allow_nan=False)
    return sha256(payload.encode("utf8")).hexdigest()


def validate_copy(packet: dict, response: dict) -> list[dict]:
    """Only return display strings. Never evaluate format expressions or model code."""
    if not isinstance(response, dict) or set(response) != {"revision", "lines"}:
        raise ValueError("Return only revision and lines")
    if response["revision"] != fingerprint(packet):
        raise ValueError("Stale input. Re-read this section's current packet.")
    lines = response["lines"]
    shots = packet["shots"]
    if not isinstance(lines, list) or len(lines) != len(shots) or not shots:
        raise ValueError("Wrong shot count")
    output = []
    count = 0
    for line, shot in zip(lines, shots, strict=True):
        sid = shot["id"]
        if not isinstance(line, dict) or set(line) != {"id", "en", "zh"} or line["id"] != sid:
            raise ValueError(f"{sid} expected id, en and zh in the assigned order")
        bound = {"id": sid}
        for language in ("en", "zh"):
            raw = line[language]
            if not isinstance(raw, str) or not raw.strip():
                raise ValueError(f"{sid} empty {language}")
            plain = SLOT.sub("", raw)
            if re.search(r"[{}<>\d\x00-\x1f]", plain) or Counter(SLOT.findall(raw)) != Counter(shot["slots"]):
                raise ValueError(f"{sid} {language} use exactly {shot['slots']} and no literal numbers or markup")
            if language == "en":
                if CJK.search(plain) or not ENGLISH.search(plain):
                    raise ValueError(f"{sid} English required")
                if re.search(r"\b(the book|according to|chapter)\b", raw, re.I):
                    raise ValueError(f"{sid} rewrite as direct explanation")
            elif not CJK.search(plain):
                raise ValueError(f"{sid} Chinese required")
            bound[language] = SLOT.sub(lambda m: str(packet["values"][m[1]]), raw.strip())
        n = len(ENGLISH.findall(bound["en"]))
        if not 5 <= n <= 38:
            raise ValueError(f"{sid} {n} words, split or revise the sentence")
        count += n
        output.append(bound)
    low, high = packet["word_range"]
    if not low <= count <= high:
        raise ValueError(f"{packet['section']} has {count} English words, expected {low} to {high}")
    return output
