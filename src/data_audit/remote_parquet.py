"""Read selected row groups of a remote parquet file via HTTP range requests.

Avoids downloading multi-GB files for an audit sample. Requires pyarrow +
requests (see README.md in this folder for the venv recipe). The reader is
a minimal seekable file-like object with an LRU-ish block cache; pyarrow
does the rest.
"""
from __future__ import annotations

import io
import threading

import requests


class RangeReader(io.RawIOBase):
    def __init__(self, url: str, block: int = 1 * 1024 * 1024):
        self.url = url
        self.block = block
        self.session = requests.Session()
        self.session.headers["User-Agent"] = "darija-llm-data-audit/0.1"
        r = self.session.head(url, allow_redirects=True, timeout=60)
        r.raise_for_status()
        self.size = int(r.headers["Content-Length"])
        self.final_url = r.url
        self._pos = 0
        self._cache: dict[int, bytes] = {}
        self._lock = threading.Lock()
        self.bytes_fetched = 0

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self._pos

    def seek(self, offset, whence=io.SEEK_SET):
        if whence == io.SEEK_SET:
            self._pos = offset
        elif whence == io.SEEK_CUR:
            self._pos += offset
        elif whence == io.SEEK_END:
            self._pos = self.size + offset
        return self._pos

    def _block(self, idx: int) -> bytes:
        with self._lock:
            if idx in self._cache:
                return self._cache[idx]
            start = idx * self.block
            end = min(start + self.block, self.size) - 1
            r = self.session.get(
                self.final_url,
                headers={"Range": f"bytes={start}-{end}"}, timeout=300)
            r.raise_for_status()
            data = r.content
            self.bytes_fetched += len(data)
            if len(self._cache) > 128:  # bound memory (~128 MB worst case)
                self._cache.clear()
            self._cache[idx] = data
            return data

    def read(self, n: int = -1) -> bytes:
        if n is None or n < 0:
            n = self.size - self._pos
        n = min(n, self.size - self._pos)
        out = bytearray()
        while n > 0:
            idx, off = divmod(self._pos, self.block)
            blk = self._block(idx)
            take = min(n, len(blk) - off)
            if take <= 0:
                break
            out += blk[off:off + take]
            self._pos += take
            n -= take
        return bytes(out)

    def readinto(self, b):
        data = self.read(len(b))
        b[:len(data)] = data
        return len(data)


def open_parquet(url: str):
    import pyarrow.parquet as pq
    reader = RangeReader(url)
    return pq.ParquetFile(reader), reader
