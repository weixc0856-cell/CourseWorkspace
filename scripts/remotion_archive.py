"""Pack, verify or restore only the six retired local Remotion trials."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'RemotionStudio/runtime'
STORE = ROOT / 'runtime/maintenance'
ZIP = STORE / 'legacy-remotion.zip'
INDEX = STORE / 'legacy-remotion.json'
GROUPS = ('coffee-film', 'market', 'market2', 'market3', 'press', 'press-doc')


def digest(stream):
    return hashlib.file_digest(stream, 'sha256').hexdigest()


def inventory():
    files = {}
    for group in GROUPS:
        folder = BASE / group
        if not folder.is_dir() or folder.resolve() != folder:
            raise ValueError(folder)
        for path in folder.rglob('*'):
            if path.is_symlink() or os.path.isjunction(path):
                raise ValueError(path)
            if path.is_file():
                with path.open('rb') as f:
                    files[path.relative_to(BASE).as_posix()] = digest(f)
    return files


def main(mode):
    if mode == 'pack':
        STORE.mkdir(parents=True, exist_ok=True)
        expected = inventory()
        if INDEX.exists():
            raise FileExistsError(INDEX)
        with zipfile.ZipFile(ZIP, 'x', zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for key in expected:
                archive.write(BASE / key, key)
        with INDEX.open('x', encoding='utf8') as f:
            json.dump(expected, f, indent=2)
    expected = json.loads(INDEX.read_text('utf8'))
    with zipfile.ZipFile(ZIP) as archive:
        if sorted(archive.namelist()) != sorted(expected):
            raise ValueError('Archive inventory differs')
        for key, sha in expected.items():
            path = BASE / key
            if (path.resolve() != path or not path.is_relative_to(BASE)
                    or path.relative_to(BASE).parts[0] not in GROUPS
                    or ':' in key or '..' in path.parts):
                raise ValueError(key)
            with archive.open(key) as f:
                if digest(f) != sha:
                    raise ValueError(key)
        if mode == 'restore':
            if any((BASE / group).exists() for group in GROUPS):
                raise FileExistsError('Restore requires all six destinations to be absent')
            archive.extractall(BASE)
    if mode != 'verify' and inventory() != expected:
        raise ValueError('Local files differ from archive')
    print(mode, 'OK', len(expected), 'files;', ZIP.stat().st_size, 'archive bytes')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['pack', 'verify', 'compare', 'restore'])
    main(parser.parse_args().mode)
