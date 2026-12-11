from __future__ import annotations

import struct

MAP_START = 0x00
STRING = 0x01
INT32 = 0x02
UINT64 = 0x07
MAP_END = 0x08


class BinaryVdfError(ValueError):
    pass


class Uint64(int):
    pass


def loads(data: bytes) -> dict:
    return _Reader(data).read_map()


def dumps(tree: dict) -> bytes:
    return _encode_map(tree) + bytes([MAP_END])


class _Reader:
    def __init__(self, data: bytes):
        self._data = data
        self._position = 0

    def read_map(self) -> dict:
        tree = {}
        kind = self._read_byte()
        while kind != MAP_END:
            key = self._read_string()
            tree[key] = self._read_value(kind)
            kind = self._read_byte()
        return tree

    def _read_value(self, kind: int):
        readers = {
            MAP_START: self.read_map,
            STRING: self._read_string,
            INT32: self._read_int32,
            UINT64: self._read_uint64,
        }
        if kind not in readers:
            raise BinaryVdfError(f"Unsupported value type {kind:#04x} at byte {self._position - 1}")
        return readers[kind]()

    def _read_byte(self) -> int:
        return self._take(1)[0]

    def _read_string(self) -> str:
        end = self._data.find(b"\x00", self._position)
        if end == -1:
            raise BinaryVdfError(f"Unterminated string at byte {self._position}")
        raw = self._take(end - self._position)
        self._take(1)
        return raw.decode("utf-8", errors="surrogateescape")

    def _read_int32(self) -> int:
        return struct.unpack("<I", self._take(4))[0]

    def _read_uint64(self) -> Uint64:
        return Uint64(struct.unpack("<Q", self._take(8))[0])

    def _take(self, size: int) -> bytes:
        chunk = self._data[self._position:self._position + size]
        if len(chunk) != size:
            raise BinaryVdfError("Unexpected end of file")
        self._position += size
        return chunk


def _encode_map(tree: dict) -> bytes:
    return b"".join(_encode_entry(key, value) for key, value in tree.items())


def _encode_entry(key: str, value) -> bytes:
    kind, payload = _encode_value(value)
    return bytes([kind]) + _encode_string(key) + payload


def _encode_value(value) -> tuple[int, bytes]:
    if isinstance(value, dict):
        return MAP_START, _encode_map(value) + bytes([MAP_END])
    if isinstance(value, str):
        return STRING, _encode_string(value)
    if isinstance(value, Uint64):
        return UINT64, struct.pack("<Q", value)
    if isinstance(value, int):
        return INT32, struct.pack("<I", value & 0xFFFFFFFF)
    raise BinaryVdfError(f"Cannot encode value of type {type(value).__name__}")


def _encode_string(text: str) -> bytes:
    return text.encode("utf-8", errors="surrogateescape") + b"\x00"
