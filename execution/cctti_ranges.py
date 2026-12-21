"""Read public Sentinel COGs in bounded ranges when large transfers time out."""
from __future__ import annotations

import io
import re
import time
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPSConnection, HTTPException
from pathlib import Path
from threading import local
from urllib.parse import urlsplit

HOST = 'sentinel-cogs.s3.us-west-2.amazonaws.com'
CHUNK = 256 * 1024
POOL = ThreadPoolExecutor(max_workers=12)
LOCAL = local()


def part(path: str, start: int, end: int) -> tuple[bytes, int, str]:
    """Use a persistent connection per worker. Never join inconsistent versions."""
    for attempt in range(4):
        if getattr(LOCAL, 'conn', None) is None:
            LOCAL.conn = HTTPSConnection(HOST, timeout=14)
        try:
            LOCAL.conn.request('GET', path, headers={'Range': f'bytes={start}-{end}'})
            response = LOCAL.conn.getresponse()
            header = re.fullmatch(r'bytes (\d+)-(\d+)/(\d+)', response.getheader('Content-Range', ''))
            if response.status != 206 or not header:
                raise OSError(f'Bad range response {response.status}')
            first, last, size = map(int, header.groups())
            tag = response.getheader('ETag')
            data = response.read(end - start + 2)
            if first != start or last != min(end, size - 1) or len(data) != last - first + 1 or not tag:
                raise OSError('Invalid byte range')
            return data, size, tag
        except (OSError, HTTPException):
            LOCAL.conn.close()
            LOCAL.conn = None
            if attempt == 3:
                raise
            time.sleep(.5 * (attempt + 1))


class RangeReader(io.RawIOBase):
    def __init__(self, url: str):
        parsed = urlsplit(url)
        if (parsed.scheme != 'https' or parsed.netloc != HOST or parsed.query or
                not parsed.path.startswith('/sentinel-s2-l2a-cogs/') or not parsed.path.endswith('.tif')):
            raise ValueError('Expected public Sentinel-2 COG')
        self.path = parsed.path
        self.pos = 0
        header, self.size, self.tag = POOL.submit(part, self.path, 0, 65535).result()
        self.header = header

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        pos = (0, self.pos, self.size)[whence] + offset
        if pos < 0:
            raise ValueError('Negative seek')
        self.pos = pos
        return pos

    def readable(self):
        return True

    def seekable(self):
        return True

    def read(self, size=-1):
        start = self.pos
        stop = min(self.size, start + size) if size >= 0 else self.size
        if stop <= start:
            return b''
        if stop - start > 32 * 1024**2:
            raise OSError('Unexpected full-file read')
        if stop <= len(self.header):
            out = self.header[start:stop]
        else:
            jobs = [POOL.submit(part, self.path, i, min(i + CHUNK, stop) - 1) for i in range(start, stop, CHUNK)]
            parts = [job.result() for job in jobs]
            if any(n != self.size or tag != self.tag for _, n, tag in parts):
                raise OSError('Source version changed')
            out = b''.join(v for v, _, _ in parts)
        self.pos = stop
        return out


def open_band(href: str):
    """Rasterio opens the same bytes and calls its usual resampler."""
    import rasterio
    # Some legacy Earth Search tiles have no COG. Read the exact public JP2.
    if href.startswith('s3:'):
        match = re.fullmatch(
            r's3://sentinel-s2-l2a(/tiles/[0-9]{1,2}/[A-Z]/[A-Z]{2}/[0-9]{4}/[0-9]{1,2}/'
            r'[0-9]{1,2}/[0-9]+/R(?:10|20|60)m/(?:SCL|B[0-9]{2}|B8A)\.jp2)', href)
        if not match:
            raise ValueError('Unexpected Sentinel-2 JP2 path')
        return rasterio.open('/vsicurl/https://sentinel-s2-l2a.s3.eu-central-1.amazonaws.com'
                             + match.group(1))
    name = Path(urlsplit(href).path).name
    unique = str(id(href)) + '-' + name
    def opener(path, mode='rb'):
        if Path(path).name != unique or 'w' in mode:
            raise FileNotFoundError(path)
        return RangeReader(href)
    return rasterio.open(unique, opener=opener)
