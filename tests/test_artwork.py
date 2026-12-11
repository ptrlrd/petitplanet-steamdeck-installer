from petit_planet_deck import png
from petit_planet_deck.artwork import BANNER, COVER, HERO, ICON_SUFFIX, LOGO_SUFFIX, build_artwork, edge_color

YELLOW = [250, 210, 40, 255]
BLUE = [40, 90, 200, 255]


def framed_icon():
    pixels = bytearray()
    for y in range(4):
        for x in range(4):
            pixels += bytes(BLUE if 0 < x < 3 and 0 < y < 3 else YELLOW)
    return png.Image(4, 4, pixels)


def test_backdrop_matches_the_icon_edge():
    assert edge_color(framed_icon()) == tuple(YELLOW[:3])


def test_builds_every_tile_at_steam_sizes():
    icon = png.encode(framed_icon())

    artwork = build_artwork(icon)

    assert artwork[LOGO_SUFFIX] == icon
    assert artwork[ICON_SUFFIX] == icon
    for tile in (COVER, BANNER, HERO):
        image = png.decode(artwork[tile.suffix])
        assert (image.width, image.height) == (tile.width, tile.height)


def test_places_the_icon_in_the_middle_of_the_cover():
    cover = png.decode(build_artwork(png.encode(framed_icon()))[COVER.suffix])

    assert cover.pixel(300, 450) == bytes(BLUE)
    assert cover.pixel(5, 5) == bytes(YELLOW)


def test_keeps_only_the_icon_when_it_cannot_be_read():
    assert set(build_artwork(png.SIGNATURE + b"broken")) == {LOGO_SUFFIX, ICON_SUFFIX}
