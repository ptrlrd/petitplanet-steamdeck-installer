import struct
import zlib

import pytest

from petit_planet_deck import png


def build_png(width, height, color_type, scanlines, extra_chunks=b""):
    header = struct.pack(">IIBBBBB", width, height, 8, color_type, 0, 0, 0)
    return (
        png.SIGNATURE
        + png._chunk(b"IHDR", header)
        + extra_chunks
        + png._chunk(b"IDAT", zlib.compress(scanlines))
        + png._chunk(b"IEND", b"")
    )


def test_reads_back_what_it_writes():
    image = png.Image(2, 1, bytearray([1, 2, 3, 4, 5, 6, 7, 8]))

    assert png.decode(png.encode(image)) == image


def test_undoes_row_filters():
    scanlines = bytes([1, 10, 20, 30, 5, 5, 5]) + bytes([2, 1, 1, 1, 2, 2, 2])

    image = png.decode(build_png(2, 2, png.TRUE_COLOR, scanlines))

    assert image.pixel(1, 0) == bytes([15, 25, 35, 255])
    assert image.pixel(1, 1) == bytes([17, 27, 37, 255])


def test_reads_palette_colors_and_transparency():
    palette = png._chunk(b"PLTE", bytes([255, 0, 0, 0, 0, 255])) + png._chunk(b"tRNS", bytes([0]))

    image = png.decode(build_png(2, 1, png.PALETTE, bytes([0, 0, 1]), palette))

    assert image.pixel(0, 0) == bytes([255, 0, 0, 0])
    assert image.pixel(1, 0) == bytes([0, 0, 255, 255])


def test_rejects_a_damaged_file():
    with pytest.raises(ValueError):
        png.decode(png.SIGNATURE + b"broken")
