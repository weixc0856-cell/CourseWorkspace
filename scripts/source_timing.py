"""Exact timing for editorial metadata. Frame intervals are half-open."""
from fractions import Fraction
import math


def positive(value):
    if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
        raise ValueError("expected positive finite speed or fps")
    return Fraction(str(value))


def consumed(frames, fps, timing):
    """Return source seconds consumed, excluding explicitly held tail frames."""
    if type(frames) is not int or frames <= 0 or not isinstance(timing, dict):
        raise ValueError("invalid timing contract")
    if set(timing) - {"rate", "curve", "hold_frames"}:
        raise ValueError("unknown timing field")
    hold = timing.get("hold_frames", 0)
    if type(hold) is not int or not 0 <= hold < frames:
        raise ValueError("invalid hold")
    live = frames - hold
    if ("rate" in timing) == ("curve" in timing):
        raise ValueError("provide exactly one rate or curve")
    if "rate" in timing:
        return live * positive(timing["rate"]) / positive(fps)
    points = timing["curve"]
    if not isinstance(points, list) or len(points) < 2:
        raise ValueError("incomplete curve")
    area = Fraction(0)
    last = None
    for pair in points:
        if not isinstance(pair, list) or len(pair) != 2 or type(pair[0]) is not int:
            raise ValueError("expected [relative frame, speed]")
        frame, speed = pair[0], positive(pair[1])
        if last is None:
            if frame != 0:
                raise ValueError("curve must start at zero")
        else:
            if frame <= last:
                raise ValueError("non-increasing curve")
            area += (speed + previous) * (frame - last) / 2
        last, previous = frame, speed
    if last != live:
        raise ValueError("curve must end before hold")
    return area / positive(fps)
