"""Compare isolated layer ink and decoded video at shot boundaries and reveals."""
import hashlib
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageChops, ImageStat

from course_control.voice.subtitle_bands import DEFAULT_BANDS, final_bands


def samples(shots):
    result = {}
    start = 0
    seen = set()
    for shot in shots:
        count = shot["frames"]
        if count < 3 or shot["start"] != start or shot["id"] in seen:
            raise ValueError("invalid shot duration, continuity or id")
        seen.add(shot["id"])
        offsets = {0, count // 2, count - 1, *shot.get("events", [])}
        for part in shot.get("captions", []):
            offsets.add(part["offset"])
        for index in offsets:
            if not 0 <= index < count:
                raise ValueError("event outside shot")
            current = shot["id"]
            for part in shot.get("captions", []):
                if part["offset"] <= index:
                    current = part["layer"]
            result[start + index] = dict(shot, layer=current)
        start += count
    if not result:
        raise ValueError("no shots to sample")
    return dict(sorted(result.items()))


def ink(image, background):
    diff = ImageChops.difference(image, Image.new("RGB", image.size, background))
    r, g, b = diff.split()
    return ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda v: 255 if v > 18 else 0)


def inspect(body, overlays, actual, bands):
    if any(img.size != tuple(bands["canvas"]) for img in [body, *overlays.values(), actual]):
        raise ValueError("layer resolution mismatch")
    expected = body.convert("RGB")
    masks = {"body": ink(expected, bands["background"])}
    for key in ("footer", "en", "zh"):
        layer = overlays[key]
        masks[key] = layer.getchannel("A").point(lambda v: 255 if v > 10 else 0)
        expected.paste(layer, mask=layer.getchannel("A"))
    errors, warnings = [], []
    for name, mask in masks.items():
        box = mask.getbbox()
        if not box:
            errors.append(f"{name} empty")
            continue
        top, bottom = bands["areas"][name]
        if box[1] < top or box[3] > bottom:
            errors.append(f"{name} pixels {box[1]}..{box[3]} outside [{top},{bottom})")
        elif name != "body" and min(box[1]-top, bottom-box[3]) < 2:
            warnings.append(f"{name} at band edge")
        for other in masks:
            if name < other and ImageChops.multiply(mask, masks[other]).getbbox():
                errors.append(f"{name} overlaps {other}")
    diff = ImageChops.difference(expected, actual.convert("RGB")).convert("L")
    for key, mask in masks.items():
        if mask.getbbox() and ImageStat.Stat(diff, mask).mean[0] > 26:
            errors.append(f"decoded {key} differs from expected pixels")
    # Catch an extra burned line even if the intended text was also rendered.
    bottom = bands["areas"]["body"][1]
    extra = diff.crop((0, bottom, body.width, body.height)).histogram()
    if sum(extra[90:]) > 150:
        errors.append("unexpected ink in finished lower band")
    return ("FAIL", errors) if errors else ("WARN", warnings) if warnings else ("PASS", [])


def selection(indices):
    # FFmpeg's expression parser has a recursion limit. A linear sum starts
    # failing around 100 frames, so build a shallow tree of small sums.
    terms = [f"eq(n\\,{n})" for n in indices]
    while len(terms) > 1:
        terms = ["(" + "+".join(terms[i:i+8]) + ")" for i in range(0, len(terms), 8)]
    return terms[0]


def audit(workspace: Path, root: Path, video: Path):
    out = root / "quality"
    out.mkdir(exist_ok=True, parents=True)
    rows = []
    report = {"status": "INCOMPLETE", "samples": rows, "video": video.name}
    current = {"shot": "timeline", "frame": 0, "seconds": 0}
    try:
        timeline = json.loads((root / "frame-plan.json").read_text(encoding="utf8"))
        bands = final_bands(workspace / DEFAULT_BANDS, timeline.get("theme"))
        plan = samples(timeline["shots"])
        fps = timeline["fps"]
        report["required"] = len(plan)
        with video.open("rb") as file:
            report["sha256"] = hashlib.file_digest(file, "sha256").hexdigest()
        meta = json.loads(subprocess.check_output([
            "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
            "stream=nb_frames,width,height,r_frame_rate", "-of", "json", str(video)
        ]))["streams"][0]
        num, den = map(int, meta["r_frame_rate"].split("/"))
        w, h = bands["canvas"]
        if (num != fps * den or int(meta["nb_frames"]) != max(plan)+1
                or (meta["width"], meta["height"]) != (w, h)):
            raise ValueError("video and frame plan disagree")
        expr = selection(plan)
        cmd = ["ffmpeg", "-v", "error", "-xerror", "-i", str(video), "-vf", "select="+expr,
               "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        with subprocess.Popen(cmd, stdout=subprocess.PIPE) as process:
            try:
                for n, shot in plan.items():
                    current = {"shot": shot["id"], "frame": n, "seconds": round(n/fps, 3)}
                    raw = process.stdout.read(w*h*3)
                    if len(raw) != w*h*3:
                        raise ValueError("missing decoded frame")
                    frame = Image.frombytes("RGB", (w,h), raw)
                    layers = {}
                    for key in ("footer", "en", "zh"):
                        with Image.open(root / "layers" / f"{shot['layer']}-{key}.png") as layer:
                            layers[key] = layer.convert("RGBA")
                    with Image.open(root / "frames" / f"{n}.png") as body:
                        status, details = inspect(body, layers, frame, bands)
                    folder = out / ("failures" if status == "FAIL" else "sampled-frames")
                    folder.mkdir(exist_ok=True)
                    dest = folder / f"{shot['id']}-{n}.jpg"
                    frame.save(dest, quality=91)
                    rows.append(dict(current, status=status, issues=details, image=dest.relative_to(out).as_posix()))
            finally:
                if len(rows) < len(plan):
                    process.kill()
        if process.returncode or len(rows) != len(plan):
            raise ValueError("incomplete extraction")
        report["status"] = next((s for s in ("FAIL","WARN") if any(r["status"] == s for r in rows)), "PASS")
        report["detail"] = f"{len(rows)} frames checked, {sum(r['status'] != 'PASS' for r in rows)} flagged"
    except (OSError, ValueError, KeyError, TypeError, IndexError, subprocess.SubprocessError) as exc:
        report["detail"] = str(exc)
        rows.append(dict(current, status="INCOMPLETE", issues=[str(exc)]))
    (out/"frame-collision.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf8")
    lines = [f"# Frame audit · {report['status']}", "", report["detail"], ""]
    for r in rows:
        lines.append(f"- {r['status']} / {r['shot']} / {r['seconds']:.3f}s / frame {r['frame']}  " + ", ".join(r["issues"]))
    (out/"frame-collision.md").write_text("\n".join(lines)+"\n", encoding="utf8")
    return report
