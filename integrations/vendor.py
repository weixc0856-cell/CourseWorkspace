"""Pinned candidate registry. No production dispatch or approval operation."""
import argparse
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent / 'runtime/vendor'
REG = json.loads((HERE / 'registry.json').read_text('utf8'))
ENV = ROOT / 'creator-qa-env'
PY = ENV / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')


def run(cwd, *args):
    return subprocess.check_output(args, cwd=cwd, encoding='utf8').strip()


def verify(path, spec):
    def git(*args):
        return run(path, 'git', *args)
    if git('rev-parse', 'HEAD') != spec['commit']:
        raise ValueError(f'{path.name}: unexpected HEAD')
    if git('status', '--porcelain', '--untracked-files=all'):
        raise ValueError(f'{path.name}: local changes')
    tracked = set(git('ls-files').splitlines())
    for entry in [spec['license'], *spec['entries'].values()]:
        if entry not in tracked or not (path / entry).is_file():
            raise ValueError(f'{path.name}: missing tracked entry {entry}')
    return len(tracked)


def prepare(path, spec):
    if not path.exists():
        ROOT.mkdir(parents=True, exist_ok=True)
        run(ROOT, 'git', 'clone', '--no-checkout', '--no-tags', '--revision='+spec['commit'],
            'https://github.com/'+spec['repo']+'.git', path.name, '--depth=1')
        run(path, 'git', 'checkout', '--detach', spec['commit'])
    verify(path, spec)
    if path.name == 'explainer-video' and not (path / 'node_modules').exists():
        subprocess.run([shutil.which('npm.cmd' if os.name == 'nt' else 'npm'), 'ci',
                        '--ignore-scripts', '--no-audit', '--no-fund'], cwd=path, check=True)
    if path.name == 'creator-generalist' and not ENV.exists():
        run(ROOT, sys.executable, '-m', 'venv', ENV)
        run(ROOT, PY, '-m', 'pip', 'install', '--only-binary=:all:', 'numpy==2.2.6')


def probe(name, path, spec):
    if name == 'creator-generalist':
        if run(path, PY, '-I', '-c', 'import numpy;print(numpy.__version__)') != '2.2.6':
            raise ValueError('numpy mismatch')
        for binary in ['ffmpeg', 'ffprobe']:
            run(path, binary, '-version')
        for key in ['qa', 'look']:
            run(path, PY, '-I', '-B', spec['entries'][key], '--help')
    elif name == 'explainer-video':
        lock = json.loads((path / 'package-lock.json').read_text())['packages']
        for dep in ['three', 'playwright-core']:
            local = json.loads((path / 'node_modules' / dep / 'package.json').read_text())
            if local['version'] != lock['node_modules/'+dep]['version']:
                raise ValueError('version mismatch: '+dep)
        run(path, 'node', '--input-type=module', '-e',
            "import {renderExplainer} from './core/render/render-video.mjs';"
            "if(typeof renderExplainer!=='function')process.exit(1)")
    elif name == 'travel-animation':
        run(path, 'node', '--input-type=module', '-e',
            "import {easeTrap,easeTrapInv} from './src/timeline.js';"
            "for(const x of [0,.1,.5,.9,1])if(!(Math.abs(easeTrapInv(easeTrap(x))-x)<1e-6))process.exit(1)")
    elif name == 'remotion-maps':
        if any(not (path / e).read_text('utf8').strip() for e in spec['entries'].values()):
            raise ValueError('empty map reference')


def audit(path, spec):
    # Static hints only. Never execute files discovered by this scan.
    patterns = {
        'network': r'https?://|\bfetch\(',
        'clock_or_random': r'Math\.random\(|Date\.now\(|performance\.now\(',
        'process': r'subprocess\.|child_process|os\.system\(',
        'browser_flags': r'--no-sandbox|--disable-web-security',
    }
    hits = {key: [] for key in patterns}
    files = run(path, 'git', 'ls-files', '-z').rstrip('\0').split('\0')
    scanned = 0
    for entry in files:
        if Path(entry).suffix.lower() not in {'.js','.ts','.tsx','.jsx','.mjs','.cjs','.py','.html','.sh','.ps1'}:
            continue
        scanned += 1
        source = (path / entry).read_text('utf8', errors='replace')
        for key, pattern in patterns.items():
            if re.search(pattern, source):
                hits[key].append(entry)
    return dict(commit=spec['commit'], tracked=len(files), scanned=scanned, hints=hits)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['list', 'prepare', 'verify', 'probe', 'catalog', 'audit', 'smoke', 'preview'])
    parser.add_argument('name', nargs='?', choices=list(REG))
    parser.add_argument('--template')
    args = parser.parse_args()
    if args.action == 'preview':
        if args.name or not args.template:
            parser.error('preview requires --template ID')
        args.name = 'explainer-video'
    elif args.template:
        parser.error('template only applies to preview')
    if args.action == "smoke" and args.name:
        parser.error("smoke needs all four candidates")
    reports = {}
    for name, spec in REG.items():
        if args.name and name != args.name:
            continue
        path = ROOT / spec['repo'].split('/')[1]
        if args.action == 'list':
            print(name, spec['mode'], spec['commit'], ','.join(spec['entries']))
            continue
        if args.action == 'prepare':
            prepare(path, spec)
        count = verify(path, spec)
        if args.action == 'audit':
            reports[name] = audit(path, spec)
            continue
        if args.action in ('probe', 'smoke', 'preview'):
            probe(name, path, spec)
        if args.action == 'catalog':
            if name == 'explainer-video':
                for file in sorted(path.glob('styles/*/style.json')):
                    item = json.loads(file.read_text('utf8'))
                    print(item['id'], item.get('station'), item.get('titleEn'))
            else:
                for key, entry in spec['entries'].items():
                    print(name, key, path / entry)
        else:
            print(name, args.action, 'OK', count, 'files; candidate only')
    if args.action == 'preview':
        import tempfile
        if not re.fullmatch('[a-z0-9-]+', args.template):
            parser.error('invalid template ID')
        style = path / 'styles' / args.template
        if not (style / 'demo/index.html').is_file() or json.loads((style/'style.json').read_text('utf8'))['id'] != args.template:
            parser.error('unknown demo')
        folder = Path(tempfile.mkdtemp(dir=ROOT.parent, prefix='preview-'+args.template+'-'))
        (folder / 'PREVIEW_ONLY').write_text(args.template, encoding='utf8')
        print(folder, flush=True)
        subprocess.run(['node', HERE/'render-check.mjs', folder, args.template], cwd=folder, timeout=90, check=True)
        frames = run(folder, 'ffprobe','-v','error','-select_streams','v:0','-count_frames','-show_entries','stream=nb_read_frames','-of','csv=p=0','check.mp4')
        if frames != '12':
            raise ValueError('unexpected frame count')
        print('Preview only: 12 frames')
    if args.action == 'smoke':
        from smoke import check
        check()
    if reports:
        print(json.dumps(reports, indent=2))


if __name__ == '__main__':
    main()
