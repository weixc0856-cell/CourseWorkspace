"""Fail closed before rendering or encoding. No model-generated pass/fail fields."""
import json
import re
import wave

from course_control.production.master import read, sha, verify_baseline
from course_control.voice.engineering_text import normalize_for_alignment


def expect(ok, message):
    if not ok:
        raise ValueError(message)


def digits(text):
    text = re.sub(r"(?<=\d)\s*,(?=\d{3}(?!\d))", "", text)
    return re.findall(r"\d+(?:\.\d+)?", re.sub(r"(?<=\d)\s+\.(?=\d)", ".", text))


def validate(plan, evidence, contract, target_frames):
    shots = plan["shots"]
    fps = plan["fps"]
    expect(shots and len(shots) == len(evidence), "Missing shot observations")
    expect(contract["objectives"] and contract["proofs"], "Map objectives and visual proofs first")
    ids = [s["id"] for s in shots]
    expect(len(set(ids)) == len(ids), "Duplicate shot")
    for objective, refs in contract["objectives"].items():
        expect(objective and refs and set(refs) <= set(ids), f"Unmapped objective {objective}")
    expect(set(contract["proofs"]) <= set(ids), "Obsolete visual proof")
    for sid, rule in contract["proofs"].items():
        expect(isinstance(rule, dict) and rule and set(rule) <= {"visual", "active", "forces"},
               f"{sid} missing or unknown visual assertion")
        if "visual" in rule:
            expect(isinstance(rule["visual"], str) and rule["visual"].strip(), f"{sid} empty visual")
        for name in ("active", "forces"):
            if name in rule:
                expect(isinstance(rule[name], list), f"{sid} invalid {name}")
    frame = 0
    for s, obs in zip(shots, evidence, strict=True):
        sid = s["id"]
        where = f"{sid} {frame / fps:.2f}s"
        expect(obs["id"] == sid and s["start"] == frame, f"{where} timing or order")
        n = s["frames"]
        expect(0 < s["spoken_frames"] <= n, f"{where} clipped speech")
        parts = s["parts"]
        offsets = [p["offset"] for p in parts]
        expect(offsets and offsets[0] == 0 and
               all(b - a >= fps for a, b in zip(offsets, offsets[1:] + [n])), f"{where} caption timing")
        expect(" ".join(p["en"] for p in parts) == s["en"] and
               "".join(p["zh"] for p in parts) == s["zh"], f"{where} caption text")
        for i, part in enumerate(parts):
            expect(part["zh"] and part["en"] and digits(part["en"]) == digits(part["zh"]),
                   f"{where} cue {i+1} numeric mismatch")
            if i:
                left, right = parts[i-1]["en"], part["en"]
                split = (re.search(r"\d$", left) and
                         re.match(r"(?:kilometers|km/h|meters|m/s|times|percent|newtons|kilograms)\b", right, re.I))
                split = split or (re.search(r"\b(about|roughly|approximately)$", left, re.I)
                                  and re.match(r"\d", right))
                expect(not split, f"{where} cue {i+1} split numeric phrase")
        required = {0, n // 2, n-1, *offsets, *s["events"], *s["numbers"]}
        samples = obs["samples"]
        expect(required <= {r["at"] for r in samples}, f"{where} incomplete keyframes")
        rule = contract["proofs"].get(sid, {})
        for r in samples:
            loc = f"{sid} {(frame+r['at'])/fps:.2f}s"
            expect(not r["issues"], f"{loc} {r['issues']}")
            if rule.get("visual"):
                expect(rule["visual"] in r["visual"], f"{loc} missing {rule['visual']}")
            if "active" in rule:
                expect(sorted(r["active"]) == sorted(rule["active"]), f"{loc} stale highlights")
            if r["at"] == n-1 and "forces" in rule:
                expect(sorted(r["forces"]) == sorted(rule["forces"]), f"{loc} wrong forces")
        frame += n
    expect(frame == plan["total"] == target_frames, "Timeline duration mismatch")


def fingerprint(paths):
    folder, cache = paths.lesson_dir, paths.build_root
    files = [folder / f for f in ("preflight.json", "lesson.yaml", "final-composition.json",
                                   "production-baseline.json", "fact_sheet.json")]
    for name in read(folder / "preflight.json")["sources"]:
        path = (folder / name).resolve()
        expect(folder.resolve() in path.parents, "Invalid source path")
        files.append(path)
    files.extend(cache / name for name in ("frame-plan.json", "computed_data.json", "bands.json",
        "voice.json", "audio/wayne.wav", "storyboard.yaml", "en.srt", "zh.srt", "both.srt", "observations.json"))
    files.extend(folder.glob("*.py"))
    files.extend(folder.glob("*.jsx"))
    files.extend(folder.glob("*.cjs"))
    return {str(p): sha(p) for p in files}


def run(paths, target_frames=None):
    cache = paths.build_root
    report = cache / "quality/preflight.json"
    report.parent.mkdir(parents=True, exist_ok=True)
    result = {"status": "FAIL", "human_review": "pending"}
    try:
        verify_baseline(paths)
        plan = read(cache / "frame-plan.json")
        voice = read(cache / "voice.json")
        contract = read(paths.lesson_dir / "preflight.json")
        obs = read(cache / "observations.json")
        fps = paths.lesson.outputs.fps
        expect(fps == plan["fps"] and plan["voice"] == voice["voice"] and
               plan["theme"] == read(cache / "bands.json")["theme"], "Identity drift")
        expect([s.id for s in paths.storyboard.shots] == [s["id"] for s in plan["shots"]], "Storyboard drift")
        for name in ("frame-plan.json", "computed_data.json", "bands.json"):
            expect(obs["inputs"][name] == sha(cache / name), f"Stale browser evidence {name}")
        validate(plan, obs["shots"], contract, target_frames if target_frames is not None else paths.lesson.duration.target_seconds * fps)
        with wave.open(str(cache / "audio/wayne.wav"), "rb") as src:
            expect(src.getnframes()*fps == plan["total"]*src.getframerate(), "Audio length")
        warnings = []
        numeric_errors = []
        for shot, clip in zip(plan["shots"], voice["clips"], strict=True):
            sid = shot["id"]
            record = read(cache / "words" / (sid+".json"))
            audio = cache / "audio" / voice["voice"] / clip["file"]
            expect(sid == clip["id"] and sha(audio) == clip["sha256"] == record["sha256"], sid+" stale audio")
            expected = digits(shot["en"])
            norm_transcript, _ = normalize_for_alignment(record["transcript"])
            norm_transcript = re.sub(r"(\d+\.\d+)\s*,\s*(\d+)", r"\1\2", norm_transcript)
            heard_digits = sorted(set(digits(record["transcript"]) + digits(norm_transcript)))
            mismatch = any(x not in heard_digits for x in expected) if expected else False
            if expected and mismatch:
                numeric_errors.append(sid)
            if record["coverage"] < .85 or mismatch:
                warnings.append({"shot": sid, "at": shot["start"]/fps, "heard": record["transcript"]})
        result.update(shots=len(plan["shots"]), samples=sum(len(x["samples"]) for x in obs["shots"]),
                      warnings=warnings, inputs=fingerprint(paths))
        expect(not numeric_errors, f"Check numeric speech in {numeric_errors}")
        result["status"] = "WARN" if warnings else "PASS"
    except Exception as exc:
        result["failure"] = str(exc)
        raise
    finally:
        report.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8")
    return result


def verify_current(paths):
    verify_baseline(paths)
    result = read(paths.build_root / "quality/preflight.json")
    expect(result["status"] in ("PASS", "WARN") and result["inputs"] == fingerprint(paths),
           "Missing or stale pre-render evidence. Repeat preflight.")
