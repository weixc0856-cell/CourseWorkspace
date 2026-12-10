"""Upload a lesson deliverable package to YouTube as a private draft.

Reads deliverables from `<content_root>/deliver/<slug>/` (resolved via
`scripts/resolve_paths.py`), parses `publish_meta.json` or `发布文案.md`,
validates YouTube limits, and uploads:
  1. Video file (`<slug>-clean.mp4` preferred, fallback `<slug>.mp4`)
  2. Bilingual external `.srt` captions (`en` and `zh-Hans`)
  3. Custom thumbnail (`cover.png` / `<slug>-cover.png` / `thumbnail.png`)
  4. Optional playlist binding (`--playlist-id`)

Safety:
  - `privacyStatus` is locked to `"private"` (draft mode only).
  - Supports `--dry-run` with zero external dependencies required.
  - Writes a local receipt `youtube_draft_receipt.json` to prevent duplicates.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from resolve_paths import get_content_root, get_workspace_root  # noqa: E402

YOUTUBE_SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
]
MAX_TITLE_LEN = 100
MAX_DESCRIPTION_LEN = 5000
MAX_TAGS_TOTAL_LEN = 500
MAX_THUMBNAIL_BYTES = 2 * 1024 * 1024  # 2 MB YouTube limit
DEFAULT_CATEGORY_ID = "27"  # Education
RECEIPT_FILENAME = "youtube_draft_receipt.json"
BUNDLE_DIRNAME = "publish_bundle"


@dataclass
class CaptionTrack:
    language: str
    name: str
    path: Path


@dataclass
class PublishPayload:
    slug: str
    deliver_dir: Path
    video_path: Path
    title: str
    description: str
    tags: List[str]
    category_id: str = DEFAULT_CATEGORY_ID
    default_language: str = "en"
    default_audio_language: str = "en"
    contains_synthetic_media: bool = False
    publish_at_utc: Optional[str] = None
    captions: List[CaptionTrack] = field(default_factory=list)
    thumbnail_path: Optional[Path] = None
    playlist_id: Optional[str] = None
    warnings: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)


def _strip_code_fence(block: str) -> str:
    text = block.strip()
    m = re.match(r"^```[a-zA-Z0-9_-]*\s*\n([\s\S]*?)\n```$", text)
    if m:
        return m.group(1).strip()
    return text


def parse_publish_markdown(md_path: Path) -> Dict[str, Any]:
    """Parse `## YouTube` section from `发布文案.md`."""
    content = md_path.read_text(encoding="utf-8")

    # Extract `## YouTube` block up to the next `## ` heading or EOF.
    yt_match = re.search(
        r"^##\s+YouTube\s*\n([\s\S]*?)(?=^##\s+|\Z)",
        content,
        flags=re.MULTILINE,
    )
    if not yt_match:
        raise ValueError(f"Could not find '## YouTube' section in {md_path}")

    yt_block = yt_match.group(1)

    def extract_sub(name: str) -> str:
        pat = rf"^###\s+{re.escape(name)}\s*\n([\s\S]*?)(?=^###\s+|\Z)"
        m = re.search(pat, yt_block, flags=re.MULTILINE)
        return m.group(1).strip() if m else ""

    title = _strip_code_fence(extract_sub("Title"))
    description = _strip_code_fence(extract_sub("Description"))
    raw_tags = _strip_code_fence(extract_sub("Tags"))
    tags = [t.strip().lstrip("#") for t in re.split(r"[,，、\n]+", raw_tags) if t.strip()]

    return {
        "title": title,
        "description": description,
        "tags": tags,
    }


def _normalize_tags(tags: List[str]) -> Tuple[List[str], List[str]]:
    """Trim tags to stay within YouTube's 500-character combined tag budget."""
    warnings: List[str] = []
    kept: List[str] = []
    total_len = 0
    for tag in tags:
        clean = tag.strip()
        if not clean:
            continue
        # YouTube counts quotes around multi-word tags in the 500-char budget.
        cost = len(clean) + (2 if " " in clean else 0) + (1 if kept else 0)
        if total_len + cost > MAX_TAGS_TOTAL_LEN:
            warnings.append(
                f"Tags exceed {MAX_TAGS_TOTAL_LEN} chars; dropped trailing tag(s) starting at '{clean}'."
            )
            break
        kept.append(clean)
        total_len += cost
    return kept, warnings


