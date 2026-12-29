"""Build a local candidate catalogue. Never import or execute vendor demos."""
import base64
import hashlib
import json
from pathlib import Path
import re
import tempfile

import vendor

SPEC = vendor.REG["explainer-video"]
PREVIEW = "inflation-basket-shrink"
DIGEST = "84b67f5dfbdc7b41e0098601ab85d57a8466da81c466ed161d172caad7c74572"


def catalogue(root):
    items = {}
    for file in sorted(root.glob("styles/*/style.json")):
        if not file.resolve().is_relative_to(root.resolve()):
            raise ValueError("Unexpected path")
        raw = json.loads(file.read_text("utf8"))
        key = raw["id"]
        if key != file.parent.name or key in items:
            raise ValueError(f"Invalid style ID: {key}")
        colors = raw["palette"]
        if not all(re.fullmatch(r"#[0-9a-fA-F]{6}", c) for c in colors):
            raise ValueError(f"Invalid palette: {key}")
        items[key] = {k: raw[k] for k in (
            "id", "titleZh", "titleEn", "stationTitleZh", "taglineZh", "taglineEn",
            "bestForZh", "bestForEn", "palette", "duration", "supports", "tech")}
        items[key].update(status="候选", preview=False, rights="待复核", editable="未验证",
                          source=file.relative_to(root).as_posix())
    if len(items) != 133:
        raise ValueError(f"Expected 133 pinned styles, found {len(items)}")
    return list(items.values())


def preview(runtime):
    for path in sorted(runtime.glob(f"preview-{PREVIEW}-*/check.mp4")):
        if (path.resolve().is_relative_to(runtime.resolve()) and path.is_file()
                and path.stat().st_size < 10_000_000):
            data = path.read_bytes()
            if hashlib.sha256(data).hexdigest() == DIGEST:
                return base64.b64encode(data).decode("ascii")
    return ""


def build():
    runtime = vendor.ROOT.parent
    root = vendor.ROOT / "explainer-video"
    vendor.verify(root, SPEC)
    items = catalogue(root)
    clip = preview(runtime)
    for item in items:
        item["preview"] = bool(clip and item["id"] == PREVIEW)
    manifest = dict(repo=SPEC["repo"], commit=SPEC["commit"], license=SPEC["license"],
                    previewSha256=DIGEST if clip else None, items=items)
    payload = json.dumps(manifest, ensure_ascii=False).replace("<", r"\u003c")
    template = (vendor.HERE / "style_center.html").read_text("utf8")
    html = template.replace("__CLIP__", clip).replace("__MANIFEST__", payload)
    out = runtime / "integration-checks/style-center"
    if not out.resolve().is_relative_to(runtime.resolve()):
        raise ValueError("Redirected output")
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        file = Path(tmp) / "index.html"
        file.write_text(html, encoding="utf8")
        file.replace(out / "index.html")
    print(out / "index.html", len(items), "candidates,", int(bool(clip)), "preview")


if __name__ == "__main__":
    build()
