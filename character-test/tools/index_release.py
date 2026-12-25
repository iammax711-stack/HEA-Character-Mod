"""Index the supplied release APK with bounded HTTP reads."""

import argparse
import json
from pathlib import Path
import struct
import urllib.request


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True)
    parser.add_argument("--size", required=True, type=int)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    def read(start, end):
        request = urllib.request.Request(args.url, headers={"Range": f"bytes={start}-{end}", "Accept-Encoding": "identity"})
        with urllib.request.urlopen(request, timeout=45) as response:
            data = response.read(end - start + 2)
            if response.status != 206 or len(data) != end - start + 1:
                raise RuntimeError("The server did not honor the requested byte range.")
            return data

    tail = read(max(0, args.size - 65557), args.size - 1)
    at = tail.rfind(b"PK\x05\x06")
    if at < 0:
        raise RuntimeError("ZIP end record not found.")
    end = struct.unpack_from("<4s4H2IH", tail, at)
    if end[4] == 65535 or end[5] == 0xFFFFFFFF or end[6] == 0xFFFFFFFF:
        raise RuntimeError("This helper expects a non-ZIP64 APK.")
    directory = read(end[6], end[6] + end[5] - 1)
    files = []
    at = 0
    while at < len(directory):
        item = struct.unpack_from("<4s6H3I5H2I", directory, at)
        if item[0] != b"PK\x01\x02":
            raise RuntimeError("Invalid APK central directory.")
        length, extra, comment = item[10:13]
        name = directory[at + 46 : at + 46 + length].decode("utf-8" if item[3] & 2048 else "cp437")
        files.append(dict(name=name, flags=item[3], compression=item[4], crc32=item[7],
                          compressed_size=item[8], size=item[9], offset=item[16]))
        at += 46 + length + extra + comment
    if len(files) != end[4]:
        raise RuntimeError("APK entry count mismatch.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(dict(url=args.url, size=args.size, files=files), indent=2))
    print(f"Indexed {len(files)} APK members.")


if __name__ == "__main__":
    main()
