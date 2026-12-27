"""Repeatable transport comparison, not an episode render or approval."""
from fixture_qc import TRAJECTORY, measure
import json
from pathlib import Path
import subprocess
import tempfile
from time import monotonic

from vendor import HERE, REG, ROOT, verify

ENGINES = ("explainer", "motion_canvas", "code_video")


def compare():
    for spec in REG.values():
        verify(ROOT / spec["repo"].split("/")[1], spec)
    reports = ROOT.parent / "pipeline-reports"
    reports.mkdir(exist_ok=True)
    from uuid import uuid4
    report = reports / ("compare-" + uuid4().hex + ".json")
    print(report, flush=True)
    work = tempfile.TemporaryDirectory(dir=ROOT.parent, prefix="engine-comparison-")
    base = Path(work.name)
    result = dict(release=False, ok=False, runs=[], versions={k:v["commit"] for k,v in REG.items()})
    try:
        for repeat in range(2):
            out = base / str(repeat)
            out.mkdir()
            for engine in ENGINES:
                row = dict(engine=engine, repeat=repeat)
                result["runs"].append(row)
                start = monotonic()
                if engine == "explainer":
                    script, video, extra = "render-check.mjs", "check.mp4", []
                else:
                    script, video, extra = "compare.mjs", engine+".mp4", [engine]
                with (out / (engine+".log")).open("wb") as log:
                    subprocess.run(["node", HERE/script, *extra, out], cwd=out, check=True,
                                   stdout=log, stderr=subprocess.STDOUT, timeout=90)
                row["elapsed_s"] = round(monotonic()-start, 3)
                positions = json.loads((out/"positions.json").read_text("utf8"))
                if positions != TRAJECTORY:
                    raise ValueError("Trajectory changed")
                result["trajectory"] = positions
                row.update(measure(out/video, positions))
                print(engine, repeat, row["elapsed_s"], row["centers"], flush=True)
        for a,b in zip(result["runs"][:3],result["runs"][3:]):
            if a["decoded_sha256"] != b["decoded_sha256"]:
                raise ValueError("Decoded frame drift: "+a["engine"])
        result["ok"] = True
    except Exception as error:
        result["error"] = str(error)
        raise
    finally:
        if not result["ok"]:
            result["diagnostics"] = {str(f.relative_to(base)): f.read_text("utf8", errors="replace")[-1500:]
                                     for f in base.glob("*/*.log")}
        report.write_text(json.dumps(result, indent=2), "utf8")
        work.cleanup()


if __name__ == "__main__":
    compare()
