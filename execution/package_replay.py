"""Create a portable, allowlisted offline scoring bundle. No original archives or secrets."""
import argparse
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = Path('evidence/replay/SHA256SUMS')
TABLES = ['reference-maps.csv', 'reference-scenes.json', 'bhdfsi-six-fires.csv',
          'cduai-six-gauges.csv', 'cduai-morgan-city.csv']
SCRIPTS = ['replay_atlas', 'plot_components', 'cross_site_replay', 'score_reference_maps', 'render_rival_comparisons']


def inputs() -> list[Path]:
    import json
    scenes = json.loads((ROOT / 'docs/evidence/reference-scenes.json').read_text())['scenes']
    files = [Path('docs/evidence') / t for t in TABLES]
    bundle = Path('evidence/replay')
    for name in sorted(scenes):
        files.append(bundle / 'masks' / (name + '.npz'))
        if not name.startswith('pcadi-asphalt-') or name == 'pcadi-asphalt-2':
            files.append(bundle / 'bands' / (name + '.npz'))
    for filename in ['CORRAL.npz', 'ELECTRA.npz', 'FAIRVIEW.npz', 'OAK.npz', 'POST.npz',
                     'RABBIT.npz', 'fires.geojson', 'stations.json', 'water.npz']:
        files.append(bundle / 'cross' / filename)
    if len(files) != 51 or any(p.is_absolute() or '..' in p.parts for p in files):
        raise ValueError('Unexpected replay inventory')
    return files


def package(output: Path, refresh: bool = False) -> None:
    files = inputs()
    inventory = ''.join(f'{sha256((ROOT / p).read_bytes()).hexdigest()}  {p.as_posix()}\n' for p in files)
    if refresh:
        (ROOT / MANIFEST).write_text(inventory)
    if (ROOT / MANIFEST).read_text() != inventory:
        raise ValueError('Input hashes differ from the reviewed snapshot')
    files += [MANIFEST, Path('requirements-replay.txt'), Path('LICENSE'), Path('evidence/replay/README.md'),
              Path('evidence/replay/cross/README.md')]
    files += [Path('execution') / (s + '.py') for s in SCRIPTS]
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, 'x') as z:
        for p in files:
            z.write(ROOT / p, p.as_posix())
        z.writestr('README.md', (ROOT / 'evidence/replay/README.md').read_text().replace('](cross/README.md)', '](evidence/replay/cross/README.md)'))
    with ZipFile(output) as z:
        if z.testzip() is not None:
            raise ValueError('Bad bundle CRC')
    print(output, output.stat().st_size, 'bytes')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--refresh', action='store_true', help='Maintainer only. Replace hashes after reviewing new inputs.')
    args = parser.parse_args()
    package(args.output, args.refresh)
