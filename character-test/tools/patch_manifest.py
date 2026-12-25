"""Give the standalone test its own Android identity and visible app name."""

import struct


def patch_resource_package(data, package="escovic.games.hea.r.charactertest"):
    """Keep resource-name lookups consistent with the standalone application ID."""
    result = bytearray(data)
    at = struct.unpack_from("<H", data, 2)[0]
    found = False
    while at < len(data):
        kind, header, size = struct.unpack_from("<HHI", data, at)
        if kind == 0x0200:
            name_bytes = data[at + 12 : at + 268]
            name = name_bytes.decode("utf-16le").split("\0", 1)[0]
            if name == "escovic.games.hea.r":
                encoded = package.encode("utf-16le")
                if len(encoded) > 254:
                    raise ValueError("Android package name is too long.")
                result[at + 12 : at + 268] = encoded.ljust(256, b"\0")
                found = True
        at += size
    if not found:
        raise ValueError("Original Android resource package was not found.")
    return bytes(result)


def _length(data, at, utf8):
    if utf8:
        first = data[at]
        return (((first & 127) << 8) | data[at + 1], at + 2) if first & 128 else (first, at + 1)
    first = struct.unpack_from("<H", data, at)[0]
    return (((first & 32767) << 16) | struct.unpack_from("<H", data, at + 2)[0], at + 4) if first & 32768 else (first, at + 2)


def _encode_length(value, utf8):
    if utf8:
        return bytes((value,)) if value < 128 else bytes(((value >> 8) | 128, value & 255))
    return struct.pack("<H", value) if value < 32768 else struct.pack("<HH", (value >> 16) | 32768, value & 65535)


def patch_manifest(data, package="escovic.games.hea.r.charactertest", title="HEA Character Test"):
    chunks = []
    at = 8
    while at < len(data):
        kind, header, size = struct.unpack_from("<HHI", data, at)
        chunks.append(bytearray(data[at : at + size]))
        at += size
    pool = next(chunk for chunk in chunks if struct.unpack_from("<H", chunk)[0] == 1)
    count, style_count, flags, text_at, styles_at = struct.unpack_from("<5I", pool, 8)
    utf8 = bool(flags & 256)
    strings = []
    for i in range(count):
        offset = text_at + struct.unpack_from("<I", pool, 28 + 4 * i)[0]
        length, offset = _length(pool, offset, utf8)
        if utf8:
            length, offset = _length(pool, offset, True)
        text = pool[offset : offset + length * (1 if utf8 else 2)].decode("utf-8" if utf8 else "utf-16le")
        strings.append(text.replace("escovic.games.hea.r", package))
    title_index = len(strings)
    strings.append(title)
    version_index = len(strings)
    strings.append("0.1.0")
    texts = bytearray()
    offsets = []
    for text in strings:
        offsets.append(len(texts))
        code_units = len(text.encode("utf-16le")) // 2
        if utf8:
            encoded = text.encode("utf-8")
            texts += _encode_length(code_units, True) + _encode_length(len(encoded), True) + encoded + b"\0"
        else:
            texts += _encode_length(code_units, False) + text.encode("utf-16le") + b"\0\0"
    texts += b"\0" * (-len(texts) % 4)
    old_style_offsets = pool[28 + 4 * count : 28 + 4 * (count + style_count)]
    style_data = pool[styles_at:] if style_count else b""
    text_at = 28 + 4 * (len(strings) + style_count)
    styles_at = text_at + len(texts) if style_count else 0
    new_pool = bytearray(struct.pack("<HHI5I", 1, 28, text_at + len(texts) + len(style_data), len(strings), style_count, flags & ~1, text_at, styles_at))
    new_pool += struct.pack("<" + "I" * len(offsets), *offsets) + old_style_offsets + texts + style_data
    chunks[chunks.index(pool)] = new_pool

    for chunk in chunks:
        if struct.unpack_from("<H", chunk)[0] != 0x102:
            continue
        tag = strings[struct.unpack_from("<I", chunk, 20)[0]]
        start, stride, attributes = struct.unpack_from("<3H", chunk, 24)
        for index in range(attributes):
            at = 16 + start + index * stride
            name = strings[struct.unpack_from("<I", chunk, at + 4)[0]]
            replacement = None
            if tag in {"application", "activity"} and name == "label":
                replacement = title_index
            elif tag == "manifest" and name == "versionName":
                replacement = version_index
            if replacement is not None:
                struct.pack_into("<I", chunk, at + 8, replacement)
                chunk[at + 15] = 3
                struct.pack_into("<I", chunk, at + 16, replacement)
            elif tag == "manifest" and name == "versionCode":
                struct.pack_into("<I", chunk, at + 8, 0xFFFFFFFF)
                chunk[at + 15] = 0x10
                struct.pack_into("<I", chunk, at + 16, 1)
    result = b"".join(chunks)
    return struct.pack("<HHI", 3, 8, len(result) + 8) + result