def resolve_video_file(deliver_dir: Path, slug: str, override: Optional[Path]) -> Optional[Path]:
    if override is not None:
        return override if override.is_file() else None
    candidates = [
        deliver_dir / f"{slug}-clean.mp4",
        deliver_dir / f"{slug}.mp4",
        deliver_dir / "final" / "master.mp4",
    ]
    for c in candidates:
        if c.is_file():
            return c
    return None


def resolve_thumbnail_file(deliver_dir: Path, slug: str, override: Optional[Path]) -> Optional[Path]:
    if override is not None:
        return override if override.is_file() else None
    candidates = [
        deliver_dir / "cover.png",
        deliver_dir / "cover.jpg",
        deliver_dir / f"{slug}-cover.png",
        deliver_dir / f"{slug}-cover.jpg",
        deliver_dir / "thumbnail.png",
        deliver_dir / "thumbnail.jpg",
    ]
    for c in candidates:
        if c.is_file():
            return c
    # Fallback: pick the newest image in deliver_dir (e.g. AI-generated cover files)
    fallback_imgs = [
        p for p in deliver_dir.iterdir()
        if p.is_file() and p.suffix.lower() in {".png", ".jpg", ".jpeg"}
    ]
    if fallback_imgs:
        fallback_imgs.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        return fallback_imgs[0]
    return None


def resolve_captions(
    deliver_dir: Path, slug: str, skip: bool, bundle_meta: Optional[Dict[str, Any]] = None
) -> List[CaptionTrack]:
    if skip:
        return []
    tracks: List[CaptionTrack] = []
    bundle = deliver_dir / BUNDLE_DIRNAME
    if bundle_meta:
        for track in bundle_meta.get("captions") or []:
            name = track.get("file")
            if not name:
                continue
            path = bundle / name
            if path.is_file():
                tracks.append(
                    CaptionTrack(
                        language=str(track.get("language", "en")),
                        name=str(track.get("name", track.get("language", "en"))),
                        path=path,
                    )
                )
    if tracks:
        return tracks
    en_srt = deliver_dir / f"{slug}.en.srt"
    zh_srt = deliver_dir / f"{slug}.zh.srt"
    if en_srt.is_file():
        tracks.append(CaptionTrack(language="en", name="English", path=en_srt))
    if zh_srt.is_file():
        tracks.append(CaptionTrack(language="zh-Hans", name="中文（简体）", path=zh_srt))
    return tracks


