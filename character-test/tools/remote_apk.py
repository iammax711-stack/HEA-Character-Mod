"""Read a few ZIP members from the user's release APK without a full download."""

from __future__ import annotations

import json
import struct
import time
import urllib.error
import urllib.request
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


class RemoteAPK:
    def __init__(self, index: Path, cache: Path):
        data = json.loads(index.read_text())
        self.url = data["url"]
        self.size = data["size"]
        self.files = {item["name"]: item for item in data["files"]}
        self.cache = cache
        self._segments = []

    def range(self, start: int, end: int) -> bytes:
        for base, data in self._segments:
            if base <= start and end < base + len(data):
                return data[start - base : end - base + 1]
        expected = end - start + 1
        for attempt in range(3):
            request = urllib.request.Request(
                self.url,
                headers={
                    "Range": f"bytes={start}-{end}",
                    "Accept-Encoding": "identity",
                    "User-Agent": "HEA-character-test/0.1",
                },
            )
            try:
                with urllib.request.urlopen(request, timeout=45) as response:
                    result = response.read(expected + 1)
                    content_range = response.headers.get("Content-Range", "")
                    if response.status != 206 or len(result) != expected:
                        raise RuntimeError("The release server ignored the byte range.")
                    if not content_range.startswith(f"bytes {start}-{end}/"):
                        raise RuntimeError("The release returned the wrong byte range.")
                    return result
            except (urllib.error.URLError, TimeoutError):
                if attempt == 2:
                    raise
                time.sleep(attempt + 1)
        raise AssertionError("Unreachable")

    def prefetch(self, names: list[str]) -> None:
        requested = []
        for name in names:
            entry = self.files[name]
            destination = self.cache.joinpath(*Path(name).parts)
            if destination.exists():
                continue
            start = entry["offset"]
            end = min(self.size - 1, start + 30 + 4096 + entry["compressed_size"] - 1)
            requested.append((start, end))
        intervals = []
        for start, end in sorted(requested):
            if intervals and start - intervals[-1][1] <= 32768 and end - intervals[-1][0] <= 8 * 1024 * 1024:
                intervals[-1] = (intervals[-1][0], max(end, intervals[-1][1]))
            else:
                intervals.append((start, end))
        def download(interval):
            start, end = interval
            return start, self.range(start, end)
        with ThreadPoolExecutor(max_workers=4) as pool:
            self._segments.extend(pool.map(download, intervals))

    def read(self, name: str) -> bytes:
        entry = self.files[name]
        if entry["flags"] & 1:
            raise ValueError("Encrypted ZIP members are not supported.")
        destination = self.cache.joinpath(*Path(name).parts)
        if destination.exists():
            result = destination.read_bytes()
            if len(result) == entry["size"] and zlib.crc32(result) == entry["crc32"]:
                return result
        at = entry["offset"]
        length = 30 + 4096 + entry["compressed_size"]
        raw = self.range(at, min(self.size - 1, at + length - 1))
        header = struct.unpack_from("<4s5H3I2H", raw)
        if header[0] != b"PK\x03\x04":
            raise ValueError("Invalid ZIP local header.")
        begin = 30 + header[9] + header[10]
        end = begin + entry["compressed_size"]
        if end > len(raw):
            raw = self.range(at, at + end - 1)
        payload = raw[begin:end]
        if entry["compression"] == 0:
            result = payload
        elif entry["compression"] == 8:
            result = zlib.decompress(payload, -15)
        else:
            raise ValueError("Unsupported ZIP compression.")
        if len(result) != entry["size"] or zlib.crc32(result) != entry["crc32"]:
            raise ValueError("Downloaded APK member failed its integrity check.")
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(result)
        return result
