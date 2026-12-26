"""Read a documentary project's current handoff from any working directory.

No network, model calls, production-state changes, sign-off or publication.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

WORKSPACE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WORKSPACE / "CourseControl/src"))
from course_control.platform.workspace_layout import content_root


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            require(key not in obj, f"Duplicate key {key} in {path.name}")
            obj[key] = value
        return obj

    return json.loads(path.read_text("utf-8-sig"), object_pairs_hook=unique)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify(folder, files):
    for name, expected in files.items():
        require(digest(folder / name) == expected, f"Changed input: {name}")


def context(root, project):
    require(re.fullmatch(r"[a-z0-9][a-z0-9_-]*", project), "Invalid project ID")
    folder = root / "projects" / project
    state = read(folder / "handoff.json")
    spec = yaml.safe_load((folder / "project.yaml").read_text("utf-8-sig"))
    require(spec["project"]["id"] == state["project"] == project, "Wrong project")
    lock = folder / "pipeline.lock.json"
    require(digest(lock) == state["pipeline_sha256"], "Unexpected pipeline version")
    manifest = read(lock)
    verify(folder, manifest["files"])
    kit = folder / state["kit"]
    require(f'{state["kit"]}/manifest.json' in manifest["files"], "Unpinned kit")
    verify(kit, read(kit / "manifest.json")["files"])
    course = spec["production"]["course"]
    paths = [folder / x for x in ("project.yaml", "README.md", "HANDOFF.md", "START.md", "SOP.md")]
    paths.extend(folder / name for name in state.get("references", []))
    paths += [root / course["plan"], root / course["voice_profile"]]
    for episode, record in state["episodes"].items():
        require(re.fullmatch(r"[A-Za-z0-9_-]+", episode), "Invalid episode ID")
        require(record["status"] in ("frozen", "paused", "active"), "Unknown episode status")
        card = root / course["cards_dir"] / episode / "card.yaml"
        data = yaml.safe_load(card.read_text("utf-8-sig"))
        require(data["episode"] == episode and data["slug"] == record["slug"], "Wrong card")
        paths.append(card)
        require(record.get("stage") and record.get("next"), "Missing stage or next action")
        if record["status"] == "active":
            require(record.get("inputs"), "Pin current stage inputs before handoff")
            if record["stage"] == "review":
                required = ("voice-lock.json", "timeline.json", "music.wav", "music-proof.json",
                            "narration.en.wav", "mix.m4a", "listening.csv", "youtube.json")
                require(all((Path(record["master"]) / name).as_posix() in record["inputs"]
                            for name in required), "Unpinned review inputs")
            lesson = root / "lessons" / record["slug"]
            for package in lesson.glob("distribution-v*"):
                misplaced = [p.name for p in package.rglob("*")
                             if p.is_file() and p.suffix.lower() in
                             {".mp4", ".mov", ".zip", ".wav", ".flac", ".ass", ".png", ".srt", ".vtt"}]
                require(not misplaced, f"Misplaced outputs in {package}: {misplaced[:3]}. "
                        f"Use the series staging and delivery paths returned by brief.")
            verify(root, record["inputs"])
            paths.extend(root / name for name in record["inputs"])
    inputs = {str(p.relative_to(root).as_posix()): digest(p) for p in paths}
    inputs.update({str((folder / "handoff.json").relative_to(root).as_posix()): digest(folder / "handoff.json")})
    token = hashlib.sha256((digest(Path(__file__)) + json.dumps(inputs, sort_keys=True)).encode()).hexdigest()
    return folder, dict(project=project, pipeline=manifest["version"], context_id=token,
                        episodes=state["episodes"], inputs=inputs,
                        active=[k for k, v in state["episodes"].items() if v["status"] == "active"],
                        author_review="NOT_CHECKED", release="NOT_AUTHORIZED")


def run(folder, *args):
    subprocess.run([sys.executable, "-B", "-X", "utf8", str(folder / "pipeline.py"), *args],
                   cwd=WORKSPACE, check=True)


def validate_reply(plan, reply):
    require(isinstance(plan, dict) and plan and isinstance(reply, dict)
            and plan.keys() == reply.keys(), "Missing or unexpected shot IDs")
    for key, expected in plan.items():
        got = reply[key]
        require(isinstance(got, dict) and isinstance(expected, dict)
                and got.get("template") == expected["template"], f"{key}: template")
        if expected["template"] == "ledger_split":
            require(expected.get("whole") and expected.get("parts"),
                    f"{key}: director must provide whole and ordered parts")
            require(got.get("whole") == expected["whole"] and got.get("parts") == expected["parts"],
                    f"{key}: changed ledger amount, unit, label, order or payment status")
        for field, value in expected.items():
            if field == "cast":
                # Roles and expressions are mandatory. An action can be left open.
                cast = got.get("cast", [])
                require(len(value) == len(cast) and all(
                    all(actor.get(k) == v for k, v in spec.items())
                    for spec, actor in zip(value, cast)), f"{key}: changed cast")
            else:
                require(got.get(field) == value, f"{key}: changed locked field {field}")


def prepare_shots(folder, plan, reply, dest):
    expected, actual = read(plan), read(reply)
    validate_reply(expected, actual)
    # Validate exactly the objects read above, even if the originals are edited during validation.
    with tempfile.TemporaryDirectory() as tmp:
        paths = [Path(tmp) / name for name in ("plan.json", "reply.json")]
        for path, data in zip(paths, (expected, actual)):
            path.write_text(json.dumps(data, ensure_ascii=False), "utf8")
        run(folder, "shots", *paths, dest.resolve())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project")
    sub = parser.add_subparsers(required=True, dest="command")
    sub.add_parser("status")
    sub.add_parser("brief")
    sub.add_parser("check")
    for action, names in [("shots", ("plan", "reply", "dest")), ("review", ("master", "draft"))]:
        command = sub.add_parser(action)
        command.add_argument("episode")
        command.add_argument("--context-id", required=True)
        for name in names:
            command.add_argument(name, type=Path)
    args = parser.parse_args()
    folder, info = context(content_root(WORKSPACE), args.project)
    if args.command == "status":
        print(json.dumps(info, ensure_ascii=False, indent=2))
    elif args.command == "brief":
        print((folder / "HANDOFF.md").read_text("utf-8-sig"))
        print("\n## Live context\n")
        public = {k: v for k, v in info.items() if k not in ("inputs", "episodes")}
        public["episodes"] = {k: {field: row[field] for field in ("status", "stage", "next")}
                              for k, row in info["episodes"].items()}
        for episode in info["active"]:
            slug = info["episodes"][episode]["slug"]
            prefix = args.project + "/" if all((content_root(WORKSPACE)/area/args.project).is_dir()
                                                for area in ("build", "deliver")) else ""
            public["episodes"][episode]["paths"] = dict(
                source=f"lessons/{slug}/", staging=f"build/{prefix}{slug}/", delivery=f"deliver/{prefix}{slug}/")
        print(json.dumps(public, ensure_ascii=False, indent=2))
    elif args.command == "check":
        run(folder, "check")
        print("Tooling OK. No episode has been approved.")
    else:
        require(args.episode in info["active"], "Episode inactive or frozen")
        require(args.context_id == info["context_id"], "Stale context. Read brief again.")
        entry = info["episodes"][args.episode]
        require(args.command == entry["stage"], "Action does not match current stage")
        if args.command == "shots":
            require(digest(args.plan) == entry["inputs"][entry["plan"]], "Unpinned director plan")
            prepare_shots(folder, args.plan, args.reply, args.dest)
        else:
            require(args.master.resolve() == (content_root(WORKSPACE) / entry["master"]).resolve(),
                    "Wrong review folder")
            run(folder, "review", args.master.resolve(), args.draft.resolve())
            print("Audio checklist and description only. Final video NOT_CHECKED.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, AttributeError, OSError, yaml.YAMLError,
            subprocess.CalledProcessError) as exc:
        sys.exit(f"BLOCKED: {exc}")