def build_payload(
    slug: str,
    deliver_dir: Path,
    video_override: Optional[Path] = None,
    thumbnail_override: Optional[Path] = None,
    playlist_id: Optional[str] = None,
    category_id: Optional[str] = None,
    publish_at_utc: Optional[str] = None,
    no_captions: bool = False,
) -> PublishPayload:
    warnings: List[str] = []
    errors: List[str] = []

    if not deliver_dir.is_dir():
        raise FileNotFoundError(f"Deliver directory not found: {deliver_dir}")

    meta_json = deliver_dir / "publish_meta.json"
    meta_md = deliver_dir / "发布文案.md"
    bundle_meta_path = deliver_dir / BUNDLE_DIRNAME / "meta_youtube.json"

    meta: Dict[str, Any] = {}
    bundle_meta: Optional[Dict[str, Any]] = None
    if bundle_meta_path.is_file():
        # Preferred: the bundle contract already validated both platforms.
        bundle_meta = json.loads(bundle_meta_path.read_text(encoding="utf-8"))
        meta = dict(bundle_meta)
    elif meta_json.is_file():
        raw = json.loads(meta_json.read_text(encoding="utf-8"))
        meta = raw.get("youtube", raw)
    elif meta_md.is_file():
        meta = parse_publish_markdown(meta_md)
    else:
        errors.append(
            f"No publish_bundle/meta_youtube.json, publish_meta.json or 发布文案.md in {deliver_dir}"
        )

    title = str(meta.get("title", "")).strip()
    description = str(meta.get("description", "")).strip()
    raw_tags = meta.get("tags", [])
    if isinstance(raw_tags, str):
        raw_tags = [t.strip().lstrip("#") for t in re.split(r"[,，、\n]+", raw_tags) if t.strip()]
    tags, tag_warnings = _normalize_tags(list(raw_tags))
    warnings.extend(tag_warnings)

    if not title:
        errors.append("YouTube title is empty.")
    elif len(title) > MAX_TITLE_LEN:
        errors.append(f"Title length {len(title)} exceeds YouTube limit ({MAX_TITLE_LEN}).")

    if not description:
        warnings.append("YouTube description is empty.")
    elif len(description) > MAX_DESCRIPTION_LEN:
        errors.append(
            f"Description length {len(description)} exceeds YouTube limit ({MAX_DESCRIPTION_LEN})."
        )

    if video_override is not None and not video_override.is_file():
        errors.append(f"Explicit --video file not found: {video_override}")
        video_path = video_override
    else:
        video_path = resolve_video_file(deliver_dir, slug, video_override)
        if video_override is None and bundle_meta and bundle_meta.get("video_file"):
            bundled = deliver_dir / BUNDLE_DIRNAME / bundle_meta["video_file"]
            if bundled.is_file():
                video_path = bundled
        if video_path is None:
            errors.append(
                f"Video file not found in {deliver_dir} (expected {slug}-clean.mp4 or {slug}.mp4)."
            )
            video_path = deliver_dir / f"{slug}-clean.mp4"

    if thumbnail_override is not None and not thumbnail_override.is_file():
        errors.append(f"Explicit --thumbnail file not found: {thumbnail_override}")
        thumbnail_path = None
    else:
        thumbnail_path = resolve_thumbnail_file(deliver_dir, slug, thumbnail_override)
        if thumbnail_override is None and bundle_meta and bundle_meta.get("cover_file"):
            bundled = deliver_dir / BUNDLE_DIRNAME / bundle_meta["cover_file"]
            if bundled.is_file():
                thumbnail_path = bundled
        if thumbnail_path is None:
            warnings.append("No cover/thumbnail image found; YouTube will auto-generate one.")
        elif thumbnail_path.stat().st_size > MAX_THUMBNAIL_BYTES:
            errors.append(
                f"Thumbnail {thumbnail_path.name} is {thumbnail_path.stat().st_size} bytes (> 2 MB limit)."
            )

    captions = resolve_captions(deliver_dir, slug, no_captions, bundle_meta)
    if not no_captions and not captions:
        warnings.append("No .en.srt or .zh.srt caption files found.")

    eff_playlist = playlist_id or meta.get("playlist_id")
    raw_cat = category_id if category_id is not None else meta.get("category_id")
    eff_category = str(raw_cat) if raw_cat not in (None, "") else DEFAULT_CATEGORY_ID
    eff_default_lang = str(meta.get("default_language") or "en")
    eff_audio_lang = str(meta.get("default_audio_language") or "en")

    return PublishPayload(
        slug=slug,
        deliver_dir=deliver_dir,
        video_path=video_path,
        title=title,
        description=description,
        tags=tags,
        category_id=eff_category,
        default_language=eff_default_lang,
        default_audio_language=eff_audio_lang,
        contains_synthetic_media=bool(meta.get("contains_synthetic_media")),
        publish_at_utc=publish_at_utc,
        captions=captions,
        thumbnail_path=thumbnail_path,
        playlist_id=eff_playlist,
        warnings=warnings,
        errors=errors,
    )


