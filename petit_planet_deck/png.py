from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass

SIGNATURE = b"\x89PNG\r\n\x1a\n"
SUPPORTED_DEPTH = 8
CHANNELS_BY_COLOR_TYPE = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
GRAYSCALE, TRUE_COLOR, PALETTE, GRAYSCALE_ALPHA, TRUE_COLOR_ALPHA = 0, 2, 3, 4, 6
OPAQUE = 255


@dataclass
class Image:
    width: int
    height: int
    pixels: bytearray

    def pixel(self, x: int, y: int) -> bytes:
        start = (y * self.width + x) * 4
        return bytes(self.pixels[start:start + 4])


def encode(image: Image) -> bytes:
    stride = image.width * 4
    scanlines = b"".join(
        b"\0" + bytes(image.pixels[row * stride:(row + 1) * stride]) for row in range(image.height)
    )
    header = struct.pack(">IIBBBBB", image.width, image.height, SUPPORTED_DEPTH, TRUE_COLOR_ALPHA, 0, 0, 0)
    return SIGNATURE + _chunk(b"IHDR", header) + _chunk(b"IDAT", zlib.compress(scanlines)) + _chunk(b"IEND", b"")


def decode(data: bytes) -> Image:
    if not data.startswith(SIGNATURE):
        raise ValueError("not a PNG")
    try:
        return _decode_chunks(_chunks(data))
    except (struct.error, zlib.error, KeyError, IndexError) as error:
        raise ValueError("damaged PNG") from error


def _decode_chunks(chunks: dict) -> Image:
    width, height, depth, color_type, _, _, interlace = struct.unpack(">IIBBBBB", chunks[b"IHDR"])
    if depth != SUPPORTED_DEPTH or interlace or color_type not in CHANNELS_BY_COLOR_TYPE:
        raise ValueError("unsupported PNG layout")
    channels = CHANNELS_BY_COLOR_TYPE[color_type]
    raw = _unfilter(zlib.decompress(chunks[b"IDAT"]), width * channels, height, channels)
    pixels = _to_rgba(raw, color_type, chunks.get(b"PLTE", b""), chunks.get(b"tRNS", b""))
    return Image(width, height, pixels)


def _chunks(data: bytes) -> dict:
    chunks = {}
    position = len(SIGNATURE)
    while position < len(data):
        length, kind = struct.unpack_from(">I4s", data, position)
        body = data[position + 8:position + 8 + length]
        chunks[kind] = chunks.get(kind, b"") + body if kind == b"IDAT" else body
        position += length + 12
        if kind == b"IEND":
            break
    return chunks


def _unfilter(raw: bytes, stride: int, height: int, step: int) -> bytearray:
    output = bytearray()
    previous = bytearray(stride)
    position = 0
    for _ in range(height):
        kind = raw[position]
        line = bytearray(raw[position + 1:position + 1 + stride])
        position += stride + 1
        for index in range(stride):
            left = line[index - step] if index >= step else 0
            upper_left = previous[index - step] if index >= step else 0
            line[index] = (line[index] + _predict(kind, left, previous[index], upper_left)) & 0xFF
        output += line
        previous = line
    return output


def _predict(kind: int, left: int, up: int, upper_left: int) -> int:
    if kind == 1:
        return left
    if kind == 2:
        return up
    if kind == 3:
        return (left + up) // 2
    if kind == 4:
        return _paeth(left, up, upper_left)
    return 0


def _paeth(left: int, up: int, upper_left: int) -> int:
    estimate = left + up - upper_left
    distances = [(abs(estimate - left), left), (abs(estimate - up), up), (abs(estimate - upper_left), upper_left)]
    return min(distances, key=lambda distance: distance[0])[1]


def _to_rgba(raw: bytearray, color_type: int, palette: bytes, transparency: bytes) -> bytearray:
    if color_type == TRUE_COLOR_ALPHA:
        return raw
    if color_type == TRUE_COLOR:
        return _with_alpha(raw[index:index + 3] for index in range(0, len(raw), 3))
    if color_type == GRAYSCALE:
        return _with_alpha(bytes([value] * 3) for value in raw)
    if color_type == GRAYSCALE_ALPHA:
        return bytearray(b"".join(bytes([raw[i]] * 3 + [raw[i + 1]]) for i in range(0, len(raw), 2)))
    return _from_palette(raw, palette, transparency)


def _with_alpha(colors) -> bytearray:
    return bytearray(b"".join(bytes(color) + bytes([OPAQUE]) for color in colors))


def _from_palette(raw: bytearray, palette: bytes, transparency: bytes) -> bytearray:
    alphas = transparency + bytes([OPAQUE]) * (256 - len(transparency))
    colors = [palette[index * 3:index * 3 + 3] + bytes([alphas[index]]) for index in range(len(palette) // 3)]
    return bytearray(b"".join(colors[value] for value in raw))


def _chunk(kind: bytes, body: bytes) -> bytes:
    return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
