"""Standard publish bundle for a lesson delivery.

``deliver/<slug>/`` already holds the finished video and subtitles.  Uploading
it still required a human to read ``发布文案.md`` and retype title, tags and
description into two platforms.  This module turns that delivery into a
self-describing package:

    deliver/<slug>/publish_bundle/
    ├── final_youtube.mp4 / final_bilibili.mp4   platform masters (link or copy)
    ├── cover_youtube.jpg / cover_bilibili.jpg   16:9 JPEG, < 1.8 MB
    ├── meta_youtube.json / meta_bilibili.json   upload contracts
    ├── subtitles_youtube.en.srt                 external CC, English
    ├── subtitles_youtube.zh-Hans.srt            external CC, Simplified Chinese
    ├── subtitles_bilibili.srt                   external CC, bilingual
    ├── short_vertical.mp4                       authored short, or not_applicable
    ├── pinned_comment.txt                       first-comment prompt (EN + ZH)
    ├── dynamic_post.txt                         Bilibili dynamic / community post
    └── manifest.json                            hashes, probe, upload_status

Rules this module keeps:

* It never re-encodes the video, never rewrites the author's copy, and never
  invents a claim.  Copy comes from ``发布文案.md``; anything the bundle has to
  derive (a pinned comment from the first question in the description) is
  recorded as ``derived`` in the manifest so nobody mistakes it for authored.
* A 9:16 short is never cut out of the long episode: shorts are authored
  separately (CLAUDE.md red line 11).  The bundle only packages a short the
  author already produced, and says ``not_applicable`` with the reason when
  there is none.
* Platform limits are enforced, not assumed: title/tag/description budgets and
  cover size either pass or land in ``problems`` and the verdict is
  ``incomplete``.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

from course_control.platform.utils import probe_media

BUNDLE_DIRNAME = "publish_bundle"
SCHEMA_VERSION = 1

YT_MAX_TITLE = 100
YT_MAX_DESCRIPTION = 5000
YT_MAX_TAGS_CHARS = 500
YT_DEFAULT_CATEGORY_ID = "27"  # Education
YT_MIN_CHAPTER_SECONDS = 10

BILI_MAX_TITLE = 80
BILI_MAX_DESCRIPTION = 2000
BILI_MAX_TAGS = 10
BILI_MAX_TAG_CHARS = 20

COVER_MAX_BYTES = int(1.8 * 1024 * 1024)
COVER_SIZE = (1920, 1080)
COVER_MIN_SIDE = 720

SHORT_MIN_SECONDS = 30.0
SHORT_MAX_SECONDS = 90.0
SHORT_ASPECT_TOLERANCE = 0.02

# Bilibili partition ids.  Only the entries that can be stated are mapped;
# anything else keeps ``tid: null`` and a warning rather than a guess that gets
# refused at upload time.  Extend in config/publish-targets.yaml.
BILI_PARTITION_IDS = {
    "知识": "36",
    "知识 · 科学科普": "201",
    "知识·科学科普": "201",
    "科学科普": "201",
}

DEFAULT_BILI_PARTITION = "知识 · 科学科普"

PLATFORM_VIDEO = {
    "youtube": "final_youtube.mp4",
    "bilibili": "final_bilibili.mp4",
}
PLATFORM_COVER = {
    "youtube": "cover_youtube.jpg",
    "bilibili": "cover_bilibili.jpg",
}
PLATFORM_META = {
    "youtube": "meta_youtube.json",
    "bilibili": "meta_bilibili.json",
}

# Split on sentence-ending punctuation without breaking decimals like "36.1 m/s"
# or abbreviations like "ch. 2." (require end-of-string or whitespace after ASCII '.!?').
SENTENCE = re.compile(r"(?:[^.!?。！？]|(?<=\d)\.(?=\d)|(?<=[A-Za-z])\.(?=[A-Za-z]))+(?:[.!?](?=\s|$)|[。！？])?")


class PublishBundleError(RuntimeError):
    pass


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _write_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# Copy parsing
# ---------------------------------------------------------------------------


def _strip_fence(block: str) -> str:
    text = block.strip()
    match = re.match(r"^```[a-zA-Z0-9_-]*\s*\n([\s\S]*?)\n```$", text)
    return match.group(1).strip() if match else text


def _section(text: str, pattern: str) -> str:
    match = re.search(
        rf"^{pattern}[^\n]*\n([\s\S]*?)(?=^##\s+|\Z)",
        text,
        flags=re.MULTILINE | re.IGNORECASE,
    )
    return match.group(1) if match else ""


def _subsection(block: str, names: list[str]) -> str:
    joined = "|".join(re.escape(name) for name in names)
    match = re.search(
        rf"^###\s+(?:{joined})\s*\n([\s\S]*?)(?=^###\s+|\Z)",
        block,
        flags=re.MULTILINE | re.IGNORECASE,
    )
    return match.group(1).strip() if match else ""


def _split_tags(raw: str) -> list[str]:
    return [item.strip().lstrip("#") for item in re.split(r"[,，、\n]+", raw) if item.strip()]


def _parse_bilingual(block: str) -> dict[str, str]:
    """``EN: …`` / ``ZH: …`` lines, or one plain block under ``en``/``zh``."""
    lines = block.strip().splitlines()
    tagged: dict[str, list[str]] = {}
    current: str | None = None
    for line in lines:
        match = re.match(r"^\s*(EN|ZH|英|中)\s*[:：]\s*(.*)$", line, flags=re.IGNORECASE)
        if match:
            current = "en" if match.group(1).upper() in {"EN", "英"} else "zh"
            tagged.setdefault(current, []).append(match.group(2).strip())
        elif current is not None and line.strip():
            tagged[current].append(line.strip())
    return {key: "\n".join(value).strip() for key, value in tagged.items() if value}


def parse_publish_copy(path: Path) -> dict:
    """Parse ``发布文案.md`` into per-platform fields.

    Recognised optional sections (all backwards compatible with the copy the
    episodes already ship):

        ### 置顶评论 / ### Pinned Comment   ``EN: …`` / ``ZH: …``
        ### 动态 / ### Dynamic              Bilibili fan dynamic
        ### 合集 / ### Collection           Bilibili collection name
        ### 播放列表 / ### Playlist          YouTube playlist name
        ### 合成内容声明 / ### Synthetic Media   ``no`` / ``yes``
    """
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        raise PublishBundleError(f"publish copy is empty: {path}")

    yt_block = _section(text, r"##\s+(?:\d+\.\s*)?(?:YouTube|油管)\b")
    bili_block = _section(text, r"##\s+(?:\d+\.\s*)?(?:哔哩哔哩|Bilibili|B站)")

    youtube = {
        "title": _strip_fence(_subsection(yt_block, ["Title", "标题"])),
        "description": _strip_fence(_subsection(yt_block, ["Description", "简介", "描述"])),
        "tags": _split_tags(_strip_fence(_subsection(yt_block, ["Tags", "标签"]))),
        "pinned_comment": _parse_bilingual(
            _subsection(yt_block, ["Pinned Comment", "置顶评论", "首评"])
        ),
        "playlist_name": _strip_fence(_subsection(yt_block, ["Playlist", "播放列表"])),
        "synthetic": _strip_fence(
            _subsection(yt_block, ["Synthetic Media", "合成内容声明"])
        ).lower(),
    }
    bilibili = {
        "title": _strip_fence(_subsection(bili_block, ["标题", "Title"])),
        "description": _strip_fence(_subsection(bili_block, ["简介", "Description", "描述"])),
        "tags": _split_tags(_strip_fence(_subsection(bili_block, ["标签", "Tags"]))),
        "pinned_comment": _parse_bilingual(
            _subsection(bili_block, ["置顶评论", "首评", "Pinned Comment"])
        ),
        "dynamic": _strip_fence(_subsection(bili_block, ["动态", "Dynamic"])),
        "collection": _strip_fence(_subsection(bili_block, ["合集", "Collection"])),
        "partition": _strip_fence(_subsection(bili_block, ["分区", "Partition"]))
        or DEFAULT_BILI_PARTITION,
        "synthetic": _strip_fence(
            _subsection(bili_block, ["合成内容声明", "Synthetic Media"])
        ).lower(),
    }
    return {"youtube": youtube, "bilibili": bilibili}


def parse_chapters(description: str) -> list[dict]:
    """Pull ``MM:SS Title`` rows out of a description, in order."""
    chapters: list[dict] = []
    for line in description.splitlines():
        match = re.match(r"^\s*(\d{1,2}):(\d{2})(?::(\d{2}))?\s+(\S.*)$", line)
        if not match:
            continue
        first, second, third, title = match.groups()
        seconds = (
            int(first) * 3600 + int(second) * 60 + int(third)
            if third is not None
            else int(first) * 60 + int(second)
        )
        chapters.append({"start_s": seconds, "title": title.strip()})
    return chapters


# ---------------------------------------------------------------------------
# Source discovery
# ---------------------------------------------------------------------------


def _is_inside_bundle(path: Path, deliver_dir: Path) -> bool:
    try:
        path.relative_to(deliver_dir / BUNDLE_DIRNAME)
        return True
    except ValueError:
        return False


def _first_file(candidates: list[Path]) -> Path | None:
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def find_videos(deliver_dir: Path, slug: str) -> dict[str, Path | None]:
    """Burned-in subtitles for Bilibili, clean master for YouTube + external CC."""
    burned = _first_file(
        [
            deliver_dir / f"{slug}.mp4",
            deliver_dir / f"{slug}-subtitled.mp4",
            deliver_dir / f"{slug}-final.mp4",
            deliver_dir / "final" / "master.mp4",
        ]
    )
    clean = _first_file(
        [
            deliver_dir / f"{slug}-clean.mp4",
            deliver_dir / f"{slug}.mp4",
            deliver_dir / "final" / "master.mp4",
        ]
    )
    return {"bilibili": burned, "youtube": clean}


def find_cover(deliver_dir: Path, slug: str) -> Path | None:
    explicit = _first_file(
        [
            deliver_dir / "cover.png",
            deliver_dir / "cover.jpg",
            deliver_dir / "cover.jpeg",
            deliver_dir / f"{slug}-cover.png",
            deliver_dir / f"{slug}-cover.jpg",
            deliver_dir / "thumbnail.png",
            deliver_dir / "thumbnail.jpg",
        ]
    )
    if explicit is not None:
        return explicit
    images = [
        item
        for item in deliver_dir.iterdir()
        if item.is_file()
        and item.suffix.lower() in {".png", ".jpg", ".jpeg"}
        and not _is_inside_bundle(item, deliver_dir)
    ]
    if not images:
        return None
    images.sort(key=lambda item: item.stat().st_mtime, reverse=True)
    return images[0]


def find_subtitles(deliver_dir: Path, slug: str) -> dict[str, Path | None]:
    return {
        "en": _first_file([deliver_dir / f"{slug}.en.srt"]),
        "zh": _first_file(
            [deliver_dir / f"{slug}.zh.srt", deliver_dir / f"{slug}.zh-Hans.srt"]
        ),
        "bilingual": _first_file(
            [deliver_dir / f"{slug}.bilingual.srt", deliver_dir / "subtitles.srt"]
        ),
    }


def find_short(deliver_dir: Path, slug: str, override: Path | None = None) -> Path | None:
    if override is not None:
        return override.resolve() if override.is_file() else None
    return _first_file(
        [
            deliver_dir / "short_vertical.mp4",
            deliver_dir / f"{slug}-short.mp4",
            deliver_dir / "short" / "short_vertical.mp4",
            deliver_dir / "shorts" / "short_vertical.mp4",
        ]
    )


# ---------------------------------------------------------------------------
# File materialisation
# ---------------------------------------------------------------------------


def _is_link(path: Path) -> bool:
    if path.is_symlink():
        return True
    checker = getattr(path, "is_junction", None)
    if callable(checker):
        try:
            return bool(checker())
        except OSError:
            return False
    return False


def _materialize(source: Path, target: Path) -> str:
    """Hardlink when possible (same volume, no extra copy), else copy."""
    if _is_link(source):
        raise PublishBundleError(f"refusing to package a link: {source}")
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        target.unlink()
    try:
        os.link(source, target)
        return "hardlink"
    except OSError:
        shutil.copy2(source, target)
        return "copy"


def _write_cover(source: Path, target: Path) -> dict:
    """16:9 JPEG under the platform size cap; pads, never crops the artwork."""
    from PIL import Image

    detail: dict = {"source": source.name, "fit": "none", "warnings": []}
    with Image.open(source) as opened:
        image = opened.convert("RGB")
        if image.width < COVER_MIN_SIDE or image.height < COVER_MIN_SIDE:
            detail["warnings"].append(
                f"cover source is smaller than {COVER_MIN_SIDE}px on a side"
            )
        source_ratio = image.width / image.height
        target_ratio = COVER_SIZE[0] / COVER_SIZE[1]
        if abs(source_ratio - target_ratio) / target_ratio > 0.01:
            detail["fit"] = "pad"
            detail["warnings"].append(
                f"cover aspect {source_ratio:.3f} is not 16:9; padded, not cropped"
            )
            width = COVER_SIZE[0]
            height = max(1, round(width / source_ratio))
            if height > COVER_SIZE[1]:
                height = COVER_SIZE[1]
                width = max(1, round(height * source_ratio))
            resized = image.resize((width, height), Image.LANCZOS)
            corners = [
                image.getpixel((0, 0)),
                image.getpixel((image.width - 1, 0)),
                image.getpixel((0, image.height - 1)),
                image.getpixel((image.width - 1, image.height - 1)),
            ]
            fill = tuple(sum(channel) // len(corners) for channel in zip(*corners))
            canvas = Image.new("RGB", COVER_SIZE, fill)
            canvas.paste(
                resized, ((COVER_SIZE[0] - width) // 2, (COVER_SIZE[1] - height) // 2)
            )
            image = canvas
        elif image.size != COVER_SIZE:
            image = image.resize(COVER_SIZE, Image.LANCZOS)

        for quality in (92, 88, 84, 80, 74, 68):
            image.save(target, "JPEG", quality=quality, optimize=True, progressive=True)
            detail["quality"] = quality
            if target.stat().st_size <= COVER_MAX_BYTES:
                break
        detail["width"], detail["height"] = image.size
    return detail


# ---------------------------------------------------------------------------
# Tag budgets
# ---------------------------------------------------------------------------


def youtube_tag_cost(tags: list[str]) -> int:
    """YouTube counts quotes around multi-word tags within the 500-char budget."""
    total = 0
    for index, tag in enumerate(tags):
        total += len(tag) + (2 if " " in tag else 0) + (1 if index else 0)
    return total


def _trim_youtube_tags(tags: list[str], warnings: list[str]) -> list[str]:
    kept: list[str] = []
    total = 0
    for tag in tags:
        cost = len(tag) + (2 if " " in tag else 0) + (1 if kept else 0)
        if total + cost > YT_MAX_TAGS_CHARS:
            warnings.append(
                f"YouTube tags exceed {YT_MAX_TAGS_CHARS} chars; dropped from '{tag}'"
            )
            break
        kept.append(tag)
        total += cost
    return kept


def _normalize_bili_tags(tags: list[str], warnings: list[str]) -> list[str]:
    kept: list[str] = []
    trimmed = False
    for tag in tags:
        clean = tag.strip()
        if not clean:
            continue
        if len(clean) > BILI_MAX_TAG_CHARS:
            warnings.append(
                f"Bilibili tag '{clean}' exceeds {BILI_MAX_TAG_CHARS} chars; dropped"
            )
            continue
        if clean in kept:
            continue
        if len(kept) >= BILI_MAX_TAGS:
            trimmed = True
            break
        kept.append(clean)
    if trimmed:
        warnings.append(f"Bilibili tags trimmed to {BILI_MAX_TAGS}")
    return kept


# ---------------------------------------------------------------------------
# Subtitles
# ---------------------------------------------------------------------------

SRT_TIME = re.compile(
    r"^(\d{1,2}):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*(\d{1,2}):(\d{2}):(\d{2})[,.](\d{3})"
)


def parse_srt(text: str) -> list[dict]:
    cues: list[dict] = []
    for block in re.split(r"\n\s*\n", text.replace("\r\n", "\n").strip()):
        lines = [line for line in block.splitlines() if line.strip()]
        if not lines:
            continue
        index = 0
        if lines[0].strip().isdigit():
            index = 1
        if index >= len(lines):
            continue
        match = SRT_TIME.match(lines[index].strip())
        if not match:
            continue
        parts = [int(value) for value in match.groups()]
        start = parts[0] * 3600 + parts[1] * 60 + parts[2] + parts[3] / 1000
        end = parts[4] * 3600 + parts[5] * 60 + parts[6] + parts[7] / 1000
        cues.append({"start_s": start, "end_s": end, "text": "\n".join(lines[index + 1 :])})
    return cues


def _check_srt(
    path: Path, duration: float | None, problems: list[str]
) -> dict:
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        problems.append(f"{path.name}: not UTF-8 decodable")
        return {"cues": 0}
    cues = parse_srt(text)
    if not cues:
        problems.append(f"{path.name}: no parseable subtitle cues")
        return {"cues": 0}
    previous_end = -1.0
    for cue in cues:
        if cue["end_s"] <= cue["start_s"]:
            problems.append(
                f"{path.name}: cue ends before it starts at {cue['start_s']:.3f}s"
            )
            break
        if cue["start_s"] + 0.5 < previous_end:
            problems.append(f"{path.name}: cues overlap at {cue['start_s']:.3f}s")
            break
        previous_end = cue["end_s"]
    if duration:
        last = cues[-1]["end_s"]
        if last > duration + 1.0:
            problems.append(
                f"{path.name}: last cue ends at {last:.1f}s, past the video ({duration:.1f}s)"
            )
    return {"cues": len(cues), "first_s": cues[0]["start_s"], "last_s": cues[-1]["end_s"]}


# ---------------------------------------------------------------------------
# Derived engagement copy
# ---------------------------------------------------------------------------


def _first_question(description: str) -> str:
    for sentence in SENTENCE.findall(description):
        clean = " ".join(sentence.split())
        if clean.endswith("?") or clean.endswith("？"):
            return clean
    return ""


def derive_pinned_comment(meta: dict, language: str) -> str:
    authored = meta.get("pinned_comment") or {}
    if authored.get(language):
        return authored[language]
    return _first_question(meta.get("description", "")) or meta.get("title", "")


def derive_dynamic(bili: dict, youtube: dict) -> str:
    if bili.get("dynamic"):
        return bili["dynamic"]
    question = _first_question(bili.get("description", "")) or _first_question(
        youtube.get("description", "")
    )
    title = bili.get("title") or youtube.get("title", "")
    lines = [title]
    if question:
        lines.append(question)
    lines.append("{{VIDEO_URL}}")
    return "\n".join(line for line in lines if line)


def _as_bool(value: str, default: bool = False) -> bool:
    text = (value or "").strip().lower()
    if text in {"yes", "true", "1", "是", "有", "y"}:
        return True
    if text in {"no", "false", "0", "否", "无", "n"}:
        return False
    return default


# ---------------------------------------------------------------------------
# Bundle build
# ---------------------------------------------------------------------------


def _render_publish_meta(
    slug: str,
    youtube: dict,
    bilibili: dict,
    problems: list[str],
    warnings: list[str],
) -> str:
    """Human-readable view of both contracts; the JSON files stay authoritative."""
    lines = [
        f"# Publish metadata — {slug}",
        "",
        f"Generated by `course-control publish-bundle` from `{youtube.get('copy_source') or 'n/a'}`.",
        "The JSON contracts are what the upload scripts read; this page is for reading.",
        "",
        "## YouTube",
        "",
        f"- title ({len(youtube.get('title', ''))}/100): {youtube.get('title', '')}",
        f"- category_id: {youtube.get('category_id')}",
        f"- tags ({youtube_tag_cost(youtube.get('tags') or [])}/500 chars): "
        + ", ".join(youtube.get("tags") or []),
        f"- playlist: {youtube.get('playlist_name') or '(none)'}",
        f"- made_for_kids: {youtube.get('made_for_kids')}",
        f"- contains_synthetic_media: {youtube.get('contains_synthetic_media')}",
        "",
        "```text",
        youtube.get("description", ""),
        "```",
        "",
        "## 哔哩哔哩",
        "",
        f"- 标题 ({len(bilibili.get('title', ''))}/80): {bilibili.get('title', '')}",
        f"- 分区: {bilibili.get('partition')} (tid {bilibili.get('tid')})",
        f"- 标签 ({len(bilibili.get('tags') or [])}/10): "
        + "、".join(bilibili.get("tags") or []),
        f"- 合集: {bilibili.get('collection') or '(none)'}",
        "",
        "```text",
        bilibili.get("desc", ""),
        "```",
        "",
        "### 动态",
        "",
        bilibili.get("dynamic", ""),
        "",
    ]
    if problems:
        lines.extend(["## 未通过项", ""] + [f"- {item}" for item in problems] + [""])
    if warnings:
        lines.extend(["## 提示", ""] + [f"- {item}" for item in warnings] + [""])
    return "\n".join(lines)


def load_target_config(
    workspace: Path | None, warnings: list[str] | None = None
) -> dict:
    """Optional ``config/publish-targets.yaml`` (local, untracked)."""
    if workspace is None:
        return {}
    path = Path(workspace) / "config" / "publish-targets.yaml"
    if not path.is_file():
        return {}
    try:
        import yaml

        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except Exception as exc:  # a broken local config must not block the bundle
        if warnings is not None:
            warnings.append(f"failed to parse {path.name}: {exc}")
        return {}
    if not isinstance(data, dict):
        if warnings is not None:
            warnings.append(f"{path.name} root must be a YAML mapping")
        return {}
    return data


def _series_key(deliver_dir: Path, workspace: Path | None) -> str:
    if workspace is None:
        return ""
    from course_control.platform.workspace_layout import lessons_root

    lesson_yaml = lessons_root(Path(workspace)) / deliver_dir.name / "lesson.yaml"
    if not lesson_yaml.is_file():
        return ""
    try:
        import yaml

        data = yaml.safe_load(lesson_yaml.read_text(encoding="utf-8")) or {}
    except Exception:
        return ""
    return str(data.get("course_id") or "")


def build_publish_bundle(
    deliver_dir: Path,
    *,
    workspace: Path | None = None,
    short: Path | None = None,
    generated_at: str | None = None,
) -> tuple[dict, Path]:
    """Build ``deliver/<slug>/publish_bundle/`` and return ``(manifest, root)``."""
    deliver_dir = Path(deliver_dir).resolve()
    if not deliver_dir.is_dir():
        raise PublishBundleError(f"deliver directory not found: {deliver_dir}")
    slug = deliver_dir.name
    bundle_root = deliver_dir / BUNDLE_DIRNAME
    bundle_root.mkdir(parents=True, exist_ok=True)

    problems: list[str] = []
    warnings: list[str] = []
    records: list[dict] = []

    config = load_target_config(workspace, warnings)
    yt_config = config.get("youtube") or {}
    bili_config = config.get("bilibili") or {}
    series = _series_key(deliver_dir, workspace)

    # Prune stale optional bundle outputs from earlier builds so removed
    # shorts or subtitle tracks do not linger next to a fresh manifest.
    for stale_name in (
        "short_vertical.mp4",
        "subtitles_youtube.en.srt",
        "subtitles_youtube.zh-Hans.srt",
        "subtitles_bilibili.srt",
        "cover_staging.jpg",
    ):
        stale = bundle_root / stale_name
        if stale.exists() or _is_link(stale):
            stale.unlink(missing_ok=True)

    copy_doc = deliver_dir / "发布文案.md"
    if copy_doc.is_file():
        copy = parse_publish_copy(copy_doc)
        copy_source = copy_doc.name
    else:
        copy = {"youtube": {}, "bilibili": {}}
        copy_source = ""
        problems.append(
            f"missing {copy_doc.name}: nothing to build platform metadata from"
        )
    youtube = dict(copy["youtube"])
    bilibili = dict(copy["bilibili"])

    if not youtube.get("title"):
        problems.append("YouTube title is empty")
    if not bilibili.get("title"):
        problems.append("Bilibili title is empty")

    # --- masters -----------------------------------------------------------
    videos = find_videos(deliver_dir, slug)
    if (
        videos.get("youtube") is not None
        and videos.get("bilibili") is not None
        and videos["youtube"] == videos["bilibili"]
        and not videos["youtube"].name.endswith("-clean.mp4")
    ):
        warnings.append(
            f"YouTube clean master ({slug}-clean.mp4) missing; fell back to "
            f"{videos['youtube'].name} (burned-in subtitles)"
        )
    media: dict = {}
    for platform in ("bilibili", "youtube"):
        source = videos.get(platform)
        target_name = PLATFORM_VIDEO[platform]
        if source is None:
            problems.append(f"{platform}: no source video in {deliver_dir.name}")
            continue
        target = bundle_root / target_name
        how = _materialize(source, target)
        probe = probe_media(target).as_dict()
        media[platform] = {
            "duration_s": probe.get("duration"),
            "width": probe.get("width"),
            "height": probe.get("height"),
            "fps": probe.get("fps"),
            "codec": probe.get("codec"),
            "audio": probe.get("has_audio"),
            "bitrate_kbps": (
                round(target.stat().st_size * 8 / probe["duration"] / 1000)
                if probe.get("duration")
                else None
            ),
        }
        records.append(
            {
                "path": target_name,
                "role": "video",
                "platform": platform,
                "source": source.name,
                "materialized": how,
            }
        )
        if not probe.get("has_audio"):
            problems.append(f"{target_name}: no audio stream")

    durations = [item["duration_s"] for item in media.values() if item.get("duration_s")]
    if len(durations) == 2 and abs(durations[0] - durations[1]) > 0.5:
        problems.append(
            f"platform masters differ in duration by {abs(durations[0] - durations[1]):.1f}s"
        )
    duration = durations[0] if durations else None

    # --- covers ------------------------------------------------------------
    cover_source = find_cover(deliver_dir, slug)
    if cover_source is None:
        problems.append(
            "no cover image in the delivery (cover.jpg/png or <slug>-cover.*)"
        )
    else:
        staging = bundle_root / "cover_staging.jpg"
        try:
            detail = _write_cover(cover_source, staging)
        except Exception as exc:  # Pillow refuses a corrupt image
            problems.append(f"cover conversion failed: {exc}")
            detail = None
        try:
            if detail is not None:
                warnings.extend(detail["warnings"])
                for platform, name in PLATFORM_COVER.items():
                    shutil.copy2(staging, bundle_root / name)
                    size = (bundle_root / name).stat().st_size
                    records.append(
                        {
                            "path": name,
                            "role": "cover",
                            "platform": platform,
                            "source": cover_source.name,
                            "fit": detail["fit"],
                            "width": detail["width"],
                            "height": detail["height"],
                            "jpeg_quality": detail.get("quality"),
                            "bytes": size,
                        }
                    )
                    if size > COVER_MAX_BYTES:
                        problems.append(f"{name} exceeds the cover size cap")
        finally:
            staging.unlink(missing_ok=True)

    # --- subtitles ---------------------------------------------------------
    subs = find_subtitles(deliver_dir, slug)
    subtitle_targets: dict[str, list[str]] = {"youtube": [], "bilibili": []}
    subtitle_plan = [
        ("youtube", subs["en"], "subtitles_youtube.en.srt"),
        ("youtube", subs["zh"], "subtitles_youtube.zh-Hans.srt"),
        ("bilibili", subs["bilingual"] or subs["zh"] or subs["en"], "subtitles_bilibili.srt"),
    ]
    for platform, source, name in subtitle_plan:
        if source is None:
            continue
        _materialize(source, bundle_root / name)
        subtitle_targets[platform].append(name)
        records.append(
            {
                "path": name,
                "role": "subtitle",
                "platform": platform,
                "source": source.name,
            }
        )
    if "subtitles_youtube.en.srt" not in subtitle_targets["youtube"]:
        warnings.append("no English .srt: YouTube gets no external CC track")
    if "subtitles_bilibili.srt" not in subtitle_targets["bilibili"]:
        warnings.append("no subtitle file: Bilibili gets no CC track")

    subtitle_detail: dict[str, dict] = {}
    for name in sorted({item for names in subtitle_targets.values() for item in names}):
        subtitle_detail[name] = _check_srt(bundle_root / name, duration, problems)

    # --- authored short ----------------------------------------------------
    if short is not None and not Path(short).is_file():
        problems.append(f"explicit --short file not found: {short}")
        short_source = None
        short_detail: dict = {
            "status": "invalid",
            "reason": f"explicit --short path does not exist: {short}",
        }
    else:
        short_source = find_short(deliver_dir, slug, short)
        if short_source is None:
            short_detail = {
                "status": "not_applicable",
                "reason": (
                    "shorts are authored separately (CLAUDE.md red line 11); the bundle "
                    "never cuts one out of the long episode"
                ),
            }
        else:
            short_target = bundle_root / "short_vertical.mp4"
            how = _materialize(short_source, short_target)
            short_probe = probe_media(short_target).as_dict()
            short_media = {
                "duration_s": short_probe.get("duration"),
                "width": short_probe.get("width"),
                "height": short_probe.get("height"),
                "audio": short_probe.get("has_audio"),
            }
            ratio = (short_probe.get("width") or 0) / (short_probe.get("height") or 1)
            short_status = "present"
            if abs(ratio - 9 / 16) / (9 / 16) > SHORT_ASPECT_TOLERANCE:
                problems.append(
                    "short_vertical.mp4 is not 9:16 "
                    f"({short_probe.get('width')}x{short_probe.get('height')})"
                )
                short_status = "invalid"
            if not (
                SHORT_MIN_SECONDS <= (short_probe.get("duration") or 0) <= SHORT_MAX_SECONDS
            ):
                problems.append(
                    "short_vertical.mp4 duration {:.1f}s is outside {:.0f}-{:.0f}s".format(
                        short_probe.get("duration") or 0, SHORT_MIN_SECONDS, SHORT_MAX_SECONDS
                    )
                )
                short_status = "invalid"
            if not short_probe.get("has_audio"):
                problems.append("short_vertical.mp4: no audio stream")
                short_status = "invalid"
            short_detail = {
                "status": short_status,
                "source": short_source.name,
                "materialized": how,
                "media": short_media,
            }
            records.append(
                {
                    "path": "short_vertical.mp4",
                    "role": "short",
                    "platform": "both",
                    "source": short_source.name,
                }
            )

    # --- platform metadata -------------------------------------------------
    yt_tags = _trim_youtube_tags(youtube.get("tags") or [], warnings)
    yt_description = youtube.get("description", "")
    chapters = parse_chapters(yt_description)
    if 0 < len(chapters) < 3:
        problems.append(
            f"YouTube chapters need at least 3 entries (found {len(chapters)})"
        )
    if chapters:
        if chapters[0]["start_s"] != 0:
            problems.append("YouTube chapters must start at 00:00")
        for previous, current in zip(chapters, chapters[1:]):
            if current["start_s"] - previous["start_s"] < YT_MIN_CHAPTER_SECONDS:
                problems.append(
                    f"YouTube chapters closer than {YT_MIN_CHAPTER_SECONDS}s at "
                    f"{current['start_s']}s"
                )
                break
        if duration and chapters[-1]["start_s"] >= duration:
            warnings.append(
                f"last YouTube chapter starts at {chapters[-1]['start_s']}s, "
                f"at or past video duration ({duration:.1f}s)"
            )

    category_id = str(yt_config.get("category_id") or YT_DEFAULT_CATEGORY_ID)
    playlist_cfg = (yt_config.get("playlists") or {}).get(series) or {}
    playlist_name = youtube.get("playlist_name") or playlist_cfg.get("name", "")
    playlist_id = playlist_cfg.get("id", "")

    bili_tags = _normalize_bili_tags(bilibili.get("tags") or [], warnings)
    partition = bilibili.get("partition") or DEFAULT_BILI_PARTITION
    partition_ids = {**BILI_PARTITION_IDS, **(bili_config.get("partitions") or {})}
    tid = partition_ids.get(partition)
    if tid is None:
        warnings.append(
            f"Bilibili partition '{partition}' has no tid mapping; add it to "
            "config/publish-targets.yaml"
        )
    collections = bili_config.get("collections") or {}
    collection = bilibili.get("collection") or collections.get(series, "")
    if not collection:
        warnings.append(
            "no Bilibili collection resolved; add '### 合集' to 发布文案.md or map "
            f"course_id '{series or '?'}' in config/publish-targets.yaml"
        )
    if not playlist_name:
        warnings.append(
            "no YouTube playlist resolved; add '### 播放列表' to 发布文案.md or map "
            f"course_id '{series or '?'}' in config/publish-targets.yaml"
        )

    dynamic = derive_dynamic(bilibili, youtube)
    merged_pinned = {
        **(youtube.get("pinned_comment") or {}),
        **(bilibili.get("pinned_comment") or {}),
    }
    pinned_en = (
        merged_pinned.get("en")
        or derive_pinned_comment(youtube, "en")
    )
    pinned_zh = (
        merged_pinned.get("zh")
        or derive_pinned_comment(bilibili, "zh")
    )
    pinned_origin = (
        "authored"
        if (merged_pinned.get("en") or merged_pinned.get("zh"))
        else "derived"
    )

    yt_captions = []
    if "subtitles_youtube.en.srt" in subtitle_targets["youtube"]:
        yt_captions.append(
            {"language": "en", "name": "English", "file": "subtitles_youtube.en.srt"}
        )
    if "subtitles_youtube.zh-Hans.srt" in subtitle_targets["youtube"]:
        yt_captions.append(
            {
                "language": "zh-Hans",
                "name": "中文（简体）",
                "file": "subtitles_youtube.zh-Hans.srt",
            }
        )

    meta_youtube = {
        "schema_version": SCHEMA_VERSION,
        "platform": "youtube",
        "lesson": slug,
        "title": youtube.get("title", ""),
        "description": yt_description,
        "tags": yt_tags,
        "category_id": category_id,
        "default_language": str(yt_config.get("default_language") or "en"),
        "default_audio_language": str(
            yt_config.get("default_audio_language") or "en"
        ),
        "made_for_kids": False,
        "contains_synthetic_media": _as_bool(youtube.get("synthetic", "")),
        "playlist_name": playlist_name,
        "playlist_id": playlist_id,
        "chapters": chapters,
        "video_file": PLATFORM_VIDEO["youtube"],
        "cover_file": PLATFORM_COVER["youtube"],
        "captions": yt_captions,
        "short_file": (
            "short_vertical.mp4" if short_detail["status"] == "present" else None
        ),
        "pinned_comment_file": "pinned_comment.txt",
        "dynamic_file": "dynamic_post.txt",
        "copy_source": copy_source,
    }

    meta_bilibili = {
        "schema_version": SCHEMA_VERSION,
        "platform": "bilibili",
        "lesson": slug,
        "title": bilibili.get("title", ""),
        "tid": tid,
        "partition": partition,
        "copyright": int(bili_config.get("copyright", 1)),
        "tags": bili_tags,
        "desc": bilibili.get("description", ""),
        "dynamic": dynamic,
        "collection": collection,
        "contains_synthetic_media": _as_bool(bilibili.get("synthetic", "")),
        "video_file": PLATFORM_VIDEO["bilibili"],
        "cover_file": PLATFORM_COVER["bilibili"],
        "subtitle_file": (
            "subtitles_bilibili.srt"
            if "subtitles_bilibili.srt" in subtitle_targets["bilibili"]
            else None
        ),
        "short_file": (
            "short_vertical.mp4" if short_detail["status"] == "present" else None
        ),
        "pinned_comment_file": "pinned_comment.txt",
        "copy_source": copy_source,
    }

    if len(meta_youtube["title"]) > YT_MAX_TITLE:
        problems.append(
            f"YouTube title is {len(meta_youtube['title'])} chars (max {YT_MAX_TITLE})"
        )
    if len(yt_description) > YT_MAX_DESCRIPTION:
        problems.append(
            f"YouTube description is {len(yt_description)} chars "
            f"(max {YT_MAX_DESCRIPTION})"
        )
    if len(meta_bilibili["title"]) > BILI_MAX_TITLE:
        problems.append(
            f"Bilibili title is {len(meta_bilibili['title'])} chars (max {BILI_MAX_TITLE})"
        )
    if len(meta_bilibili["desc"]) > BILI_MAX_DESCRIPTION:
        problems.append(
            f"Bilibili description is {len(meta_bilibili['desc'])} chars "
            f"(max {BILI_MAX_DESCRIPTION})"
        )

    for platform, meta in (("youtube", meta_youtube), ("bilibili", meta_bilibili)):
        path = bundle_root / PLATFORM_META[platform]
        _write_json(path, meta)
        records.append({"path": path.name, "role": "metadata", "platform": platform})

    (bundle_root / "pinned_comment.txt").write_text(
        f"EN: {pinned_en}\nZH: {pinned_zh}\n", encoding="utf-8"
    )
    records.append(
        {
            "path": "pinned_comment.txt",
            "role": "comment",
            "platform": "both",
            "origin": pinned_origin,
        }
    )

    (bundle_root / "dynamic_post.txt").write_text(
        "[BILIBILI]\n" + dynamic + "\n\n[YOUTUBE_COMMUNITY]\n" + dynamic + "\n",
        encoding="utf-8",
    )
    records.append(
        {
            "path": "dynamic_post.txt",
            "role": "post",
            "platform": "both",
            "origin": "authored" if bilibili.get("dynamic") else "derived",
            "placeholders": ["{{VIDEO_URL}}"] if "{{VIDEO_URL}}" in dynamic else [],
        }
    )

    (bundle_root / "publish_meta.md").write_text(
        _render_publish_meta(
            slug, meta_youtube, meta_bilibili, problems, warnings
        ),
        encoding="utf-8",
    )
    records.append(
        {"path": "publish_meta.md", "role": "metadata", "platform": "both"}
    )

    for record in records:
        target = bundle_root / record["path"]
        if not target.is_file():
            problems.append(f"bundled file missing: {record['path']}")
            continue
        record["bytes"] = target.stat().st_size
        record["sha256"] = _sha256(target)
        if not record["bytes"]:
            problems.append(f"bundled file is empty: {record['path']}")

    previous = _previous_upload_state(bundle_root / "manifest.json")
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "kind": "publish_bundle",
        "lesson": slug,
        "generated_at": generated_at or _now(),
        "verdict": "pass" if not problems else "incomplete",
        "problems": problems,
        "warnings": warnings,
        "source_dir": str(deliver_dir),
        "copy_source": copy_source,
        "files": records,
        "media": media,
        "duration_s": duration,
        "chapters": len(chapters),
        "subtitles": subtitle_detail,
        "short": short_detail,
        "upload_status": {
            "bilibili": previous.get("bilibili", "pending"),
            "youtube": previous.get("youtube", "pending"),
        },
        "uploads": previous.get("uploads", {}),
        "next": (
            f"python scripts/upload_youtube_draft.py --lesson {slug} --dry-run\n"
            f"python scripts/upload_bilibili_draft.py --lesson {slug} --dry-run"
        ),
    }
    _write_json(bundle_root / "manifest.json", manifest)
    return manifest, bundle_root


def _previous_upload_state(manifest_path: Path) -> dict:
    """Keep upload bookkeeping across rebuilds of the same bundle."""
    if not manifest_path.is_file():
        return {}
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    if not isinstance(data, dict):
        return {}
    status = data.get("upload_status")
    state = dict(status) if isinstance(status, dict) else {}
    uploads = data.get("uploads")
    if isinstance(uploads, dict):
        state["uploads"] = uploads
    return state


def record_upload(
    bundle_root: Path,
    platform: str,
    *,
    reference: str = "",
    url: str = "",
    video_sig: str = "",
    at: str | None = None,
) -> bool:
    """Mark one platform as uploaded.  Best effort: never raises."""
    if platform not in {"youtube", "bilibili"}:
        return False
    manifest_path = Path(bundle_root) / "manifest.json"
    if not manifest_path.is_file():
        return False
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    if not isinstance(data, dict) or data.get("kind") != "publish_bundle":
        return False
    data.setdefault("upload_status", {})[platform] = "uploaded"
    data.setdefault("uploads", {})[platform] = {
        "at": at or _now(),
        "reference": reference,
        "url": url,
        "video_sig": video_sig,
    }
    try:
        _write_json(manifest_path, data)
    except OSError:
        return False
    return True


def _safe_bundle_member(root: Path, rel: str) -> Path | None:
    """Resolve ``rel`` strictly inside ``root`` without traversal or links."""
    candidate = Path(rel)
    if candidate.is_absolute() or ".." in candidate.parts:
        return None
    if len(candidate.parts) != 1 and any(part in {"", "."} for part in candidate.parts):
        return None
    root_abs = Path(os.path.abspath(str(root)))
    target = Path(os.path.abspath(str(root_abs / candidate)))
    try:
        target.relative_to(root_abs)
    except ValueError:
        return None
    # Reject any symlink or junction along the member path.
    current = root_abs
    for part in candidate.parts:
        current = current / part
        if _is_link(current):
            return None
    return target


def verify_publish_bundle(root: Path) -> list[str]:
    """Re-hash a bundle; return problems (empty means intact)."""
    root = Path(root)
    if _is_link(root):
        return [f"refusing to verify linked bundle root: {root}"]
    manifest_path = root / "manifest.json"
    if _is_link(manifest_path):
        return [f"refusing to verify linked manifest: {manifest_path}"]
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return [f"manifest unreadable: {manifest_path}"]
    if not isinstance(manifest, dict) or manifest.get("kind") != "publish_bundle":
        return ["manifest is not a publish_bundle"]

    problems: list[str] = []
    if manifest.get("schema_version") != SCHEMA_VERSION:
        problems.append(
            f"unsupported publish_bundle schema_version: {manifest.get('schema_version')}"
        )
    if manifest.get("verdict") != "pass":
        problems.append(f"manifest verdict is {manifest.get('verdict')}")
        problems.extend(
            f"INCOMPLETE: {item}" for item in manifest.get("problems") or []
        )
    raw_files = manifest.get("files")
    if not isinstance(raw_files, list):
        return problems + ["manifest files field must be a list"]

    seen: set[str] = set()
    for record in raw_files:
        if not isinstance(record, dict):
            problems.append("manifest file entry must be an object")
            continue
        name = record.get("path")
        if not isinstance(name, str) or not name.strip():
            problems.append("manifest file entry without a path")
            continue
        if name in seen:
            problems.append(f"duplicate manifest file entry: {name}")
            continue
        seen.add(name)
        target = _safe_bundle_member(root, name)
        if target is None:
            problems.append(f"unsafe or linked bundle path: {name}")
            continue
        if not target.is_file():
            problems.append(f"missing: {name}")
            continue
        expected_hash = record.get("sha256")
        if not isinstance(expected_hash, str) or not expected_hash.strip():
            problems.append(f"missing sha256: {name}")
            continue
        if _sha256(target) != expected_hash:
            problems.append(f"changed: {name}")
    for required in (
        "final_youtube.mp4",
        "final_bilibili.mp4",
        "cover_youtube.jpg",
        "cover_bilibili.jpg",
        "meta_youtube.json",
        "meta_bilibili.json",
        "publish_meta.md",
        "pinned_comment.txt",
        "dynamic_post.txt",
    ):
        if required not in seen:
            problems.append(f"manifest does not list required: {required}")
    return problems
