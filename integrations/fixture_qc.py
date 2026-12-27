"""Shared checks for the synthetic transport fixture only."""
from hashlib import sha256
import json
import subprocess

TRAJECTORY = [100, 130, 205, 284, 362, 441, 519, 598, 676, 755, 830, 860]


def measure(video, expected):
    def execute(*cmd):
        return subprocess.check_output(cmd, timeout=40)
    info = json.loads(execute("ffprobe", "-v", "error", "-select_streams", "v:0",
                              "-show_entries", "stream=width,height,r_frame_rate", "-of", "json", video))
    stream = info["streams"][0]
    if (stream["width"], stream["height"], stream["r_frame_rate"]) != (960, 540, "12/1"):
        raise ValueError(stream)
    rgb = execute("ffmpeg", "-v", "error", "-i", video, "-fps_mode", "passthrough",
                  "-pix_fmt", "rgb24", "-f", "rawvideo", "-")
    size = 960 * 540 * 3
    if len(rgb) != 12 * size or len(expected) != 12:
        raise ValueError("Frame count mismatch")
    centers = []
    for i, target in enumerate(expected):
        offset = size*i + 270*960*3
        xs = [x for x in range(960) if rgb[offset+3*x] > 200]
        if not 38 <= len(xs) <= 42:
            raise ValueError(f"Marker missing or distorted at frame {i}")
        centers.append(round(sum(xs)/len(xs)))
        if abs(centers[-1]-target) > 2:
            raise ValueError(f"Frame {i}: {centers[-1]} instead of {target}")
    return dict(centers=centers, decoded_sha256=sha256(rgb).hexdigest(), bytes=video.stat().st_size)
