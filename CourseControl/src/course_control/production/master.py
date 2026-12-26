"""Content-root defaults and course-level references for new lessons."""
import hashlib
import json
from pathlib import Path
import re

import yaml


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def needs_reference(course, episode):
    return str(course).lower() == "automotive-aerodynamics" and not re.fullmatch(
        r"T[012]-(?:H)?\d{2}", episode or "", re.I
    )


def course_reference(root: Path, course: str, episode: str, config: dict) -> dict | None:
    """Bind the accepted example to a new card without copying its lesson content."""
    if not needs_reference(course, episode):
        return None
    from course_control.delivery.project import CourseReference

    if not config.get("production_reference"):
        raise ValueError(f"{course}: missing project production_reference")
    ref = CourseReference.model_validate(config["production_reference"])
    cards = (root / config["cards_dir"]).resolve()
    guide = (root / "projects" / course / ref.guide).resolve()
    if root not in cards.parents or guide.parent != root / "projects" / course:
        raise ValueError("Invalid project reference paths")
    if not re.fullmatch(r"T\d+-H?\d{2}", episode):
        raise ValueError("Missing or invalid course episode")
    example = yaml.safe_load((cards / ref.episode / "card.yaml").read_text(encoding="utf8"))
    if example["episode"] != ref.episode or not re.fullmatch(r"[a-z0-9-]+", example["slug"]):
        raise ValueError("Invalid reference card")
    delivery = root / "deliver" / example["slug"] / ref.edition
    if not (delivery / "manifest.json").is_file():
        delivery = root / "deliver" / course / example["slug"] / ref.edition
    manifest = delivery / "manifest.json"
    if sha(manifest) != ref.manifest_sha256:
        raise ValueError("Accepted course reference manifest changed")
    files = read(manifest)["sha256"]
    for name in ("review.html", "quality/preflight.html"):
        if files.get(name) != sha(delivery / name):
            raise ValueError(f"Reference review material changed: {name}")
    card_path = cards / episode / "card.yaml"
    card = yaml.safe_load(card_path.read_text(encoding="utf8"))
    if card["episode"] != episode or not str(card.get("core_question") or "").strip():
        raise ValueError(f"{episode}: missing card identity or core question")
    return dict(course=course, episode=episode, slug=card["slug"], target_seconds=card["target_seconds"],
                core_question=card["core_question"], card_sha256=sha(card_path),
                reference=ref.model_dump(), guide_sha256=sha(guide),
                delivery=delivery.relative_to(root).as_posix())


def verify_reference(paths):
    lesson = paths.lesson_dir
    config = paths.lesson
    marker = lesson / "course-reference.json"
    if not needs_reference(config.course_id, config.episode_id):
        if marker.exists():
            raise ValueError("Course reference detached from lesson identity")
        return
    root = lesson.parents[1]
    project = root / "projects" / config.course_id / "project.yaml"
    course = yaml.safe_load(project.read_text(encoding="utf8"))["production"]["course"]
    expected = course_reference(root, config.course_id, config.episode_id, course)
    if (expected["slug"] != lesson.name or config.lesson_id != lesson.name or not config.duration
            or expected["target_seconds"] != config.duration.target_seconds):
        raise ValueError("Lesson differs from course card")
    if config.build.variant != "course":
        raise ValueError("Expected course build variant")
    for name in ("production-baseline.json", "preflight.json"):
        if not (lesson / name).is_file():
            raise ValueError(f"Missing course file: {name}")
    # The signed example predates the per-lesson copy. Keep its inputs immutable.
    if config.episode_id != expected["reference"]["episode"]:
        if read(marker) != expected:
            raise ValueError("Course reference or episode card drift. Review the changes before rebinding.")
        if "course-reference.json" not in read(lesson / "preflight.json")["sources"]:
            raise ValueError("Course reference missing from preflight sources")


def master(root: Path):
    base = root / "templates"
    pin = read(base / "default-course.json")
    directory = (base / pin["template"]).resolve()
    if directory.parent != base.resolve() or sha(directory / "snapshot.json") != pin["snapshot_sha256"]:
        raise ValueError("Course template identity changed")
    for name, digest in read(directory / "snapshot.json").items():
        if sha(directory / name) != digest:
            raise ValueError(f"Changed master file: {name}")
    for name, digest in pin.get("render_standard", {}).items():
        if Path(name).name != name or sha(base / "render-standard" / name) != digest:
            raise ValueError(f"Changed render standard: {name}")
    return directory, read(directory / "defaults.json")


