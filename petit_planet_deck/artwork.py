from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Tuple

from . import png

Color = Tuple[int, int, int]

LOGO_SUFFIX = "_logo.png"
ICON_SUFFIX = "_icon.png"
COLOR_BUCKET = 16
SOLID_ALPHA = 200
FALLBACK_COLOR = (64, 64, 64)
HERO_FADE = 0.55


@dataclass(frozen=True)
class Tile:
    suffix: str
    width: int
    height: int
    icon_share: float


COVER = Tile("p.png", 600, 900, 0.8)
BANNER = Tile(".png", 920, 430, 0.8)
HERO = Tile("_hero.png", 1920, 620, 0.0)
SCENE_TILES = (COVER, BANNER, HERO)

Artwork = Dict[str, bytes]


def tile_path(grid_dir: Path, app_id: int, suffix: str) -> Path:
    return grid_dir / f"{app_id}{suffix}"


def build_artwork(icon_png: bytes) -> Artwork:
    artwork = {LOGO_SUFFIX: icon_png, ICON_SUFFIX: icon_png}
    try:
        icon = png.decode(icon_png)
    except ValueError:
        return artwork
    backdrop = edge_color(icon)
    for tile in SCENE_TILES:
        artwork[tile.suffix] = png.encode(_draw_tile(tile, icon, backdrop))
    return artwork


def save_artwork(artwork: Artwork, grid_dir: Path, app_id: int) -> None:
    for suffix, image in artwork.items():
        target = tile_path(grid_dir, app_id, suffix)
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(image)


def edge_color(icon: png.Image) -> Color:
    border = [icon.pixel(x, y) for x, y in _border(icon.width, icon.height)]
    solid = [pixel[:3] for pixel in border if pixel[3] >= SOLID_ALPHA]
    if not solid:
        return FALLBACK_COLOR
    buckets = Counter(tuple(channel // COLOR_BUCKET for channel in pixel) for pixel in solid)
    common = buckets.most_common(1)[0][0]
    members = [pixel for pixel in solid if tuple(channel // COLOR_BUCKET for channel in pixel) == common]
    return tuple(sum(pixel[channel] for pixel in members) // len(members) for channel in range(3))


def _border(width: int, height: int):
    for x in range(width):
        yield x, 0
        yield x, height - 1
    for y in range(1, height - 1):
        yield 0, y
        yield width - 1, y


def _draw_tile(tile: Tile, icon: png.Image, backdrop: Color) -> png.Image:
    if tile.icon_share == 0:
        return _fade(tile.width, tile.height, backdrop)
    canvas = _fill(tile.width, tile.height, backdrop)
    side = int(min(tile.width, tile.height) * tile.icon_share)
    _paste(canvas, _resize(icon, side, side), (tile.width - side) // 2, (tile.height - side) // 2)
    return canvas


def _fill(width: int, height: int, color: Color) -> png.Image:
    return png.Image(width, height, bytearray(bytes(color) + b"\xff") * (width * height))


def _fade(width: int, height: int, color: Color) -> png.Image:
    rows = []
    for y in range(height):
        strength = 1 - HERO_FADE * y / max(height - 1, 1)
        shade = bytes(int(channel * strength) for channel in color) + b"\xff"
        rows.append(shade * width)
    return png.Image(width, height, bytearray(b"".join(rows)))


def _resize(image: png.Image, width: int, height: int) -> png.Image:
    pixels = bytearray(width * height * 4)
    x_scale = (image.width - 1) / max(width - 1, 1)
    y_scale = (image.height - 1) / max(height - 1, 1)
    source = image.pixels
    for y in range(height):
        source_y = y * y_scale
        top = int(source_y)
        bottom = min(top + 1, image.height - 1)
        down = source_y - top
        for x in range(width):
            source_x = x * x_scale
            left = int(source_x)
            right = min(left + 1, image.width - 1)
            across = source_x - left
            corners = [(top * image.width + column) * 4 for column in (left, right)]
            corners += [(bottom * image.width + column) * 4 for column in (left, right)]
            target = (y * width + x) * 4
            for channel in range(4):
                upper = source[corners[0] + channel] * (1 - across) + source[corners[1] + channel] * across
                lower = source[corners[2] + channel] * (1 - across) + source[corners[3] + channel] * across
                pixels[target + channel] = int(upper * (1 - down) + lower * down + 0.5)
    return png.Image(width, height, pixels)


def _paste(canvas: png.Image, image: png.Image, left: int, top: int) -> None:
    for y in range(image.height):
        for x in range(image.width):
            source = (y * image.width + x) * 4
            target = ((top + y) * canvas.width + left + x) * 4
            alpha = image.pixels[source + 3] / 255
            for channel in range(3):
                blended = image.pixels[source + channel] * alpha + canvas.pixels[target + channel] * (1 - alpha)
                canvas.pixels[target + channel] = int(blended + 0.5)
