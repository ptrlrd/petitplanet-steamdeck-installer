from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

from . import png

PNG_SIGNATURE = png.SIGNATURE
RT_ICON = 3
RT_GROUP_ICON = 14
RESOURCE_DIRECTORY_INDEX = 2
SUBDIRECTORY_FLAG = 0x80000000
PE32_PLUS_MAGIC = 0x20B
FULL_SIZE_ICON = 256
TRUE_COLOR_BITS = 32


@dataclass(frozen=True)
class Section:
    virtual_address: int
    virtual_size: int
    raw_offset: int


class PortableExecutable:
    def __init__(self, data: bytes):
        self._data = data
        header = _u32(data, 0x3C)
        if data[header:header + 4] != b"PE\0\0":
            raise ValueError("not a Windows executable")
        coffs = header + 4
        section_count = _u16(data, coffs + 2)
        optional = coffs + 20
        optional_size = _u16(data, coffs + 16)
        directories = optional + (112 if _u16(data, optional) == PE32_PLUS_MAGIC else 96)
        self._resource_rva = _u32(data, directories + RESOURCE_DIRECTORY_INDEX * 8)
        self._sections = [_read_section(data, optional + optional_size + index * 40) for index in range(section_count)]

    def resources(self, resource_type: int) -> Dict[int, bytes]:
        if self._resource_rva == 0:
            return {}
        root = self._offset(self._resource_rva)
        type_entry = self._entries(root, root).get(resource_type)
        if type_entry is None:
            return {}
        return {
            resource_id: self._first_leaf(root, name_entry)
            for resource_id, name_entry in self._entries(root, root + (type_entry & ~SUBDIRECTORY_FLAG)).items()
        }

    def _entries(self, root: int, directory: int) -> Dict[int, int]:
        count = _u16(self._data, directory + 12) + _u16(self._data, directory + 14)
        entries = {}
        for index in range(count):
            entry = directory + 16 + index * 8
            entries[_u32(self._data, entry)] = _u32(self._data, entry + 4)
        return entries

    def _first_leaf(self, root: int, entry: int) -> bytes:
        while entry & SUBDIRECTORY_FLAG:
            entry = next(iter(self._entries(root, root + (entry & ~SUBDIRECTORY_FLAG)).values()))
        leaf = root + entry
        start = self._offset(_u32(self._data, leaf))
        return self._data[start:start + _u32(self._data, leaf + 4)]

    def _offset(self, rva: int) -> int:
        for section in self._sections:
            if section.virtual_address <= rva < section.virtual_address + section.virtual_size:
                return rva - section.virtual_address + section.raw_offset
        raise ValueError("address outside the executable")


def largest_icon_png(executable: Path) -> Optional[bytes]:
    try:
        program = PortableExecutable(executable.read_bytes())
        icons = program.resources(RT_ICON)
        candidates = _icon_choices(program.resources(RT_GROUP_ICON), icons)
    except (OSError, ValueError, struct.error, StopIteration):
        return None
    for icon_id in candidates:
        image = _as_png(icons.get(icon_id, b""))
        if image is not None:
            return image
    return None


def _icon_choices(groups: Dict[int, bytes], icons: Dict[int, bytes]) -> List[int]:
    sizes = {}
    for group in groups.values():
        for index in range(_u16(group, 4)):
            entry = 6 + index * 14
            sizes[_u16(group, entry + 12)] = group[entry] or FULL_SIZE_ICON
    if not sizes:
        sizes = {icon_id: 0 for icon_id in icons}
    return sorted(sizes, key=sizes.get, reverse=True)


def _as_png(icon: bytes) -> Optional[bytes]:
    if icon.startswith(PNG_SIGNATURE):
        return icon
    if len(icon) < 40 or _u16(icon, 14) != TRUE_COLOR_BITS:
        return None
    return _bgra_bitmap_to_png(icon)


def _bgra_bitmap_to_png(icon: bytes) -> bytes:
    header_size = _u32(icon, 0)
    width = _u32(icon, 4)
    height = _u32(icon, 8) // 2
    stride = width * 4
    pixels = icon[header_size:header_size + stride * height]
    rows = [_bgra_to_rgba(pixels[row * stride:(row + 1) * stride]) for row in reversed(range(height))]
    return png.encode(png.Image(width, height, bytearray(b"".join(rows))))


def _bgra_to_rgba(row: bytes) -> bytes:
    rgba = bytearray(row)
    rgba[0::4], rgba[2::4] = row[2::4], row[0::4]
    return bytes(rgba)


def _read_section(data: bytes, offset: int) -> Section:
    return Section(_u32(data, offset + 12), max(_u32(data, offset + 8), _u32(data, offset + 16)), _u32(data, offset + 20))


def _u16(data: bytes, offset: int) -> int:
    return struct.unpack_from("<H", data, offset)[0]


def _u32(data: bytes, offset: int) -> int:
    return struct.unpack_from("<I", data, offset)[0]
