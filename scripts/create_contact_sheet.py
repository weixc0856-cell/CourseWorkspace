"""Assembles captured slide screenshots into a single Slide Contact Sheet (4x3 grid).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from PIL import Image, ImageDraw

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
if str(WORKSPACE_ROOT) not in sys.path:
    sys.path.insert(0, str(WORKSPACE_ROOT))

from scripts.resolve_paths import get_content_root


def make_contact_sheet(lesson: str = "t1-01-why-aerodynamics"):
    slides_dir = get_content_root(WORKSPACE_ROOT) / "build" / lesson / "slides"
    output_sheet = slides_dir / "slide-contact-sheet.png"
    slide_files = sorted(list(slides_dir.glob("slide-[0-9][0-9][0-9].png")))
    if not slide_files:
        print("[Error] No slide PNGs found in", slides_dir)
        return

    print(f"[Assembly] Found {len(slide_files)} slide images.")

    cols = 4
    rows = max(1, (len(slide_files) + cols - 1) // cols)

    thumb_w = 960
    thumb_h = 540
    padding = 24
    header_h = 70

    sheet_w = cols * thumb_w + (cols + 1) * padding
    sheet_h = rows * thumb_h + (rows + 1) * padding + header_h

    sheet = Image.new("RGB", (sheet_w, sheet_h), color="#FAF9F6")
    draw = ImageDraw.Draw(sheet)

    title_text = f"{lesson} Slide Contact Sheet · {len(slide_files)}-Slide Master Review"
    draw.text((padding, 22), title_text, fill="#252A31")

    for idx, f in enumerate(slide_files):
        r = idx // cols
        c = idx % cols

        x = padding + c * (thumb_w + padding)
        y = header_h + padding + r * (thumb_h + padding)

        with Image.open(f) as img:
            thumb = img.resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
            sheet.paste(thumb, (x, y))

        draw.rectangle([x, y, x + thumb_w, y + thumb_h], outline="#E3E0D7", width=2)

    sheet.save(output_sheet, quality=95)
    print(f"[Done] Generated Slide Contact Sheet: {output_sheet}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Assemble slide screenshots into a contact sheet.")
    parser.add_argument("--lesson", default="t1-01-why-aerodynamics", help="Lesson slug")
    args = parser.parse_args()
    make_contact_sheet(args.lesson)
