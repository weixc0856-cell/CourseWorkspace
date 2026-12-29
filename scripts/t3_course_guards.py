"""Reusable T3+ course production guards: fact-binding verification and per-shot incremental render planning.

Absorbs two platform capabilities into the T3+ course workflow:
1. Fact-binding & placeholder guard (inspired by course_control.rendering.scene_binding)
2. Per-shot visual/voice fingerprint decoupling for incremental rebuilds (inspired by delivery.rebuild)
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

PLACEHOLDER_PATTERNS = (
    re.compile(r"\bTODO\b", re.IGNORECASE),
    re.compile(r"\bTBD\b", re.IGNORECASE),
    re.compile(r"\bNaN\b"),
    re.compile(r"\bundefined\b"),
    re.compile(r"\{\{[^}]+\}\}"),
    re.compile(r"\[placeholder\]", re.IGNORECASE),
)

_NUMBER_RE = re.compile(r"(?<![A-Za-z0-9_])[-+]?\d+(?:\.\d+)?%?")


def sha256_json(obj: Any) -> str:
    payload = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").replace("\u2212", "-").replace("–", "-")).strip()


def extract_numeric_tokens(text: str) -> set[str]:
    return set(_NUMBER_RE.findall(_normalize_text(text)))


def extract_fact_expectations(computed_data: dict[str, Any], frame_plan: dict[str, Any]) -> dict[str, Any]:
    """Derive lesson-level core numeric tokens from computed_data and per-shot spoken expectations."""
    core_tokens: set[str] = set()
    for key in ("rho", "cd", "A"):
        val = computed_data.get(key)
        if isinstance(val, (int, float)):
            core_tokens.add(f"{val:g}")

    series = computed_data.get("series") or {}
    for spec in series.values():
        if not (isinstance(spec, list) and len(spec) >= 4):
            continue
        values = spec[2]
        decimals = spec[3] if isinstance(spec[3], int) else 1
        if isinstance(values, list):
            for v in values:
                if isinstance(v, (int, float)):
                    core_tokens.add(f"{v:.{decimals}f}")

    shots_meta: dict[str, dict[str, Any]] = {}
    for shot in frame_plan.get("shots", []):
        sid = shot["id"]
        shots_meta[sid] = {
            "section": shot.get("section", ""),
            "action": shot.get("action", ""),
            "spoken_numbers": sorted(extract_numeric_tokens(shot.get("en", ""))),
        }

    return {
        "core_tokens": sorted(core_tokens),
        "shots": shots_meta,
    }


def check_fact_bindings(
    observations: dict[str, Any],
    computed_data: dict[str, Any],
    frame_plan: dict[str, Any],
    required_facts: dict[str, list[str]] | None = None,
) -> dict[str, Any]:
    """Verify visible text sampled during --inspect against placeholders and required facts."""
    expectations = extract_fact_expectations(computed_data, frame_plan)
    obs_by_shot = {s["id"]: s for s in observations.get("shots", [])}
    required_facts = required_facts or {}

    placeholder_hits: list[dict[str, Any]] = []
    missing_facts: list[dict[str, Any]] = []
    shots_without_text: list[str] = []
    matched_core: set[str] = set()
    checked_shots = 0

    for shot in frame_plan.get("shots", []):
        sid = shot["id"]
        obs = obs_by_shot.get(sid)
        if not obs:
            missing_facts.append({"shot": sid, "reason": "missing_observation"})
            continue
        checked_shots += 1
        combined_parts: list[str] = []
        for sample in obs.get("samples", []):
            txt = sample.get("visible_text")
            if isinstance(txt, str) and txt.strip():
                combined_parts.append(txt)
        combined = _normalize_text(" ".join(combined_parts))
        if not combined:
            shots_without_text.append(sid)

        for pat in PLACEHOLDER_PATTERNS:
            m = pat.search(combined)
            if m:
                placeholder_hits.append({"shot": sid, "match": m.group(0)})

        for tok in expectations["core_tokens"]:
            if tok in combined:
                matched_core.add(tok)

        for fact in required_facts.get(sid, []):
            norm_fact = _normalize_text(fact)
            if norm_fact and norm_fact not in combined:
                missing_facts.append({"shot": sid, "fact": fact, "reason": "not_visible"})

    status = "FAIL" if (placeholder_hits or missing_facts) else "PASS"
    warnings: list[str] = []
    if shots_without_text:
        warnings.append(f"{len(shots_without_text)} shot(s) had empty visible_text samples")

    return {
        "status": status,
        "checked_shots": checked_shots,
        "total_shots": len(frame_plan.get("shots", [])),
        "matched_core_tokens": sorted(matched_core),
        "core_token_coverage": round(
            len(matched_core) / max(1, len(expectations["core_tokens"])), 3
        ),
        "placeholder_hits": placeholder_hits,
        "missing_facts": missing_facts,
        "shots_without_text": shots_without_text,
        "warnings": warnings,
    }


def compute_shot_fingerprints(
    frame_plan: dict[str, Any],
    computed_data_sha: str,
    bundle_sha: str,
) -> dict[str, dict[str, Any]]:
    """Compute decoupled visual_hash and voice_hash for each shot in frame-plan.json."""
    result: dict[str, dict[str, Any]] = {}
    for shot in frame_plan.get("shots", []):
        sid = shot["id"]
        if sid in result:
            raise ValueError(f"Duplicate shot id: {sid}")
        if (type(shot["start"]) is not int or shot["start"] < 0
                or type(shot["frames"]) is not int or shot["frames"] <= 0):
            raise ValueError(f"Invalid frame range: {sid}")
        visual_payload = {
            "fps": frame_plan.get("fps"),
            "id": sid,
            "section": shot.get("section"),
            "action": shot.get("action"),
            "frames": shot.get("frames"),
            "motion": shot.get("motion"),
            "events": shot.get("events"),
            "numbers": shot.get("numbers"),
            "computed_data_sha": computed_data_sha,
            "bundle_sha": bundle_sha,
        }
        voice_payload = {
            "id": sid,
            "en": shot.get("en"),
            "zh": shot.get("zh"),
            "parts": shot.get("parts"),
        }
        result[sid] = {
            "start": shot["start"],
            "frames": shot["frames"],
            "visual_hash": sha256_json(visual_payload),
            "voice_hash": sha256_json(voice_payload),
        }
    return result


def _frame_present(path: Path) -> bool:
    try:
        return path.is_file() and path.stat().st_size > 0
    except OSError:
        return False


def plan_incremental_render(
    prev_shots: dict[str, dict[str, Any]] | None,
    curr_shots: dict[str, dict[str, Any]],
    frames_dir: Path,
    force_shots: set[str] | None = None,
) -> dict[str, Any]:
    """Decide per-shot render actions without dropping explicit rebuild requests."""
    prev_shots = prev_shots or {}
    force_shots = force_shots or set()
    actions: list[dict[str, Any]] = []
    render_ids: list[str] = []
    voice_only_ids: list[str] = []
    skip_ids: list[str] = []

    for sid, curr in curr_shots.items():
        prev = prev_shots.get(sid)
        start, count = curr["start"], curr["frames"]
        frames_complete = count > 0 and all(
            _frame_present(frames_dir / f"{start + i}.png") for i in range(count)
        )

        reasons: list[str] = []
        if sid in force_shots:
            reasons.append("explicit_force")
        if prev is None:
            reasons.append("new_shot")
        else:
            if prev.get("visual_hash") != curr["visual_hash"]:
                reasons.append("visual_changed")
            if prev.get("start") != start or prev.get("frames") != count:
                reasons.append("timeline_shifted")
        if not frames_complete:
            reasons.append("missing_frames")

        voice_changed = prev is None or prev.get("voice_hash") != curr["voice_hash"]

        if reasons:
            action = "render"
            render_ids.append(sid)
        elif voice_changed:
            action = "reuse_frames_voice_changed"
            voice_only_ids.append(sid)
        else:
            action = "skip"
            skip_ids.append(sid)

        actions.append({
            "id": sid,
            "action": action,
            "reasons": reasons,
            "voice_changed": voice_changed,
            "start": start,
            "frames": count,
        })

    return {
        "total_shots": len(curr_shots),
        "render": render_ids,
        "voice_only": voice_only_ids,
        "skip": skip_ids,
        "actions": actions,
    }
