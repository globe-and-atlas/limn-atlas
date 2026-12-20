"""IRDA dominant mapped soil series for Q06. No crop or image inputs.

Couverture pédologique de la province du Québec, 21L12201 and 21L13101.
Produced by AAC, MAPAQ and IRDA, distributed by IRDA. CC BY-NC 4.0.
Only the polygon lookup needs Shapely 2.1.2 and PyShp 2.3.1.
"""
from __future__ import annotations

import hashlib
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from pyproj import CRS, Transformer

BASE = 'https://irdawebsiterefontesa.blob.core.windows.net/umbraco-prod/media/'
SHEETS = {
    '6422-pedo_21l12201.zip': '7abcb136af47362eaff45bad702a4b059044603555724ab7c4774fcfb84a2bdd',
    '6425-pedo_21l13101.zip': '5edf0e093fed0139711704e5f2b9868aa115beb66286be1ae2a6cab49beed6f5',
}


def sample(folder: Path, x, y) -> tuple[np.ndarray, np.ndarray]:
    """For paired EPSG:32619 coordinates return CanSIS series and nominal percentages.

    Blank and 0 mark unknown, ambiguous, non-soil or undifferentiated alluvium.
    The percentages describe map unit composition, not probabilities for a point.
    """
    import shapefile
    import shapely as sh
    polys, series, pct = [], [], []
    for name, expected in SHEETS.items():
        path = folder / name  # public URL = BASE + name.replace('-', '/', 1)
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f'Changed IRDA source: {name}')
        with ZipFile(path) as z:
            files = {Path(n).suffix: n for n in z.namelist()}
            if CRS.from_wkt(z.read(files['.prj']).decode()).to_epsg() != 4269:
                raise ValueError('Unexpected soil CRS')
            parts = {s: BytesIO(z.read(files['.'+s])) for s in ('shp', 'shx', 'dbf')}
        with shapefile.Reader(encoding='cp1252', **parts) as table:
            for row in table.iterShapeRecords():
                r = row.record
                polys.append(sh.geometry.shape(row.shape.__geo_interface__))
                known = r.CANSIS1 not in ('', 'ZZZ', 'ILE', 'ALL')
                series.append(r.CANSIS1 if known else '')
                pct.append(int(r.PCT_SOL1) if known else 0)
    if len(polys) != 546 or not sh.is_valid(polys).all():
        raise ValueError('Invalid IRDA polygons')
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    if x.shape != y.shape or not np.isfinite([x, y]).all():
        raise ValueError('Expected paired finite coordinates')
    geo = Transformer.from_crs(32619, 4269, always_xy=True)
    pts = sh.points(*geo.transform(x.ravel(), y.ravel()))
    pi, poly = sh.STRtree(polys).query(pts, predicate='within')
    one = np.bincount(pi, minlength=x.size)[pi] == 1
    code, percent = np.full(x.size, '', dtype='U8'), np.zeros(x.size, dtype='uint8')
    code[pi[one]] = np.array(series)[poly[one]]
    percent[pi[one]] = np.array(pct)[poly[one]]
    return code.reshape(x.shape), percent.reshape(x.shape)


def classify(folder: Path, pix, field) -> list[str]:
    """Series on a strict majority of original Q06 interior centers per field, else blank."""
    from collections import Counter
    pix, field = np.asarray(pix), np.asarray(field)
    if pix.shape != field.shape or pix.ndim != 1 or np.any((pix < 0) | (pix >= 800**2)):
        raise ValueError('Bad Q06 roster')
    code, _ = sample(folder, 272010 + (pix % 800)*20, 5183990 - (pix // 800)*20)
    out = []
    for i in range(int(field.max()) + 1):
        group = code[field == i]
        label, n = Counter(group.tolist()).most_common(1)[0]
        out.append(label if 2*n > len(group) else '')
    return out
