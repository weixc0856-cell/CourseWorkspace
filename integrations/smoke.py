"""One synthetic end-to-end check. Does not read course material."""
import json
import subprocess
import tempfile

from pathlib import Path
from uuid import uuid4

from fixture_qc import TRAJECTORY, measure
from vendor import HERE, ROOT, PY, REG


def check():
    base = ROOT.parent / "pipeline-reports"
    base.mkdir(exist_ok=True)
    report = base / ("fixture-" + uuid4().hex + ".json")
    with tempfile.TemporaryDirectory(dir=ROOT.parent, prefix="smoke-") as temp:
        run_fixture(Path(temp), report)
    print(report)


def run_fixture(folder, output):
    def execute(*args):
        return subprocess.check_output(args, cwd=folder, timeout=90)
    execute('node', HERE / 'render-check.mjs', folder)
    video = folder / 'check.mp4'
    result = measure(video, TRAJECTORY)
    centers = result["centers"]
    execute('ffmpeg','-v','error','-i',video,'-frames:v','1','first.png')
    spec = REG['creator-generalist']
    execute(PY,'-I','-B',ROOT/'creator-generalist'/spec['entries']['look'],
            '--style','first.png',video,'--fps','4','--json','look.json')
    rows = json.loads((folder/'look.json').read_text('utf8'))['frames']
    if len(rows) != 4 or any(row['problems'] for row in rows):
        raise ValueError('Look check failed')
    report = dict(release=False, decoded_sha256=result["decoded_sha256"], positions=centers,look_samples=len(rows),versions={k:v['commit'] for k,v in REG.items()})
    output.write_text(json.dumps(report,indent=2),'utf8')
    print('Technical pass', centers, len(rows), 'look samples')