def _file_sha256_prefix(path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Hash first + last 1MB and file size for fast idempotency check."""
    size = path.stat().st_size
    h = hashlib.sha256()
    h.update(str(size).encode("utf-8"))
    with path.open("rb") as f:
        h.update(f.read(chunk_size))
        if size > chunk_size:
            f.seek(max(0, size - chunk_size))
            h.update(f.read(chunk_size))
    return h.hexdigest()[:16]


def _get_youtube_service(client_secrets: Path, token_file: Path):
    try:
        from google.auth.exceptions import RefreshError
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
    except ImportError as exc:
        raise RuntimeError(
            "Missing Google API packages. Run with uv:\n"
            "  uv run --with google-api-python-client --with google-auth-oauthlib "
            "--with google-auth-httplib2 python scripts/upload_youtube_draft.py ..."
        ) from exc

    creds = None
    if token_file.is_file():
        creds = Credentials.from_authorized_user_file(str(token_file), YOUTUBE_SCOPES)

    if not creds or not creds.valid:
        refreshed = False
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
                refreshed = True
            except RefreshError as exc:
                print(f"[AUTH] Refresh token expired/revoked ({exc}); re-authenticating...", flush=True)
                creds = None
        if not refreshed:
            if not client_secrets.is_file():
                raise FileNotFoundError(
                    f"OAuth client secrets not found: {client_secrets}\n"
                    "Create a Desktop OAuth 2.0 Client in Google Cloud Console and save it there."
                )
            flow = InstalledAppFlow.from_client_secrets_file(str(client_secrets), YOUTUBE_SCOPES)
            print("[AUTH] Starting local OAuth server; check browser or open the URL printed below...", flush=True)
            creds = flow.run_local_server(port=0, open_browser=True)
        token_file.parent.mkdir(parents=True, exist_ok=True)
        token_file.write_text(creds.to_json(), encoding="utf-8")

    return build("youtube", "v3", credentials=creds)


def update_thumbnail_only(
    payload: PublishPayload,
    client_secrets: Path,
    token_file: Path,
) -> Dict[str, Any]:
    from googleapiclient.http import MediaFileUpload

    receipt_path = payload.deliver_dir / RECEIPT_FILENAME
    if not receipt_path.is_file():
        raise FileNotFoundError(
            f"No {RECEIPT_FILENAME} found in {payload.deliver_dir}; upload the draft first."
        )
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    video_id = receipt.get("video_id")
    if not video_id:
        raise ValueError(f"Missing video_id in {receipt_path}")
    if payload.thumbnail_path is None:
        raise FileNotFoundError(f"No thumbnail image found in {payload.deliver_dir}")

    youtube = _get_youtube_service(client_secrets, token_file)
    print(f"[THUMBNAIL] Updating {payload.thumbnail_path.name} on video_id={video_id}...")
    mime = "image/png" if payload.thumbnail_path.suffix.lower() == ".png" else "image/jpeg"
    thumb_media = MediaFileUpload(str(payload.thumbnail_path), mimetype=mime)
    youtube.thumbnails().set(videoId=video_id, media_body=thumb_media).execute()

    receipt["thumbnail"] = payload.thumbnail_path.name
    receipt["thumbnail_updated_at_utc"] = datetime.now(timezone.utc).isoformat()
    receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] Thumbnail updated on {receipt.get('studio_url')}")
    return receipt


def update_schedule_only(
    payload: PublishPayload,
    client_secrets: Path,
    token_file: Path,
) -> Dict[str, Any]:
    receipt_path = payload.deliver_dir / RECEIPT_FILENAME
    if not receipt_path.is_file():
        raise FileNotFoundError(
            f"No {RECEIPT_FILENAME} found in {payload.deliver_dir}; upload the draft first."
        )
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    video_id = receipt.get("video_id")
    if not video_id:
        raise ValueError(f"Missing video_id in {receipt_path}")
    if not payload.publish_at_utc:
        raise ValueError("--publish-at is required when using --update-schedule.")

    youtube = _get_youtube_service(client_secrets, token_file)
    print(f"[SCHEDULE] Setting publishAt={payload.publish_at_utc} on video_id={video_id}...")
    status_update: Dict[str, Any] = {
        "privacyStatus": "private",
        "publishAt": payload.publish_at_utc,
        "selfDeclaredMadeForKids": False,
    }
    if payload.contains_synthetic_media:
        status_update["containsSyntheticMedia"] = True
    youtube.videos().update(
        part="status",
        body={
            "id": video_id,
            "status": status_update,
        },
    ).execute()

    receipt["publish_at_utc"] = payload.publish_at_utc
    receipt["schedule_updated_at_utc"] = datetime.now(timezone.utc).isoformat()
    receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] Scheduled publish updated on {receipt.get('studio_url')}")
    return receipt


def upload_draft(
    payload: PublishPayload,
    client_secrets: Path,
    token_file: Path,
    force: bool = False,
) -> Tuple[Dict[str, Any], bool]:
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload

    receipt_path = payload.deliver_dir / RECEIPT_FILENAME
    video_sig = _file_sha256_prefix(payload.video_path)

    if receipt_path.is_file() and not force:
        existing = json.loads(receipt_path.read_text(encoding="utf-8"))
        if existing.get("video_sig") == video_sig and existing.get("video_id"):
            print(
                f"[SKIP] Already uploaded as draft video_id={existing['video_id']} "
                f"({existing.get('studio_url')}). Pass --force to re-upload."
            )
            return existing, False

    youtube = _get_youtube_service(client_secrets, token_file)

    status_body: Dict[str, Any] = {
        # Hard-locked to private draft; optional publishAt enables scheduled release.
        "privacyStatus": "private",
        "selfDeclaredMadeForKids": False,
    }
    if payload.publish_at_utc:
        status_body["publishAt"] = payload.publish_at_utc
    if payload.contains_synthetic_media:
        status_body["containsSyntheticMedia"] = True

    body = {
        "snippet": {
            "title": payload.title,
            "description": payload.description,
            "tags": payload.tags,
            "categoryId": payload.category_id,
            "defaultLanguage": payload.default_language,
            "defaultAudioLanguage": payload.default_audio_language,
        },
        "status": status_body,
    }

    media = MediaFileUpload(
        str(payload.video_path),
        mimetype="video/mp4",
        chunksize=8 * 1024 * 1024,
        resumable=True,
    )
    request = youtube.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media,
    )

    print(f"[UPLOAD] Uploading {payload.video_path.name} ({payload.video_path.stat().st_size / 1e6:.1f} MB)...")
    response = None
    last_pct = -1
    retry = 0
    max_retries = 6
    while response is None:
        try:
            status, response = request.next_chunk()
            retry = 0
        except HttpError as exc:
            status_code = getattr(exc.resp, "status", None)
            if status_code in {500, 502, 503, 504} and retry < max_retries:
                retry += 1
                delay = min(60, 2 ** retry)
                print(f"  [RETRY {retry}/{max_retries}] HTTP {status_code}; retrying in {delay}s...", flush=True)
                time.sleep(delay)
                continue
            raise
        except OSError as exc:
            if retry < max_retries:
                retry += 1
                delay = min(60, 2 ** retry)
                print(f"  [RETRY {retry}/{max_retries}] Network error ({exc}); retrying in {delay}s...", flush=True)
                time.sleep(delay)
                continue
            raise
        if status:
            pct = int(status.progress() * 100)
            if pct >= last_pct + 5 or pct == 100:
                print(f"  progress: {pct}%")
                last_pct = pct

    video_id = response["id"]
    studio_url = f"https://studio.youtube.com/video/{video_id}/edit"
    print(f"[OK] Video uploaded as PRIVATE draft: video_id={video_id}")
    print(f"     Studio URL: {studio_url}")

    receipt: Dict[str, Any] = {
        "slug": payload.slug,
        "video_id": video_id,
        "studio_url": studio_url,
        "privacy_status": "private",
        "video_file": payload.video_path.name,
        "video_sig": video_sig,
        "title": payload.title,
        "captions": [],
        "thumbnail": None,
        "playlist_id": payload.playlist_id,
        "playlist_item_id": None,
        "post_upload_errors": [],
        "uploaded_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf-8")

    uploaded_captions: List[Dict[str, str]] = []
    for track in payload.captions:
        print(f"[CAPTION] Uploading {track.language} ({track.path.name})...")
        try:
            cap_media = MediaFileUpload(str(track.path), mimetype="application/x-subrip")
            cap_res = (
                youtube.captions()
                .insert(
                    part="snippet",
                    body={
                        "snippet": {
                            "videoId": video_id,
                            "language": track.language,
                            "name": track.name,
                            "isDraft": False,
                        }
                    },
                    media_body=cap_media,
                )
                .execute()
            )
            uploaded_captions.append(
                {"language": track.language, "caption_id": cap_res.get("id", ""), "file": track.path.name}
            )
        except Exception as exc:
            msg = f"Caption {track.language} failed: {exc}"
            print(f"[WARN] {msg}")
            receipt["post_upload_errors"].append(msg)

    thumbnail_uploaded = False
    if payload.thumbnail_path is not None:
        print(f"[THUMBNAIL] Setting {payload.thumbnail_path.name}...")
        try:
            mime = "image/png" if payload.thumbnail_path.suffix.lower() == ".png" else "image/jpeg"
            thumb_media = MediaFileUpload(str(payload.thumbnail_path), mimetype=mime)
            youtube.thumbnails().set(videoId=video_id, media_body=thumb_media).execute()
            thumbnail_uploaded = True
        except Exception as exc:
            msg = f"Thumbnail failed: {exc}"
            print(f"[WARN] {msg}")
            receipt["post_upload_errors"].append(msg)

    playlist_item_id = None
    if payload.playlist_id:
        print(f"[PLAYLIST] Adding video to playlist {payload.playlist_id}...")
        try:
            pl_res = (
                youtube.playlistItems()
                .insert(
                    part="snippet",
                    body={
                        "snippet": {
                            "playlistId": payload.playlist_id,
                            "resourceId": {"kind": "youtube#video", "videoId": video_id},
                        }
                    },
                )
                .execute()
            )
            playlist_item_id = pl_res.get("id")
        except Exception as exc:
            msg = f"Playlist attach failed: {exc}"
            print(f"[WARN] {msg}")
            receipt["post_upload_errors"].append(msg)

    receipt["captions"] = uploaded_captions
    receipt["thumbnail"] = payload.thumbnail_path.name if thumbnail_uploaded and payload.thumbnail_path else None
    receipt["playlist_item_id"] = playlist_item_id
    receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[RECEIPT] Saved {receipt_path}")
    return receipt, True


def _print_dry_run(payload: PublishPayload) -> None:
    print("=== YouTube Draft Upload (DRY RUN) ===")
    print(f"Slug        : {payload.slug}")
    print(f"Deliver Dir : {payload.deliver_dir}")
    print(
        f"Video       : {payload.video_path} "
        f"({'OK, %.1f MB' % (payload.video_path.stat().st_size / 1e6) if payload.video_path.is_file() else 'MISSING'})"
    )
    print(f"Privacy     : private (locked)")
    if payload.publish_at_utc:
        print(f"Publish At  : {payload.publish_at_utc} (scheduled)")
    print(f"Category ID : {payload.category_id}")
    print(f"Playlist ID : {payload.playlist_id or '(none)'}")
    print(f"Title ({len(payload.title)}/{MAX_TITLE_LEN}): {payload.title}")
    print(f"Tags ({len(payload.tags)}): {', '.join(payload.tags)}")
    print(f"Description ({len(payload.description)}/{MAX_DESCRIPTION_LEN} chars):")
    preview_lines = payload.description.splitlines()[:10]
    for line in preview_lines:
        print(f"  | {line}")
    if len(payload.description.splitlines()) > 10:
        print(f"  | ... ({len(payload.description.splitlines()) - 10} more lines)")
    if payload.captions:
        print("Captions:")
        for c in payload.captions:
            print(f"  - [{c.language}] {c.name} -> {c.path.name}")
    else:
        print("Captions    : (none)")
    print(
        f"Thumbnail   : {payload.thumbnail_path.name if payload.thumbnail_path else '(none)'}"
    )

    if payload.warnings:
        print("\nWarnings:")
        for w in payload.warnings:
            print(f"  [WARN] {w}")
    if payload.errors:
        print("\nErrors:")
        for e in payload.errors:
            print(f"  [ERR]  {e}")


def _record_bundle_upload(
    deliver_dir: Path,
    platform: str,
    receipt: Dict[str, Any],
) -> None:
    """Best effort: mark upload_status in publish_bundle/manifest.json."""
    bundle = deliver_dir / BUNDLE_DIRNAME
    if not (bundle / "manifest.json").is_file():
        return
    try:
        from course_control.delivery.publish_bundle import record_upload
    except ImportError:
        import sys as _sys

        src = Path(__file__).resolve().parent.parent / "CourseControl" / "src"
        if str(src) not in _sys.path:
            _sys.path.insert(0, str(src))
        try:
            from course_control.delivery.publish_bundle import record_upload
        except ImportError:
            return
    try:
        record_upload(
            bundle,
            platform,
            reference=str(receipt.get("video_id") or ""),
            url=str(receipt.get("studio_url") or ""),
            video_sig=str(receipt.get("video_sig") or ""),
        )
    except Exception:  # bookkeeping must never fail an upload
        pass


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Upload deliver/<slug> to YouTube as a private draft.")
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--lesson", help="Lesson slug under <content_root>/deliver/<slug>")
    target.add_argument("--deliver-dir", type=Path, help="Explicit path to deliver/<slug> directory")

    parser.add_argument("--video", type=Path, help="Override video file path")
    parser.add_argument("--thumbnail", type=Path, help="Override thumbnail image path")
    parser.add_argument("--playlist-id", help="Optional YouTube playlist ID to attach video to")
    parser.add_argument(
        "--category-id",
        default=None,
        help=f"Override YouTube categoryId (defaults to bundle/meta or {DEFAULT_CATEGORY_ID} Education)",
    )
    parser.add_argument(
        "--publish-at",
        help="Optional scheduled publish time in local time (YYYY-MM-DD HH:MM) or ISO-8601 (e.g. 2026-12-08T20:00:00+08:00)",
    )
    parser.add_argument("--no-captions", action="store_true", help="Skip uploading .srt caption tracks")
    parser.add_argument("--write-meta", action="store_true", help="Export parsed YouTube metadata to publish_meta.json")
    parser.add_argument("--dry-run", action="store_true", help="Validate and print payload without uploading")
    parser.add_argument("--force", action="store_true", help="Re-upload even if youtube_draft_receipt.json exists")
    parser.add_argument(
        "--update-thumbnail",
        action="store_true",
        help="Only update the custom thumbnail on the existing draft in youtube_draft_receipt.json",
    )
    parser.add_argument(
        "--update-schedule",
        action="store_true",
        help="Only update publishAt on the existing draft in youtube_draft_receipt.json (requires --publish-at)",
    )

    workspace = get_workspace_root()
    default_secrets = Path(
        os.environ.get("YOUTUBE_CLIENT_SECRETS", workspace / "config" / "youtube_client_secrets.json")
    )
    default_token = Path(
        os.environ.get("YOUTUBE_TOKEN_FILE", workspace / "config" / "youtube_token.json")
    )
    parser.add_argument("--client-secrets", type=Path, default=default_secrets)
    parser.add_argument("--token-file", type=Path, default=default_token)

    args = parser.parse_args(argv)

    if args.deliver_dir is not None:
        deliver_dir = args.deliver_dir.resolve()
        slug = deliver_dir.name
    else:
        slug = args.lesson
        deliver_dir = get_content_root(workspace) / "deliver" / slug

    publish_at_utc: Optional[str] = None
    if args.publish_at:
        raw_dt = args.publish_at.strip()
        try:
            dt_obj = datetime.fromisoformat(raw_dt)
        except ValueError:
            try:
                dt_obj = datetime.strptime(raw_dt, "%Y-%m-%d %H:%M")
            except ValueError:
                print(
                    f"[ERR] Invalid --publish-at format: {raw_dt!r} "
                    "(expected YYYY-MM-DD HH:MM or ISO-8601)",
                    file=sys.stderr,
                )
                return 2
        if dt_obj.tzinfo is None:
            dt_obj = dt_obj.astimezone()
        dt_utc = dt_obj.astimezone(timezone.utc)
        if dt_utc <= datetime.now(timezone.utc):
            print(
                f"[ERR] --publish-at must be in the future (got {dt_utc.isoformat()})",
                file=sys.stderr,
            )
            return 2
        publish_at_utc = dt_utc.strftime("%Y-%m-%dT%H:%M:%SZ")

    payload = build_payload(
        slug=slug,
        deliver_dir=deliver_dir,
        video_override=args.video,
        thumbnail_override=args.thumbnail,
        playlist_id=args.playlist_id,
        category_id=args.category_id,
        publish_at_utc=publish_at_utc,
        no_captions=args.no_captions,
    )

    if args.write_meta:
        meta_out = {
            "youtube": {
                "title": payload.title,
                "description": payload.description,
                "tags": payload.tags,
                "category_id": payload.category_id,
                "playlist_id": payload.playlist_id,
            }
        }
        out_path = deliver_dir / "publish_meta.json"
        out_path.write_text(json.dumps(meta_out, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[META] Wrote {out_path}")

    if args.dry_run:
        _print_dry_run(payload)
        return 1 if payload.errors else 0

    if payload.errors:
        _print_dry_run(payload)
        return 1

    if args.update_thumbnail:
        update_thumbnail_only(
            payload=payload,
            client_secrets=args.client_secrets,
            token_file=args.token_file,
        )
        return 0

    if args.update_schedule:
        update_schedule_only(
            payload=payload,
            client_secrets=args.client_secrets,
            token_file=args.token_file,
        )
        return 0

    receipt, uploaded = upload_draft(
        payload=payload,
        client_secrets=args.client_secrets,
        token_file=args.token_file,
        force=args.force,
    )
    if uploaded:
        _record_bundle_upload(deliver_dir, "youtube", receipt or {})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
