"""Stage an internal documentary review under the content-root delivery contract."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import zipfile

WORK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WORK / 'CourseControl/src'))
from course_control.platform.workspace_layout import content_root, series_output

NAMES = {'clean.mp4': 'master.mp4', 'en.burned.mp4': 'captioned.mp4',
         'en.srt': 'subtitles.srt', 'en.vtt': 'subtitles.vtt'}


def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def package(root, slug, episode, version):
    if not (re.fullmatch('[a-z0-9]+(-[a-z0-9]+)*', slug)
            and re.fullmatch('EP[0-9]+', episode) and re.fullmatch('v[0-9]+', version)):
        raise ValueError('Invalid slug, episode or version')
    base = series_output(root, 'build', slug, 'economic-stories') / ('distribution-' + version)
    source = base / episode
    dest = series_output(root, 'deliver', slug, 'economic-stories')
    if not source.resolve().is_relative_to(root.resolve() / 'build') or dest.exists() or dest.is_symlink():
        raise ValueError('Missing safe staging location or delivery already exists')
    if not dest.resolve().is_relative_to(root.resolve() / 'deliver'):
        raise ValueError('Unsafe delivery location')
    names = {episode + '.' + old: 'final/' + new for old, new in NAMES.items()}
    names['QA.json'] = 'evidence/media-qc.json'
    checks = {}
    for line in (source / 'SHA256SUMS.txt').read_text('utf8').splitlines():
        sha, name = line.split('  ', 1)
        if not name or Path(name).anchor or '..' in Path(name).parts or ':' in name:
            raise ValueError(name)
        p = source / name
        if not p.resolve().is_relative_to(source.resolve()) or digest(p) != sha:
            raise ValueError(name)
        checks[name] = sha
    if not set(names).union({'index.html', 'docs/CHECKLIST.md'}) <= checks.keys():
        raise ValueError('Incomplete delivery')
    import tempfile
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=base) as temp:
        out = Path(temp) / slug
        for name in checks:
            target = out / names.get(name, name)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source / name, target)
            if digest(target) != checks[name]:
                raise ValueError(name)
        index = out / 'index.html'
        html = index.read_text('utf8')
        for old, new in names.items():
            html = html.replace(old, new)
        index.write_text(html.replace('en.burned', 'captioned').replace('clean 加', 'master 加').replace('clean 并', 'master 并'), 'utf8')
        shutil.copyfile(out/'docs/CHECKLIST.md', out/'delivery-checklist.md')
        def save(name, data):
            p = out/name
            p.parent.mkdir(exist_ok=True)
            p.write_text(json.dumps(data, ensure_ascii=False, indent=2), 'utf8')
        meta = dict(slug=slug, episode=episode, version=version, status='internal_review', release=False)
        save('metadata.json', meta)
        save('review/review.json', dict(meta, author_review='pending'))
        save('review/decisions.json', [])
        save('narration.meta.json', dict(recorded=False, language='en', timing='docs/voice-plan.json'))
        save('build-report.json', dict(meta, source_checksums=len(checks), media_qc='evidence/media-qc.json',
                                      rights='pending', verdict='review_only'))
        entries = [dict(path=p.relative_to(out).as_posix(), bytes=p.stat().st_size, sha256=digest(p))
                   for p in sorted(out.rglob('*')) if p.is_file()]
        save('manifest.json', dict(meta, files=entries))
        (out/'SHA256SUMS.txt').write_text(''.join(f"{x['sha256']}  {x['path']}\n" for x in entries)
                                         + digest(out/'manifest.json')+'  manifest.json\n','utf8')
        archive = Path(temp)/f'{episode}-{version}-review.zip'
        with zipfile.ZipFile(archive,'w') as z:
            for p in out.rglob('*'):
                if p.is_file():
                    z.write(p,p.relative_to(temp))
        with zipfile.ZipFile(archive) as z:
            if z.testzip():
                raise ValueError('ZIP CRC failure')
        archive.rename(out/archive.name)
        out.rename(dest)
    print(dest)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ('slug', 'episode', 'version'):
        cli.add_argument(key)
    args = cli.parse_args()
    package(content_root(WORK), **vars(args))
