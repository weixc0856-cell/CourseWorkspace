"""Read-only discovery across registered assets, authored scenes and generators."""
import argparse
import json
import os
import sys
from pathlib import Path

WORK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WORK / "CourseControl/src"))
from course_control.platform.workspace_layout import content_root


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def library_file(bank, file):
    path = (bank / file).resolve()
    if path.parent != bank or not path.is_file():
        raise ValueError(f"Missing or external library file: {file}")
    return path


def check_blender(root):
    """Reconcile the index, per-volume manifests and reuse registrations."""
    bank = (root / "asset-library/Blender-Hardware").resolve()
    index = read(bank / "asset.json")
    names = []
    volumes = index["volumes"]
    if not volumes:
        raise ValueError("Empty Blender library")
    for blend, manifest in volumes.items():
        library_file(bank, blend)
        entries = read(library_file(bank, manifest))
        if not isinstance(entries, list) or not entries:
            raise ValueError(f"Empty or malformed manifest: {manifest}")
        for item in entries:
            name = item["name"] if isinstance(item, dict) else item
            if not isinstance(name, str) or not name.strip():
                raise ValueError(f"Invalid collection name: {manifest}")
            names.append(name)
    expected = index["collections"]
    if len(set(names)) != len(names) or len(set(expected)) != len(expected):
        raise ValueError("Duplicate Blender collection")
    diff = set(names) ^ set(expected)
    if diff:
        raise ValueError(f"Collection index mismatch: {sorted(diff)}")
    registered = read(root / "asset-library/reuse.json")
    linked = set()
    for item in index["assets"]:
        hits = [r for r in registered if r["id"] == item["id"]]
        if len(hits) != 1 or hits[0]["paths"] != item["paths"]:
            raise ValueError(f"Missing or inconsistent reuse entry: {item['id']}")
        linked.update((root / path).resolve() for path in item["paths"])
    if linked != {bank / file for file in volumes}:
        raise ValueError("Volume registration mismatch")
    return len(volumes), len(names)


def inventory(root, work):
    base = root / "assets/3d"
    rows = []
    seen = set()
    for item in read(base / "library.json")["assets"] + read(root / "asset-library/catalog.json"):
        path = (base / item["path"]).resolve()
        if path not in seen:
            rows.append((item["id"], path, "目录", str(item.get("tags", []))))
            seen.add(path)
    for item in read(root / "asset-library/reuse.json"):
        for rel in item["paths"]:
            path = ((work / rel[5:]) if rel.startswith("repo:") else root / rel).resolve()
            rows.append((item["id"], path, "复用", item["note"] + " " + item["episodes"]))
            seen.add(path)
    def fail(error):
        raise error
    for start in (root / "asset-library", root / "projects", root / "build",
                  root / "assets", work / "BlenderStudio", work / "ModelingStudio/workspace"):
        for folder, dirs, files in os.walk(start, onerror=fail):
            dirs[:] = sorted(d for d in dirs if d not in {"node_modules", ".venv", ".git", "__pycache__"}
                             and not (Path(folder) / d).is_symlink())
            for name in sorted(files):
                path = Path(folder) / name
                if path.suffix.lower() not in {".blend", ".glb", ".gltf", ".fbx"} and not (
                    name.startswith("build_") and name.endswith(".py") and "BlenderStudio" in path.parts
                ):
                    continue
                if path.resolve() not in seen:
                    rows.append((name, path, "待归类", "仅发现文件，未验收"))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", nargs="?", default="")
    parser.add_argument("--pending", action="store_true")
    parser.add_argument("--check-blender", action="store_true",
                        help="check Blender manifests and reuse entries without opening scenes")
    args = parser.parse_args()
    if args.check_blender:
        try:
            volumes, collections = check_blender(content_root(WORK))
        except (OSError, KeyError, ValueError, TypeError) as exc:
            print(f"Blender index: {exc}", file=sys.stderr)
            return 1
        print(f"Blender index: {volumes} volumes, {collections} collections")
        return 0
    rows = inventory(content_root(WORK), WORK)
    missing = {p for _, p, _, _ in rows if not p.exists()}
    print("按入口计数（含版本与复用引用）", {k: sum(r[2] == k for r in rows)
          for k in ("目录", "复用", "待归类")}, "缺失", len(missing))
    matches = 0
    for key, path, kind, note in rows:
        if args.pending and kind != "待归类":
            continue
        if not args.query and not args.pending and kind == "目录":
            continue
        if args.query.casefold() in f"{key} {path} {note}".casefold():
            print(f"[{kind}] {key} {path} {note}")
            matches += 1
    for path in sorted(missing):
        print("缺失", path, file=sys.stderr)
    if not matches:
        print("未命中，请核对别名、历史脚本及未扫描目录。")
    return int(bool(missing))


if __name__ == "__main__":
    sys.exit(main())
