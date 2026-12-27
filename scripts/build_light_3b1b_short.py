"""Reusable Build & Packaging Pipeline for Light-Mode 3B1B 9:16 Shorts.

Automates the 4-step SOP:
  1. Generate borderless bilingual ASS (BorderStyle=1, #71717A EN + #18181B ZH)
     from build/<slug>/audio/timeline_metadata.json
  2. Render 1080x1920 30fps Manim scene to build/<slug>/media
  3. Mix narration_full.wav + ducked BGM (-24 dB) -> deliver/<slug>/<slug>-clean.mp4
  4. Burn borderless bilingual ASS -> deliver/<slug>/<slug>-final.mp4

Usage:
  python scripts/build_light_3b1b_short.py --slug ep02-cpu-vs-gpu `
    --scene-file content_data/engines/manim/ai-physics-system-engineering/ep02_cpu_vs_gpu.py `
    --scene-class EP02CpuVsGpuScene --bgm path/to/music.wav
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
from resolve_paths import get_content_root

CONTENT_ROOT = get_content_root()
MANIM_PROJECT = WORKSPACE_ROOT / "ManimSandbox"


def fmt_ass_time(seconds: float) -> str:
    cs = int(round(seconds * 100))
    h, r = divmod(cs, 360000)
    m, r = divmod(r, 6000)
    sec, cs = divmod(r, 100)
    return f"{h}:{m:02d}:{sec:02d}.{cs:02d}"


def _cjk_units(s: str) -> float:
    units = 0.0
    for ch in s:
        if ord(ch) > 127 and ch not in "·":
            units += 1.0
        else:
            units += 0.56
    return units


def wrap_zh_ass(zh: str, max_units: float = 23.5) -> str:
    """Wrap long Chinese subtitle lines with \\N while keeping ASCII/units intact."""
    if "\\N" in zh or "\n" in zh:
        return zh.replace("\n", "\\N")
    if _cjk_units(zh) <= max_units:
        return zh

    # Tokenize into indivisible chunks: ASCII runs (with internal spaces like 3.35 TB/s),
    # or single CJK characters; attach trailing closing punctuation and leading opening quotes.
    import re
    raw_tokens = re.findall(r"[A-Za-z0-9]+(?:[.\-/×·\u00a0 ][A-Za-z0-9%]+)*|——|.", zh)
    tokens: list[str] = []
    closing_punct = set("，。、；：！？）》」”’,.!?;:)")
    opening_punct = set("（《「“‘(")
    carry = ""
    for tok in raw_tokens:
        if carry:
            tok = carry + tok
            carry = ""
        if tok in opening_punct:
            carry = tok
            continue
        if tok in closing_punct and tokens:
            tokens[-1] += tok
        else:
            tokens.append(tok)
    if carry:
        if tokens:
            tokens[-1] += carry
        else:
            tokens.append(carry)

    # Prefer balanced split at clause punctuation if total fits in 2 lines
    total = _cjk_units(zh)
    if total <= max_units * 2.0:
        best_idx = -1
        best_score = 1e9
        acc = ""
        for i, tok in enumerate(tokens[:-1]):
            acc += tok
            u1 = _cjk_units(acc)
            u2 = total - u1
            if u1 <= max_units and u2 <= max_units:
                is_punct = tok[-1] in "，；：、。！？—"
                balance = abs(u1 - u2)
                score = balance - (8.0 if is_punct else 0.0)
                if score < best_score:
                    best_score = score
                    best_idx = i
        if best_idx != -1:
            left = "".join(tokens[: best_idx + 1]).strip()
            right = "".join(tokens[best_idx + 1 :]).strip()
            return f"{left}\\N{right}"

    # Greedy fallback for 2+ lines
    lines: list[str] = []
    cur = ""
    for tok in tokens:
        if cur and _cjk_units(cur + tok) > max_units:
            lines.append(cur.strip())
            cur = tok.lstrip()
        else:
            cur += tok
    if cur:
        lines.append(cur.strip())
    return "\\N".join(lines)


def write_borderless_bilingual_ass(meta_path: Path, ass_out: Path) -> float:
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    header = (
        "[Script Info]\n"
        f"Title: {ass_out.stem}\n"
        "ScriptType: v4.00+\n"
        "PlayResX: 1080\n"
        "PlayResY: 1920\n"
        "WrapStyle: 0\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, "
        "BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, "
        "BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        "Style: Bilingual,Microsoft YaHei,42,&H001B1818,&H001B1818,&H00F2F6F7,&H00000000,"
        "-1,0,0,0,100,100,0,0,1,3.0,0,2,56,56,120,1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    events = []
    for sh in meta["shots"]:
        st = fmt_ass_time(sh["start_time_s"])
        ed = fmt_ass_time(sh["end_time_s"])
        en = sh["en"]
        zh = wrap_zh_ass(sh["zh"])
        events.append(
            f"Dialogue: 0,{st},{ed},Bilingual,,0,0,0,,"
            f"{{\\fs30\\c&H7A7171&\\b0}}{en}\\N{{\\fs38\\c&H1B1818&\\b1}}{zh}"
        )
    ass_out.parent.mkdir(parents=True, exist_ok=True)
    ass_out.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
    return float(meta["current_duration_s"])


def find_rendered_mp4(media_dir: Path, scene_class: str) -> Path:
    candidates = list(media_dir.glob(f"videos/**/1920p30/{scene_class}.mp4"))
    if not candidates:
        raise FileNotFoundError(f"Rendered MP4 for {scene_class} not found in {media_dir}")
    return max(candidates, key=lambda p: p.stat().st_mtime)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Light-Mode 3B1B 9:16 short")
    parser.add_argument("--slug", required=True)
    parser.add_argument("--scene-file", required=True)
    parser.add_argument("--scene-class", required=True)
    parser.add_argument("--bgm", required=True, type=Path)
    parser.add_argument("--skip-render", action="store_true")
    args = parser.parse_args()

    build_dir = CONTENT_ROOT / "build" / args.slug
    deliver_dir = CONTENT_ROOT / "deliver" / args.slug
    deliver_dir.mkdir(parents=True, exist_ok=True)

    meta_path = build_dir / "audio" / "timeline_metadata.json"
    nar_wav = build_dir / "audio" / "narration_full.wav"
    if not meta_path.exists() or not nar_wav.exists():
        raise FileNotFoundError(f"Run synth_offline_voxcpm.py {args.slug} first!")

    ass_path = deliver_dir / f"{args.slug}-bilingual.ass"
    total_dur = write_borderless_bilingual_ass(meta_path, ass_path)
    print(f"[1/4] Wrote borderless bilingual ASS ({total_dur:.2f}s): {ass_path}")

    media_dir = build_dir / "media"
    if not args.skip_render:
        print(f"[2/4] Rendering 1080x1920 Manim scene {args.scene_class}...")
        subprocess.run(
            [
                "uv", "run", "--locked", "--project", str(MANIM_PROJECT), "python",
                "-m",
                "manim",
                "render",
                "-r",
                "1080,1920",
                "--fps",
                "30",
                "--media_dir",
                str(media_dir),
                args.scene_file,
                args.scene_class,
            ],
            check=True,
        )

    raw_mp4 = find_rendered_mp4(media_dir, args.scene_class)
    clean_mp4 = deliver_dir / f"{args.slug}-clean.mp4"
    final_mp4 = deliver_dir / f"{args.slug}-final.mp4"

    fade_out_st = max(1.0, total_dur - 3.6)
    print(f"[3/4] Mixing narration + BGM -> {clean_mp4.name}")
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(raw_mp4),
            "-i", str(nar_wav),
            "-stream_loop", "-1", "-i", str(args.bgm),
            "-filter_complex",
            f"[1:a]aresample=48000,loudnorm=I=-16:TP=-1.5:LRA=11[nar];"
            f"[2:a]aresample=48000,volume=-24dB,afade=t=in:st=0:d=1.5,afade=t=out:st={fade_out_st:.2f}:d=3.6[bgm];"
            "[nar][bgm]amix=inputs=2:duration=first:dropout_transition=2[aout]",
            "-map", "0:v", "-map", "[aout]",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
            "-shortest", str(clean_mp4),
        ],
        check=True,
    )

    ass_rel = ass_path.as_posix().replace(":", "\\:")
    print(f"[4/4] Burning borderless bilingual ASS -> {final_mp4.name}")
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(clean_mp4),
            "-vf", f"subtitles='{ass_rel}'",
            "-c:v", "libx264", "-crf", "18", "-preset", "medium",
            "-c:a", "copy", str(final_mp4),
        ],
        check=True,
    )
    print(f"[DONE] Clean: {clean_mp4}\n[DONE] Final: {final_mp4}")


if __name__ == "__main__":
    main()
