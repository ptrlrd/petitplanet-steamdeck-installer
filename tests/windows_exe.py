import struct

SECTION_RVA = 0x1000
RAW_OFFSET = 0x200
SUBDIRECTORY = 0x80000000


def build_exe_with_icon(icon: bytes, width: int = 0) -> bytes:
    group = struct.pack("<HHH", 0, 1, 1) + struct.pack("<BBBBHHIH", width, width, 0, 0, 1, 32, len(icon), 1)
    resources = _resource_section(icon, group)
    return _headers(len(resources)) + resources


def _resource_section(icon: bytes, group: bytes) -> bytes:
    icon_offset = 160
    group_offset = icon_offset + len(icon)
    return b"".join([
        _directory([(3, SUBDIRECTORY | 32), (14, SUBDIRECTORY | 56)]),
        _directory([(1, SUBDIRECTORY | 80)]),
        _directory([(1, SUBDIRECTORY | 104)]),
        _directory([(1033, 128)]),
        _directory([(1033, 144)]),
        struct.pack("<IIII", SECTION_RVA + icon_offset, len(icon), 0, 0),
        struct.pack("<IIII", SECTION_RVA + group_offset, len(group), 0, 0),
        icon,
        group,
    ])


def _directory(entries) -> bytes:
    header = struct.pack("<IIHHHH", 0, 0, 0, 0, 0, len(entries))
    return header + b"".join(struct.pack("<II", name, target) for name, target in entries)


def _headers(resource_size: int) -> bytes:
    dos = bytearray(0x40)
    dos[0:2] = b"MZ"
    struct.pack_into("<I", dos, 0x3C, 0x40)
    coff = struct.pack("<HHIIIHH", 0x14C, 1, 0, 0, 0, 224, 0x102)
    optional = bytearray(224)
    struct.pack_into("<H", optional, 0, 0x10B)
    struct.pack_into("<II", optional, 96 + 2 * 8, SECTION_RVA, resource_size)
    section = b".rsrc\0\0\0" + struct.pack("<IIIIIIHHI", resource_size, SECTION_RVA, resource_size, RAW_OFFSET, 0, 0, 0, 0, 0)
    headers = bytes(dos) + b"PE\0\0" + coff + bytes(optional) + section
    return headers.ljust(RAW_OFFSET, b"\0")
