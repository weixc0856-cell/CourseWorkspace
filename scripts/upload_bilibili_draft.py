#!/usr/bin/env python3
"""Upload a lesson deliverable package to Bilibili Creator Studio as a DRAFT.

Reads deliverables from `<content_root>/deliver/<slug>/` (resolved via
`scripts/resolve_paths.py`), parses `publish_meta.json` or `发布文案.md`
(`## 哔哩哔哩` / `## Bilibili`), validates Bilibili limits, and uses
Playwright with a persistent local browser profile to:
  1. Upload video (`<slug>.mp4` with burned-in subtitles preferred, fallback `-clean.mp4`)
  2. Upload custom cover image (`cover.*` or newest `.jpg`/`.png` in deliver dir)
  3. Fill title (<= 80 chars), tags (<= 10), description (<= 2000 chars)
  4. Click "存草稿" (Save Draft) — NEVER auto-publishes.

Modes:
  --login     Open Bilibili Creator Studio in Chromium so you can log in once
              and persist cookies in `<content_root>/runtime/bilibili_profile/`
  --dry-run   Validate metadata & files without launching a browser
  (default)   Upload video, fill metadata, and save as draft
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from resolve_paths import get_content_root, get_workspace_root  # noqa: E402

BILI_UPLOAD_URL = "https://member.bilibili.com/platform/upload/video/frame"
MAX_TITLE_LEN = 80
MAX_DESCRIPTION_LEN = 2000
MAX_TAGS_COUNT = 10
MAX_TAG_LEN = 20
RECEIPT_FILENAME = "bilibili_draft_receipt.json"
BUNDLE_DIRNAME = "publish_bundle"


@dataclass
class BiliPayload:
    slug: str
    deliver_dir: Path
    video_path: Path
    title: str
    description: str
    tags: List[str]
    partition: str = "知识 · 科学科普"
    collection: Optional[str] = None
    cover_path: Optional[Path] = None
    warnings: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)


def _strip_code_fence(block: str) -> str:
    text = block.strip()
    m = re.match(r"^```[a-zA-Z0-9_-]*\s*\n([\s\S]*?)\n```$", text)
    if m:
        return m.group(1).strip()
    return text


def parse_bilibili_markdown(md_path: Path) -> Dict[str, Any]:
    """Parse `## 哔哩哔哩` or `## Bilibili` section from `发布文案.md`."""
    content = md_path.read_text(encoding="utf-8")
    bili_match = re.search(
        r"^##\s+(?:哔哩哔哩|Bilibili|B站)\s*\n([\s\S]*?)(?=^##\s+|\Z)",
        content,
        flags=re.MULTILINE | re.IGNORECASE,
    )
    if not bili_match:
        raise ValueError(f"Could not find '## 哔哩哔哩' or '## Bilibili' section in {md_path}")

    block = bili_match.group(1)

    def extract_sub(names: List[str]) -> str:
        joined = "|".join(re.escape(n) for n in names)
        pat = rf"^###\s+(?:{joined})\s*\n([\s\S]*?)(?=^###\s+|\Z)"
        m = re.search(pat, block, flags=re.MULTILINE | re.IGNORECASE)
        return m.group(1).strip() if m else ""

    title = _strip_code_fence(extract_sub(["标题", "Title"]))
    description = _strip_code_fence(extract_sub(["简介", "Description"]))
    raw_tags = _strip_code_fence(extract_sub(["标签", "Tags"]))
    partition = _strip_code_fence(extract_sub(["分区", "Partition"])) or "知识 · 科学科普"
    tags = [t.strip() for t in re.split(r"[,，、\n]+", raw_tags) if t.strip()]

    return {
        "title": title,
        "description": description,
        "tags": tags,
        "partition": partition,
    }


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


def _normalize_tags(tags: List[str]) -> Tuple[List[str], List[str]]:
    warnings: List[str] = []
    kept: List[str] = []
    trimmed = False
    for raw in tags:
        t = raw.strip().lstrip("#")
        if not t:
            continue
        if len(t) > MAX_TAG_LEN:
            warnings.append(f"Tag '{t}' exceeds {MAX_TAG_LEN} chars; dropped.")
            continue
        if t in kept:
            continue
        if len(kept) >= MAX_TAGS_COUNT:
            trimmed = True
            break
        kept.append(t)
    if trimmed:
        warnings.append(f"Trimmed tags to Bilibili max ({MAX_TAGS_COUNT}).")
    return kept, warnings


def resolve_video_file(deliver_dir: Path, slug: str, override: Optional[Path]) -> Optional[Path]:
    if override is not None:
        return override if override.is_file() else None
    # Bilibili prefers the burned-in bilingual subtitle video `<slug>.mp4`
    candidates = [
        deliver_dir / f"{slug}.mp4",
        deliver_dir / f"{slug}-clean.mp4",
        deliver_dir / "final" / "master.mp4",
    ]
    for c in candidates:
        if c.is_file():
            return c
    return None


def resolve_cover_file(deliver_dir: Path, slug: str, override: Optional[Path]) -> Optional[Path]:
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
    fallback_imgs = [
        p for p in deliver_dir.iterdir()
        if p.is_file() and p.suffix.lower() in {".png", ".jpg", ".jpeg"}
    ]
    if fallback_imgs:
        fallback_imgs.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        return fallback_imgs[0]
    return None


def build_payload(
    slug: str,
    deliver_dir: Path,
    video_override: Optional[Path] = None,
    cover_override: Optional[Path] = None,
    collection: Optional[str] = None,
) -> BiliPayload:
    warnings: List[str] = []
    errors: List[str] = []

    if not deliver_dir.is_dir():
        raise FileNotFoundError(f"Deliver directory not found: {deliver_dir}")

    meta_json = deliver_dir / "publish_meta.json"
    meta_md = deliver_dir / "发布文案.md"
    bundle_meta_path = deliver_dir / BUNDLE_DIRNAME / "meta_bilibili.json"

    meta: Dict[str, Any] = {}
    bundle_meta: Optional[Dict[str, Any]] = None
    if bundle_meta_path.is_file():
        # Preferred: the bundle contract already validated both platforms.
        bundle_meta = json.loads(bundle_meta_path.read_text(encoding="utf-8"))
        meta = {
            "title": bundle_meta.get("title", ""),
            "description": bundle_meta.get("desc", ""),
            "tags": bundle_meta.get("tags", []),
            "partition": bundle_meta.get("partition", "知识 · 科学科普"),
            "collection": bundle_meta.get("collection"),
        }
    elif meta_json.is_file():
        raw = json.loads(meta_json.read_text(encoding="utf-8"))
        meta = raw.get("bilibili", raw)
    elif meta_md.is_file():
        meta = parse_bilibili_markdown(meta_md)
    else:
        errors.append(
            f"No publish_bundle/meta_bilibili.json, publish_meta.json or 发布文案.md in {deliver_dir}"
        )

    title = str(meta.get("title", "")).strip()
    description = str(meta.get("description", "")).strip()
    partition = str(meta.get("partition", "知识 · 科学科普")).strip()
    raw_tags = meta.get("tags", [])
    if isinstance(raw_tags, str):
        raw_tags = [t.strip() for t in re.split(r"[,，、\n]+", raw_tags) if t.strip()]
    tags, tag_warnings = _normalize_tags(list(raw_tags))
    warnings.extend(tag_warnings)

    if not title:
        errors.append("Bilibili title is empty.")
    elif len(title) > MAX_TITLE_LEN:
        errors.append(f"Title length {len(title)} exceeds Bilibili limit ({MAX_TITLE_LEN}).")

    if len(description) > MAX_DESCRIPTION_LEN:
        errors.append(
            f"Description length {len(description)} exceeds Bilibili limit ({MAX_DESCRIPTION_LEN})."
        )

    video_path = resolve_video_file(deliver_dir, slug, video_override)
    if video_override is None and bundle_meta and bundle_meta.get("video_file"):
        bundled = deliver_dir / BUNDLE_DIRNAME / bundle_meta["video_file"]
        if bundled.is_file():
            video_path = bundled
    if video_path is None:
        errors.append(f"Video file not found in {deliver_dir} (expected {slug}.mp4 or {slug}-clean.mp4).")
        video_path = deliver_dir / f"{slug}.mp4"

    cover_path = resolve_cover_file(deliver_dir, slug, cover_override)
    if cover_override is None and bundle_meta and bundle_meta.get("cover_file"):
        bundled = deliver_dir / BUNDLE_DIRNAME / bundle_meta["cover_file"]
        if bundled.is_file():
            cover_path = bundled
    if cover_path is None:
        warnings.append("No cover image found; Bilibili will auto-capture a frame.")

    return BiliPayload(
        slug=slug,
        deliver_dir=deliver_dir,
        video_path=video_path,
        title=title,
        description=description,
        tags=tags,
        partition=partition,
        collection=collection or meta.get("collection"),
        cover_path=cover_path,
        warnings=warnings,
        errors=errors,
    )


def _print_dry_run(payload: BiliPayload) -> None:
    print("=== Bilibili Draft Upload (DRY RUN) ===")
    print(f"Slug        : {payload.slug}")
    print(f"Deliver Dir : {payload.deliver_dir}")
    print(
        f"Video       : {payload.video_path} "
        f"({'OK, ' + str(round(payload.video_path.stat().st_size / (1024*1024), 2)) + ' MB' if payload.video_path.is_file() else 'MISSING'})"
    )
    print(f"Title       : {payload.title} ({len(payload.title)}/{MAX_TITLE_LEN})")
    print(f"Partition   : {payload.partition}")
    print(f"Collection  : {payload.collection or 'none'}")
    print(f"Description : {len(payload.description)}/{MAX_DESCRIPTION_LEN} chars")
    print(f"Tags ({len(payload.tags)}/{MAX_TAGS_COUNT}): {', '.join(payload.tags)}")
    print(f"Cover       : {payload.cover_path if payload.cover_path else 'none'}")
    for w in payload.warnings:
        print(f"[WARN] {w}")
    for e in payload.errors:
        print(f"[ERROR] {e}")


def run_login(profile_dir: Path) -> int:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError(
            "Missing playwright. Install or run via:\n"
            "  uv run --with playwright python -m playwright install chromium\n"
            "  uv run --with playwright python -u -X utf8 scripts/upload_bilibili_draft.py --login"
        ) from exc

    profile_dir.mkdir(parents=True, exist_ok=True)
    print(f"[LOGIN] Opening Bilibili Creator Studio with profile: {profile_dir}")
    print("        Please scan the QR code / log in, then close the browser window when done.")
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            user_data_dir=str(profile_dir),
            headless=False,
            viewport={"width": 1360, "height": 900},
        )
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.goto(BILI_UPLOAD_URL, wait_until="domcontentloaded")
        try:
            page.wait_for_event("close", timeout=0)
        except Exception:
            pass
        ctx.close()
    print("[OK] Login profile saved.")
    return 0


def upload_draft(
    payload: BiliPayload,
    profile_dir: Path,
    headless: bool = False,
    force: bool = False,
) -> Tuple[Dict[str, Any], bool]:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError(
            "Missing playwright. Run via:\n"
            "  uv run --with playwright python -u -X utf8 scripts/upload_bilibili_draft.py --lesson <slug>"
        ) from exc

    receipt_path = payload.deliver_dir / RECEIPT_FILENAME
    video_sig = _file_sha256_prefix(payload.video_path)
    if receipt_path.is_file() and not force:
        existing = json.loads(receipt_path.read_text(encoding="utf-8"))
        if existing.get("video_sig") == video_sig and existing.get("status") == "draft":
            print(
                f"[SKIP] Bilibili draft receipt already exists ({existing.get('saved_at_utc')}). "
                f"Pass --force to re-upload."
            )
            return existing, False

    profile_dir.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            user_data_dir=str(profile_dir),
            headless=headless,
            viewport={"width": 1360, "height": 900},
        )
        try:
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.goto(BILI_UPLOAD_URL, wait_until="domcontentloaded")
            page.wait_for_timeout(2500)

            # Dismiss notification/guide modal if present
            for modal_sel in (
                "button:has-text('知道了')",
                ".videoup-notification-dialog .bcc-dialog__close",
            ):
                modal_btn = page.locator(modal_sel).first
                if modal_btn.count() > 0 and modal_btn.is_visible():
                    try:
                        modal_btn.click(timeout=2000)
                        page.wait_for_timeout(500)
                    except Exception:
                        pass

            if "passport.bilibili.com" in page.url:
                raise RuntimeError(
                    "Not logged in to Bilibili. Run with --login first:\n"
                    "  uv run --with playwright python -u -X utf8 scripts/upload_bilibili_draft.py --login"
                )

            print(f"[1/4] Uploading video: {payload.video_path.name}...")
            file_input = page.locator("input[type='file'][accept*='mp4'], input[type='file']").first
            file_input.set_input_files(str(payload.video_path))

            # Wait for the title input to appear after upload starts
            title_input = page.locator("input[placeholder*='标题'], input[maxlength='80']").first
            title_input.wait_for(state="visible", timeout=60000)
            page.wait_for_timeout(1500)

            # Dismiss any late-appearing modal before interacting with the form
            late_btn = page.locator("button:has-text('知道了')").first
            if late_btn.count() > 0 and late_btn.is_visible():
                try:
                    late_btn.click(timeout=2000)
                    page.wait_for_timeout(400)
                except Exception:
                    pass

            print("[2/4] Filling title, partition, description, tags & collection...")
            title_input.fill("")
            title_input.fill(payload.title)

            # Select 自制 (Original) if visible
            original_radio = page.locator("label:has-text('自制'), span:has-text('自制')").first
            if original_radio.count() > 0:
                try:
                    original_radio.click(timeout=3000)
                except Exception:
                    pass

            # Select 分区 (Partition), e.g. "知识 · 科学科普"
            if payload.partition:
                parts = [seg.strip() for seg in re.split(r"[·/->]+", payload.partition) if seg.strip()]
                part_trigger = page.locator(".select-controller, [class*='type-select']").first
                if part_trigger.count() > 0 and parts:
                    try:
                        part_trigger.scroll_into_view_if_needed()
                        part_trigger.click(timeout=3000)
                        page.wait_for_timeout(500)
                        for seg in parts:
                            opt = page.get_by_text(seg, exact=True).first
                            if opt.count() > 0 and opt.is_visible():
                                opt.click(timeout=3000)
                                page.wait_for_timeout(300)
                    except Exception as exc:
                        print(f"[WARN] Partition select needs manual check ({payload.partition}): {exc}")

            # Fill tags
            tag_input = page.locator("input[placeholder*='标签'], input[placeholder*='Enter']").first
            if tag_input.count() > 0:
                for tag in payload.tags:
                    tag_input.fill(tag)
                    tag_input.press("Enter")
                    page.wait_for_timeout(200)

            # Fill description (contenteditable or textarea)
            desc_box = page.locator("div.ql-editor[contenteditable='true'], textarea[placeholder*='简介']").first
            if desc_box.count() > 0:
                desc_box.scroll_into_view_if_needed()
                desc_box.click()
                desc_box.fill(payload.description)

            # Select 合集 (Collection) safely without selector string interpolation
            if payload.collection:
                sel_box = page.get_by_text("请选择合集").first
                if sel_box.count() > 0:
                    try:
                        sel_box.scroll_into_view_if_needed()
                        sel_box.click(timeout=3000)
                        page.wait_for_timeout(600)
                        item = page.locator("[class*='season']").get_by_text(payload.collection, exact=True).first
                        if item.count() == 0:
                            item = page.get_by_text(payload.collection, exact=True).first
                        if item.count() > 0:
                            item.click(timeout=3000)
                            print(f"      Added to collection: {payload.collection}")
                        else:
                            print(f"[WARN] Collection not found in dropdown: {payload.collection}")
                    except Exception as exc:
                        print(f"[WARN] Collection select skipped: {exc}")

            # Upload cover if present
            if payload.cover_path is not None:
                print(f"[3/4] Uploading cover: {payload.cover_path.name}...")
                cover_trigger = page.locator(".cover-img").first
                if cover_trigger.count() == 0:
                    cover_trigger = page.get_by_text("添加封面").first
                if cover_trigger.count() > 0:
                    try:
                        cover_trigger.scroll_into_view_if_needed()
                        cover_trigger.click(timeout=5000)
                        page.wait_for_timeout(1200)
                        upload_tab = page.get_by_text("上传封面").first
                        if upload_tab.count() > 0:
                            upload_tab.click(timeout=3000)
                            page.wait_for_timeout(600)
                        dropzone = page.get_by_text("拖拽图片或点击上传").first
                        if dropzone.count() > 0:
                            with page.expect_file_chooser(timeout=5000) as fc_info:
                                dropzone.click()
                            fc_info.value.set_files(str(payload.cover_path))
                        else:
                            img_input = page.locator("input[type='file'][accept*='image']").first
                            img_input.set_input_files(str(payload.cover_path))
                        page.wait_for_timeout(3500)
                        submit_cover = page.locator(".cover-editor-button .submit").first
                        if submit_cover.count() > 0 and submit_cover.is_visible():
                            submit_cover.click()
                            page.wait_for_timeout(1500)
                        sync_btn = page.get_by_text("确认同步", exact=True).first
                        if sync_btn.count() > 0 and sync_btn.is_visible():
                            sync_btn.click()
                            page.wait_for_timeout(2000)
                    except Exception as exc:
                        print(f"[WARN] Cover upload step needs manual check: {exc}")

            print("[4/4] Waiting for video upload to reach 100%, then saving draft...")
            draft_btn = page.locator("span.submit-draft, button:has-text('存草稿'), span:has-text('存草稿')").first
            page.wait_for_selector("text=/上传完成|100%/", timeout=900000)
            page.wait_for_timeout(1000)
            draft_btn.scroll_into_view_if_needed()
            draft_btn.click()

            # Verify draft save succeeded before writing a receipt
            confirm = page.locator("text=/草稿已保存|保存草稿成功|已存入草稿箱/").first
            err_toast = page.locator(".bcc-message--error, [class*='toast'][class*='error'], text=/请选择分区|标题不能为空|保存失败/").first
            saved_ok = False
            try:
                confirm.wait_for(state="visible", timeout=10000)
                saved_ok = True
            except Exception:
                if err_toast.count() > 0 and err_toast.is_visible():
                    err_text = err_toast.inner_text().strip()
                    raise RuntimeError(f"Bilibili rejected draft save: {err_text}")
                if "draft" in page.url or "article/text" in page.url or "manager" in page.url:
                    saved_ok = True
            if not saved_ok:
                raise RuntimeError(
                    "Could not verify Bilibili draft save confirmation within 10s; "
                    "not writing receipt so next run will not falsely skip."
                )

            receipt = {
                "slug": payload.slug,
                "platform": "bilibili",
                "status": "draft",
                "video_file": payload.video_path.name,
                "video_sig": video_sig,
                "cover_file": payload.cover_path.name if payload.cover_path else None,
                "partition": payload.partition,
                "collection": payload.collection,
                "title": payload.title,
                "tags": payload.tags,
                "url": page.url,
                "saved_at_utc": datetime.now(timezone.utc).isoformat(),
            }
            receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"[OK] Saved Bilibili draft! Receipt: {receipt_path}")
            return receipt, True
        finally:
            ctx.close()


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
        src = Path(__file__).resolve().parent.parent / "CourseControl" / "src"
        if str(src) not in sys.path:
            sys.path.insert(0, str(src))
        try:
            from course_control.delivery.publish_bundle import record_upload
        except ImportError:
            return
    try:
        record_upload(
            bundle,
            platform,
            reference=str(receipt.get("saved_at_utc") or ""),
            url=str(receipt.get("url") or ""),
            video_sig=str(receipt.get("video_sig") or ""),
        )
    except Exception:  # bookkeeping must never fail an upload
        pass


def main(argv: Optional[List[str]] = None) -> int:
    workspace = get_workspace_root()
    content_root = get_content_root(workspace)
    default_profile = Path(
        os.environ.get("BILIBILI_PROFILE_DIR", content_root / "runtime" / "bilibili_profile")
    )

    parser = argparse.ArgumentParser(description="Upload deliver/<slug> to Bilibili as a draft via Playwright.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--login", action="store_true", help="Open browser to log in and save persistent session")
    mode.add_argument("--lesson", help="Lesson slug under <content_root>/deliver/<slug>")
    mode.add_argument("--deliver-dir", type=Path, help="Explicit path to deliver/<slug> directory")

    parser.add_argument("--video", type=Path, help="Override video file path")
    parser.add_argument("--cover", type=Path, help="Override cover image path")
    parser.add_argument("--collection", help="Optional Bilibili collection (合集) name to add the video to")
    parser.add_argument("--profile-dir", type=Path, default=default_profile)
    parser.add_argument("--headless", action="store_true", help="Run Chromium headless (not recommended for first run)")
    parser.add_argument("--dry-run", action="store_true", help="Validate and print payload without opening browser")
    parser.add_argument("--force", action="store_true", help="Re-upload even if bilibili_draft_receipt.json exists")
    args = parser.parse_args(argv)

    if args.login:
        return run_login(args.profile_dir)

    if args.deliver_dir is not None:
        deliver_dir = args.deliver_dir.resolve()
        slug = deliver_dir.name
    else:
        slug = args.lesson
        deliver_dir = content_root / "deliver" / slug

    payload = build_payload(
        slug=slug,
        deliver_dir=deliver_dir,
        video_override=args.video,
        cover_override=args.cover,
        collection=args.collection,
    )

    if args.dry_run or payload.errors:
        _print_dry_run(payload)
        return 1 if payload.errors else 0

    receipt, uploaded = upload_draft(
        payload=payload,
        profile_dir=args.profile_dir,
        headless=args.headless,
        force=args.force,
    )
    if uploaded:
        _record_bundle_upload(deliver_dir, "bilibili", receipt or {})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
