"""Snapshot the exact December 17 inputs out of automatic cleanup. Verify before reuse."""
import argparse
import hashlib
from pathlib import Path
from shutil import copyfile

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / 'evidence/originals-20261217'
STUDIES = ROOT / 'evidence/codex-2026-12-15'


def digest(path: Path) -> str:
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def verify(originals: Path, sums: Path) -> int:
    seen = set()
    for line in sums.read_text().splitlines():
        expected, name = line.split('  ', 1)
        p = originals / name
        if p.resolve().parent != originals.resolve() or p in seen or digest(p) != expected:
            raise ValueError(f'Invalid snapshot: {name}')
        seen.add(p)
    return len(seen)


def preserve(cache: Path, archive: Path) -> None:
    archive.mkdir(parents=True, exist_ok=True)
    files = {}
    for suffix in ('', '-2', '-3'):
        for p in sorted((cache / ('reference-maps' + suffix)).iterdir()):
            if p.suffix not in {'.npz', '.json', '.tif'} and not p.name.endswith('-classes.png'):
                continue
            if p.name.startswith('.') or not p.is_file() or p.is_symlink():
                continue
            if p.name in files:
                raise ValueError(f'Duplicate filename: {p.name}')
            dest = archive / p.name
            if not dest.exists():
                copyfile(p, dest)
            files[p.name] = digest(p)
            if digest(dest) != files[p.name]:
                raise ValueError(f'Original differs: {p.name}')
    if len(files) != 54:
        raise ValueError(f'Expected 21 arrays, 21 class previews, 3 CDL, 9 OSM. Got {len(files)}')
    sums = archive / 'SHA256SUMS'
    contents = ''.join(f'{files[name]}  {name}\n' for name in sorted(files))
    if sums.exists() and sums.read_text() != contents:
        raise ValueError('Existing snapshot differs')
    if not sums.exists():
        sums.write_text(contents)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', action='store_true', help='One-time import from original local caches')
    args = parser.parse_args()
    if args.capture:
        preserve(ROOT / '.tmp/disposable', ARCHIVE)
    for folder, expected in [(ARCHIVE, 54), (STUDIES, 13)]:
        count = verify(folder, folder / 'SHA256SUMS')
        if count != expected:
            raise ValueError(f'{folder}: incomplete inventory')
        print(f'{folder.name}: {count} files verified')