def initialize(root: Path, course: str, episode: str, dry_run: bool):
    root = root.resolve()
    if not all(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", x) for x in [course, episode]):
        raise ValueError("Invalid course or episode identifier")
    if course.lower() == "automotive-aerodynamics" and re.match(r"^T[012]-", episode, re.I):
        raise ValueError("Historical course episodes are frozen")
    template, policy = master(root)
    project = yaml.safe_load((root / "projects" / course / "project.yaml").read_text(encoding="utf-8"))
    config = project["production"]["course"]
    cards = root / config["cards_dir"]
    card = yaml.safe_load((cards / episode / "card.yaml").read_text(encoding="utf-8"))
    slug = card["slug"]
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug) or card["episode"] != episode:
        raise ValueError("Invalid card or slug")
    if course.lower() == "automotive-aerodynamics" and re.match(r"^(t[012]-|aero-ch1-s1-1-poc$)", slug):
        raise ValueError("Historical course folders are frozen")
    target = root / "lessons" / slug
    if target.resolve() != target or target.exists():
        raise ValueError(f"Refusing to overwrite or redirect: {target}")
    reference = course_reference(root, course, episode, config)
    if reference and not {"preflight.json", "symbols.json"} <= set(
            read(template.parent / "default-course.json").get("render_standard", {})):
        raise ValueError("Missing course preflight or symbols template")
    lesson = yaml.safe_load((template / "lesson.yaml").read_text(encoding="utf-8"))
    seconds = int(card["target_seconds"])
    if seconds <= 0:
        raise ValueError("Nonpositive duration")
    lesson.update(lesson_id=slug, course_id=course, episode_id=episode, title_zh=card["title"],
                  title_en=card.get("title_en", ""), status="draft",
                  duration={"profile":"standard", "target_seconds":seconds})
    if reference:
        lesson["build"] = {"variant": "course"}
    if not dry_run:
        target.mkdir(parents=True)
        (target / "assets").mkdir()
        (target / "lesson.yaml").write_text(yaml.safe_dump(lesson, allow_unicode=True, sort_keys=False),
                                             encoding="utf-8")
        for original, name in [("final-composition.json", "final-composition.json"),
                               ("defaults.json", "production-baseline.json"),
                               ("layout.py", "layout.py")]:
            (target / name).write_bytes((template / original).read_bytes())
        standard = root / "templates" / "render-standard"
        for name in read(template.parent / "default-course.json").get("render_standard", {}):
            if name == "symbols.json" and course.lower() != "automotive-aerodynamics":
                continue
            (target / name).write_bytes((standard / name).read_bytes())
        if reference:
            contract = read(target / "preflight.json")
            contract["sources"].append("course-reference.json")
            for name, data in (("course-reference.json", reference), ("preflight.json", contract)):
                (target / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                                           encoding="utf8")
    return target, policy


def verify_baseline(paths):
    lesson = paths.lesson_dir
    root = lesson.parents[1]
    _, policy = master(root)
    verify_reference(paths)
    standard = root / "templates" / "render-standard"
    if "preflight.json" in read(root / "templates/default-course.json").get("render_standard", {}):
        if not (lesson / "preflight.json").is_file():
            raise ValueError("Missing pre-render visual contract")
        if str(paths.lesson.course_id).lower() == "automotive-aerodynamics" and (
            sha(lesson / "symbols.json") != sha(standard / "symbols.json")
        ):
            raise ValueError("Course symbols changed")
    if read(lesson / "production-baseline.json") != policy:
        raise ValueError("Lesson baseline differs from the master")
    comp = read(lesson / "final-composition.json")
    bands = read(paths.build_root / "bands.json")
    if (comp["theme"] != policy["theme"] or bands["background"] != policy["colors"]["paper"]
            or any(bands[k] != policy[k] for k in ("theme","colors","areas","canvas"))
            or paths.lesson.outputs.fps != policy["fps"]
            or list(paths.lesson.outputs.resolution) != policy["canvas"]):
        raise ValueError("Theme or safe area drift")
    voice = read(paths.build_root / "voice.json")
    speaker = paths.lesson.narration.voice_bible
    if (speaker != policy["voice_bible"] or voice["voice"] != speaker or
            paths.lesson.narration.mode != policy["mode"] or
            voice["mode"] != policy["mode"] or voice["bible"] != policy["voice_sha256"] or
            sha(root / "audio" / "voice-bibles" / f"{speaker}.yaml") != policy["voice_sha256"]):
        raise ValueError("Narrator identity changed")
    data = read(paths.build_root / policy["data"])
    if (data["producer_hash"] != sha(lesson / policy["producer"]) or
            data["source_hash"] != sha(lesson / "fact_sheet.json") or
            not (lesson / policy["verifier"]).is_file()):
        raise ValueError("Missing or stale computation evidence")
