"""Assemble dynamic 1080p 30fps MP4 videos for pilot-cross-draft.

Combines Playwright-captured slide shots (1920x1080), 0.5s slide-to-slide crossfades,
and 30fps Lagrangian animated flow-field MP4 overlays on Slides 02 and 06,
plus synchronized short-segment Chinese subtitles (.zh.srt and .ass).
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from PIL import Image

from resolve_paths import get_content_root

CONTENT_ROOT = get_content_root()
LESSON_SLUG = sys.argv[1] if len(sys.argv) > 1 else "pilot-cross-draft"
BUILD_DIR = CONTENT_ROOT / "build" / LESSON_SLUG
DELIVER_DIR = CONTENT_ROOT / "deliver" / LESSON_SLUG
DELIVER_DIR.mkdir(parents=True, exist_ok=True)

META_PATH = BUILD_DIR / "audio" / "timeline_metadata.json"
NARRATION_PATH = BUILD_DIR / "narration-for-tts.json"
AUDIO_PATH = BUILD_DIR / "audio" / "narration_full.wav"
FINAL_DIR = BUILD_DIR / "final"
CLIPS_DIR = FINAL_DIR / "clips"
TRANS_DIR = BUILD_DIR / "transitions"
SUB_DIR = BUILD_DIR / "subtitles"
for d in (FINAL_DIR, CLIPS_DIR, TRANS_DIR, SUB_DIR):
    d.mkdir(parents=True, exist_ok=True)

FPS = 30
TRANS_FRAMES = 15  # 0.5s at 30fps

# Exact DOM bounding boxes (1920x1080) with object-fit: contain for 1536x912 MP4 inside 797x613
# Scaled size: 797 x 473 (even height 474 for clean yuv420p), centered vertically at y = 248 + (613 - 474)//2 = 317
DYNAMIC_OVERLAYS: dict[str, list[tuple[str, int, int, int, int]]] = {
    "shot-02-step-1": [
        ("assets/case_a_straight.mp4", 119, 317, 797, 474),
    ],
    "shot-02-step-2": [
        ("assets/case_a_straight.mp4", 119, 317, 797, 474),
        ("assets/case_b_flat.mp4", 1004, 317, 797, 474),
    ],
    "shot-06-step-1": [
        ("assets/case_c_offset.mp4", 119, 317, 797, 474),
    ],
    "shot-06-step-2": [
        ("assets/case_c_offset.mp4", 119, 317, 797, 474),
        ("assets/case_b_flat.mp4", 1004, 317, 797, 474),
    ],
}


def format_srt_time(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h, r = divmod(ms, 3600000)
    m, r = divmod(r, 60000)
    s, ms = divmod(r, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def format_ass_time(seconds: float) -> str:
    cs = int(round(seconds * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def split_zh_clauses(text: str, max_chars: int = 24) -> list[str]:
    """Split Chinese narration into clean 1-line subtitle cues at punctuation."""
    parts = [p.strip() for p in re.split(r"(?<=[，。；：！？])", text) if p.strip()]
    merged: list[str] = []
    buf = ""
    for p in parts:
        # Strip trailing comma/period for cleaner subtitle display, keep quotes/colons
        clean_p = p.rstrip("，。；")
        if not clean_p:
            continue
        if buf and len(buf) + 1 + len(clean_p) <= max_chars:
            buf = f"{buf}，{clean_p}"
        else:
            if buf:
                merged.append(buf)
            buf = clean_p
    if buf:
        merged.append(buf)

    # Further split any unusually long clause without punctuation
    final_cues: list[str] = []
    for c in merged:
        if len(c) <= max_chars + 4:
            final_cues.append(c)
        else:
            mid = len(c) // 2
            final_cues.append(c[:mid])
            final_cues.append(c[mid:])
    return final_cues or [text]


def generate_subtitles(shots: list[dict]) -> Path:
    """Generate .zh.srt and .ass from narration-for-tts.json + timeline_metadata.json."""
    nar_data = json.loads(NARRATION_PATH.read_text(encoding="utf-8"))
    segments = nar_data["segments"] if isinstance(nar_data, dict) else nar_data
    seg_by_key = {
        (int(s.get("slide_index", s.get("slide"))), int(s.get("step_index", s.get("step")))): s
        for s in segments
    }

    cues: list[dict] = []
    for shot in shots:
        key = (int(shot["slide"]), int(shot["step"]))
        seg = seg_by_key.get(key, {})
        text = seg.get("tts_text") or shot.get("zh") or ""
        clauses = split_zh_clauses(text, max_chars=24)

        t0 = float(shot["start_time_s"])
        t1 = float(shot["end_time_s"])
        span = t1 - t0
        weights = [max(1, len(c)) for c in clauses]
        total_w = sum(weights)

        cur = t0
        for idx, (clause, w) in enumerate(zip(clauses, weights)):
            dur = span * (w / total_w)
            nxt = t1 if idx == len(clauses) - 1 else cur + dur
            cues.append({
                "index": len(cues) + 1,
                "start_s": cur,
                "end_s": nxt,
                "zh": clause,
            })
            cur = nxt

    srt_zh = SUB_DIR / f"{LESSON_SLUG}.zh.srt"
    with open(srt_zh, "w", encoding="utf-8") as f:
        for c in cues:
            f.write(f"{c['index']}\n")
            f.write(f"{format_srt_time(c['start_s'])} --> {format_srt_time(c['end_s'])}\n")
            f.write(f"{c['zh']}\n\n")

    ass_path = SUB_DIR / f"{LESSON_SLUG}.ass"
    ass_lines = [
        "[Script Info]",
        "ScriptType: v4.00+",
        "PlayResX: 1920",
        "PlayResY: 1080",
        "WrapStyle: 0",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        "Style: Default,Microsoft YaHei,36,&H00FFFFFF,&H000000FF,&H00181A19,&H90000000,-1,0,0,0,100,100,0,0,1,2.2,1.0,2,80,80,56,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    for c in cues:
        ass_lines.append(
            f"Dialogue: 0,{format_ass_time(c['start_s'])},{format_ass_time(c['end_s'])},Default,,0,0,0,,{c['zh']}"
        )
    ass_path.write_text("\n".join(ass_lines) + "\n", encoding="utf-8")

    shutil.copy2(srt_zh, DELIVER_DIR / f"{LESSON_SLUG}.zh.srt")
    shutil.copy2(ass_path, DELIVER_DIR / f"{LESSON_SLUG}.ass")
    print(f"[Subtitles] Generated {len(cues)} cues -> {srt_zh.name}, {ass_path.name}")
    return ass_path


def run_ffmpeg(args: list[str], label: str) -> None:
    res = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg failed ({label}): {res.stderr}")


def render_static_clip(img_path: Path, frames: int, out_mp4: Path) -> None:
    dur = frames / FPS
    run_ffmpeg(
        [
            "-loop", "1", "-framerate", str(FPS), "-i", str(img_path),
            "-t", f"{dur:.6f}",
            "-vf", "fps=30,format=yuv420p",
            "-c:v", "libx264", "-preset", "fast", "-crf", "16",
            "-an", str(out_mp4),
        ],
        out_mp4.name,
    )


def render_dynamic_clip(img_path: Path, overlays: list[tuple[str, int, int, int, int]], frames: int, out_mp4: Path) -> None:
    dur = frames / FPS
    cmd = ["-loop", "1", "-framerate", str(FPS), "-i", str(img_path)]
    filter_parts = ["[0:v]fps=30,format=yuv420p[bg]"]
    last_label = "[bg]"

    for idx, (rel_mp4, x, y, w, h) in enumerate(overlays, start=1):
        mp4_path = BUILD_DIR / rel_mp4
        cmd.extend(["-stream_loop", "-1", "-i", str(mp4_path)])
        scaled = f"[ov{idx}]"
        out_lbl = f"[v{idx}]"
        filter_parts.append(f"[{idx}:v]fps=30,scale={w}:{h}:flags=lanczos{scaled}")
        filter_parts.append(f"{last_label}{scaled}overlay={x}:{y}:shortest=1{out_lbl}")
        last_label = out_lbl

    cmd.extend([
        "-filter_complex", ";".join(filter_parts),
        "-map", last_label,
        "-t", f"{dur:.6f}",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-preset", "fast", "-crf", "16",
        "-an", str(out_mp4),
    ])
    run_ffmpeg(cmd, out_mp4.name)


def render_transition_clip(curr_img: Path, next_img: Path, prefix: str, out_mp4: Path) -> None:
    frame_paths: list[Path] = []
    im_curr = Image.open(curr_img).convert("RGB")
    im_next = Image.open(next_img).convert("RGB")
    for k in range(TRANS_FRAMES):
        fp = TRANS_DIR / f"{prefix}_{k:02d}.png"
        if not fp.exists():
            alpha = (k + 1) / (TRANS_FRAMES + 1)
            Image.blend(im_curr, im_next, alpha).save(fp)
        frame_paths.append(fp)

    concat_trans = TRANS_DIR / f"{prefix}_concat.txt"
    frame_dur = 1.0 / FPS
    lines = []
    for fp in frame_paths:
        lines.append(f"file '{str(fp.resolve()).replace(chr(92), '/')}'")
        lines.append(f"duration {frame_dur:.6f}")
    lines.append(f"file '{str(frame_paths[-1].resolve()).replace(chr(92), '/')}'")
    concat_trans.write_text("\n".join(lines) + "\n", encoding="utf-8")

    run_ffmpeg(
        [
            "-f", "concat", "-safe", "0", "-i", str(concat_trans),
            "-vf", "fps=30,format=yuv420p",
            "-frames:v", str(TRANS_FRAMES),
            "-c:v", "libx264", "-preset", "fast", "-crf", "16",
            "-an", str(out_mp4),
        ],
        out_mp4.name,
    )


def main() -> None:
    t_start = time.time()
    meta = json.loads(META_PATH.read_text(encoding="utf-8"))
    shots: list[dict] = meta["shots"]
    total_dur = float(meta["current_duration_s"])

    ass_path = generate_subtitles(shots)

    clip_paths: list[Path] = []
    cur_t = 0.0
    cur_frame = 0

    # 1. Lead-in (0.60s)
    lead_in = float(shots[0]["start_time_s"])
    if lead_in > 0.01:
        cur_t += lead_in
        target_frame = round(cur_t * FPS)
        frames = target_frame - cur_frame
        cur_frame = target_frame
        clip = CLIPS_DIR / "000_leadin.mp4"
        render_static_clip(BUILD_DIR / shots[0]["image_file"], frames, clip)
        clip_paths.append(clip)

    # 2. All shots + slide transitions with cumulative frame rounding (zero drift)
    for i, shot in enumerate(shots):
        shot_id = shot["shot_id"]
        img_path = BUILD_DIR / shot["image_file"]
        dur = float(shot["shot_duration_s"])
        has_trans = (i < len(shots) - 1) and (shots[i]["slide"] != shots[i + 1]["slide"])

        if has_trans:
            cur_t += max(0.1, dur - (TRANS_FRAMES / FPS))
            target_frame = round(cur_t * FPS)
            hold_frames = max(1, target_frame - cur_frame)
            cur_frame = target_frame
        else:
            cur_t += dur
            target_frame = round(cur_t * FPS)
            hold_frames = max(1, target_frame - cur_frame)
            cur_frame = target_frame

        clip = CLIPS_DIR / f"{i + 1:03d}_{shot_id}.mp4"
        if shot_id in DYNAMIC_OVERLAYS:
            print(f"[Dynamic] {shot_id}: {hold_frames} frames ({hold_frames / FPS:.2f}s) with {len(DYNAMIC_OVERLAYS[shot_id])} MP4 overlay(s)")
            render_dynamic_clip(img_path, DYNAMIC_OVERLAYS[shot_id], hold_frames, clip)
        else:
            print(f"[Static ] {shot_id}: {hold_frames} frames ({hold_frames / FPS:.2f}s)")
            render_static_clip(img_path, hold_frames, clip)
        clip_paths.append(clip)

        if has_trans:
            cur_t += TRANS_FRAMES / FPS
            cur_frame += TRANS_FRAMES
            prefix = f"trans_s{shots[i]['slide']:02d}_to_s{shots[i + 1]['slide']:02d}"
            t_clip = CLIPS_DIR / f"{i + 1:03d}_{prefix}.mp4"
            render_transition_clip(img_path, BUILD_DIR / shots[i + 1]["image_file"], prefix, t_clip)
            clip_paths.append(t_clip)

    # Pad any tiny rounding tail to match total_dur
    target_total_frames = round(total_dur * FPS)
    if cur_frame < target_total_frames:
        tail_frames = target_total_frames - cur_frame
        tail_clip = CLIPS_DIR / "999_tail.mp4"
        render_static_clip(BUILD_DIR / shots[-1]["image_file"], tail_frames, tail_clip)
        clip_paths.append(tail_clip)
        cur_frame += tail_frames

    print(f"[Timeline] Total video frames: {cur_frame} ({cur_frame / FPS:.2f}s) vs audio {total_dur:.2f}s")

    # 3. Concat lossless video stream + mux AAC audio -> Clean MP4
    concat_file = FINAL_DIR / "dynamic_concat.txt"
    concat_file.write_text(
        "\n".join(f"file '{str(p.resolve()).replace(chr(92), '/')}'" for p in clip_paths) + "\n",
        encoding="utf-8",
    )

    clean_build = FINAL_DIR / f"{LESSON_SLUG}-clean.mp4"
    print("[Mux] Building clean MP4...")
    run_ffmpeg(
        [
            "-f", "concat", "-safe", "0", "-i", str(concat_file),
            "-i", str(AUDIO_PATH),
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "320k",
            "-shortest",
            str(clean_build),
        ],
        "clean_mux",
    )
    clean_deliver = DELIVER_DIR / f"{LESSON_SLUG}-clean.mp4"
    shutil.copy2(clean_build, clean_deliver)

    # 4. Burn ASS subtitles -> Hardsubbed MP4
    subbed_build = FINAL_DIR / f"{LESSON_SLUG}.mp4"
    ass_escaped = str(ass_path.resolve()).replace("\\", "/").replace(":", "\\:")
    print("[Subbed] Burning ASS subtitles into 1080p MP4...")
    run_ffmpeg(
        [
            "-i", str(clean_build),
            "-vf", f"fps=30,ass='{ass_escaped}'",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30",
            "-preset", "medium", "-crf", "18",
            "-c:a", "copy",
            str(subbed_build),
        ],
        "hardsub_encode",
    )
    subbed_deliver = DELIVER_DIR / f"{LESSON_SLUG}.mp4"
    shutil.copy2(subbed_build, subbed_deliver)

    print(f"[Done] Rendered in {time.time() - t_start:.1f}s")
    print(f"  Clean : {clean_deliver} ({clean_deliver.stat().st_size / (1024*1024):.2f} MB)")
    print(f"  Subbed: {subbed_deliver} ({subbed_deliver.stat().st_size / (1024*1024):.2f} MB)")


if __name__ == "__main__":
    main()
