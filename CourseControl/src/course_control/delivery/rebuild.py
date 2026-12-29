"""Incremental rebuild: compare current shot fingerprints with the last run."""
from __future__ import annotations

from dataclasses import dataclass, field

from course_control.delivery.schema import ShotFingerprint


@dataclass
class ShotDelta:
    shot_id: str
    change: str
    reasons: list[str] = field(default_factory=list)
    actions: list[str] = field(default_factory=list)
    needs_render: bool = False


def diff_fingerprints(previous: list[ShotFingerprint], current: list[ShotFingerprint]) -> list[ShotDelta]:
    old = {item.shot_id: item for item in previous}
    new = {item.shot_id: item for item in current}
    deltas: list[ShotDelta] = []
    for shot_id in sorted(new, key=lambda value: (new[value].slide, value)):
        item = new[shot_id]
        before = old.get(shot_id)
        if before is None:
            deltas.append(
                ShotDelta(shot_id, "redesign", ["new shot"], ["write direction", "render scene", "compose"],
                          needs_render=True)
            )
            continue
        reasons, actions = [], []
        change = "recompose"
        if item.direction_sha256 != before.direction_sha256:
            reasons.append("direction file changed")
        if item.narration_sha256 != before.narration_sha256:
            change = "re-narrate"
            reasons.append("narration text changed")
            actions.append("regenerate narration")
        if item.scene_sha256 != before.scene_sha256:
            change = "re-render"
            reasons.append("scene source changed")
        if item.content_sha256 != before.content_sha256:
            change = "redesign"
            reasons.append("claim, visual, engine or page budget changed")
            actions.insert(0, "rewrite direction")
        if reasons:
            needs_render = change in {"redesign", "re-render"}
            actions.extend(["render scene", "compose"] if needs_render else ["recompose"])
            deltas.append(ShotDelta(shot_id, change, reasons, actions, needs_render=needs_render))
    for shot_id in sorted(set(old) - set(new)):
        deltas.append(ShotDelta(shot_id, "redesign", ["shot removed"], ["recompose"]))
    return deltas
