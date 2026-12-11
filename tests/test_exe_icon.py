import struct

from petit_planet_deck.exe_icon import PNG_SIGNATURE, largest_icon_png
from tests.windows_exe import build_exe_with_icon


def png_size(image):
    return struct.unpack(">II", image[16:24])


def test_returns_a_png_icon_as_it_is(tmp_path):
    icon = PNG_SIGNATURE + b"petit planet"
    executable = tmp_path / "PetitPlanet_install.exe"
    executable.write_bytes(build_exe_with_icon(icon))

    assert largest_icon_png(executable) == icon


def test_turns_a_bitmap_icon_into_a_png(tmp_path):
    header = struct.pack("<IiiHHIIiiII", 40, 2, 4, 1, 32, 0, 0, 0, 0, 0, 0)
    pixels = bytes([0, 0, 255, 255]) * 4
    executable = tmp_path / "PetitPlanet_install.exe"
    executable.write_bytes(build_exe_with_icon(header + pixels, width=2))

    image = largest_icon_png(executable)

    assert image.startswith(PNG_SIGNATURE)
    assert png_size(image) == (2, 2)


def test_gives_nothing_for_a_file_that_is_not_a_program(tmp_path):
    executable = tmp_path / "PetitPlanet_install.exe"
    executable.write_bytes(b"MZ")

    assert largest_icon_png(executable) is None


def test_gives_nothing_for_a_missing_file(tmp_path):
    assert largest_icon_png(tmp_path / "gone.exe") is None
