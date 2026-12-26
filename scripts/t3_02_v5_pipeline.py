"""Build a reviewable T3-02 V5 production contract from existing course inputs."""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "CourseControl/src"))
from course_control.platform.workspace_layout import content_root

CONTENT = content_root(ROOT)
PROJECT = CONTENT / "projects/automotive-aerodynamics"
LESSON = CONTENT / "lessons/t3-02-power-cube-law"
OUTPUT = CONTENT / "build/automotive-aerodynamics/t3-02-power-cube-law/v5-production"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    project = yaml.safe_load((PROJECT / "project.yaml").read_text(encoding="utf-8"))
    card = yaml.safe_load((CONTENT / "runtime/course-content/automotive-aerodynamics/episodes/T3-02/card.yaml").read_text(encoding="utf-8"))
    reference = project["production"]["course"]["production_reference"]
    if not (card["episode"] == "T3-02" and card["slug"] == LESSON.name):
        raise ValueError('Production contract mismatch: card["episode"] == "T3-02" and card["slug"] == LESSON.name')
    if not (card["target_seconds"] == 600):
        raise ValueError('Production contract mismatch: card["target_seconds"] == 600')
    if not ((reference["episode"], reference["edition"]) == ("T3-01", "final-v2")):
        raise ValueError('Production contract mismatch: (reference["episode"], reference["edition"]) == ("T3-01", "final-v2")')
    marker = json.loads((LESSON / "course-reference.json").read_text(encoding="utf-8"))
    if not (marker["card_sha256"] == digest(CONTENT / "runtime/course-content/automotive-aerodynamics/episodes/T3-02/card.yaml")):
        raise ValueError('Production contract mismatch: marker["card_sha256"] == digest(CONTENT / "runtime/course-content/automotive-aerodynamics/episodes/T3-02/card.yaml")')
    if not (marker["reference"]["manifest_sha256"] == reference["manifest_sha256"]):
        raise ValueError('Production contract mismatch: marker["reference"]["manifest_sha256"] == reference["manifest_sha256"]')
    details = (CONTENT / "runtime/course-content/automotive-aerodynamics/T3-逐集细排.md").read_text(encoding="utf-8")
    section = details.split("### T3-02 ", 1)[1].split("### T3-03 ", 1)[0]
    if not (all(s in section for s in ("600 秒", "F-3.6", "F-3.7", "72.8%"))):
        raise ValueError('Production contract mismatch: all(s in section for s in ("600 秒", "F-3.6", "F-3.7", "72.8%"))')
    facts = json.loads((LESSON / "fact_sheet.json").read_text(encoding="utf-8"))
    if not (facts["cases"]["book_b_class"]["yaw_sensitivity"]["flat_up_to_deg"] == 2.5):
        raise ValueError('Production contract mismatch: facts["cases"]["book_b_class"]["yaw_sensitivity"]["flat_up_to_deg"] == 2.5')
    stages = [
        ("B01", 45, "100→120 km/h", "speed, drag and aero-power comparison"),
        ("B02", 85, "力、功与功率", "force-distance and power-time views"),
        ("B03", 90, "三次方推导", "assumptions, units and geometric proof"),
        ("B04", 100, "B-Class 算例", "Table 3.1 parameters and computed curves"),
        ("B05", 90, "灵敏度与减阻", "exact and local changes with design example"),
        ("B06", 110, "密度、风与偏航", "original Figures 3.6 and 3.7"),
        ("B07", 55, "轮端与轴端", "power boundary and efficiency assumption"),
        ("B08", 25, "工程结论", "T3-03 and T3-06 boundaries"),
    ]
    if not (sum(row[1] for row in stages) == card["target_seconds"]):
        raise ValueError('Production contract mismatch: sum(row[1] for row in stages) == card["target_seconds"]')
    inputs = [PROJECT / "project.yaml", PROJECT / reference["guide"], LESSON / "course-reference.json", LESSON / "fact_sheet.json", CONTENT / "runtime/course-content/automotive-aerodynamics/T3-逐集细排.md"]
    result = {"episode": "T3-02", "status": "static planning", "target_seconds": 600,
              "reference": reference, "stages": [{"id": a, "seconds": b, "purpose": c, "proof": d} for a, b, c, d in stages],
              "inputs": {str(p): digest(p) for p in inputs},
              "gates": ["evidence and errata", "bound calculation", "sharing script", "static storyboard review", "actual voice and subtitle preflight", "checked render and author release"]}
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / "production-contract.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# T3-02 V5 生产交接", "", "范围与输入已绑定。当前状态为静态策划，不能据此认定配音、渲染或验收完成。", "", "| 段落 | 秒数 | 目的 | 可观察证据 |", "|---|---:|---|---|"]
    lines.extend(f"| {a} | {b} | {c} | {d} |" for a, b, c, d in stages)
    lines += ["", "后续按证据及勘误、数据绑定、分享稿、静态分镜、真实音轨与字幕、合成验收逐道交接。每道记录输入哈希、产物、检查结果和未验证项。", "", "图 3.6、图 3.7 为本集原书必用证据。最高车速求解留给 T3-03，完整续航换算留给 T3-06。"]
    (OUTPUT / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(OUTPUT)


if __name__ == "__main__":
    main()
