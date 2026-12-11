import pytest

from petit_planet_deck import binary_vdf
from petit_planet_deck.binary_vdf import BinaryVdfError, Uint64

STEAM_WRITTEN_SHORTCUTS = (
    b"\x00shortcuts\x00"
    b"\x000\x00"
    b"\x02appid\x00\x2a\x00\x00\x80"
    b"\x01AppName\x00Game\x00"
    b"\x00tags\x00\x010\x00favorite\x00\x08"
    b"\x08"
    b"\x08"
    b"\x08"
)


def test_reads_steam_written_shortcuts():
    tree = binary_vdf.loads(STEAM_WRITTEN_SHORTCUTS)

    entry = tree["shortcuts"]["0"]
    assert entry["appid"] == 0x8000002A
    assert entry["AppName"] == "Game"
    assert entry["tags"] == {"0": "favorite"}


def test_writes_bytes_steam_can_read_back():
    assert binary_vdf.dumps(binary_vdf.loads(STEAM_WRITTEN_SHORTCUTS)) == STEAM_WRITTEN_SHORTCUTS


def test_keeps_64_bit_values_as_64_bit():
    tree = {"big": Uint64(2**40)}

    restored = binary_vdf.loads(binary_vdf.dumps(tree))

    assert isinstance(restored["big"], Uint64)
    assert restored["big"] == 2**40


def test_rejects_unknown_value_types():
    with pytest.raises(BinaryVdfError):
        binary_vdf.loads(b"\x05key\x00\x08")


def test_rejects_truncated_files():
    with pytest.raises(BinaryVdfError):
        binary_vdf.loads(STEAM_WRITTEN_SHORTCUTS[:-3])
