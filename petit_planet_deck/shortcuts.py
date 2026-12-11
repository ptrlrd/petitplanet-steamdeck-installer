from __future__ import annotations

import copy
import zlib
from pathlib import Path
from typing import Optional

from . import binary_vdf

SHORTCUTS_KEY = "shortcuts"
NON_STEAM_APP_FLAG = 0x80000000


def read_shortcuts(path: Path) -> dict:
    if not path.exists():
        return {SHORTCUTS_KEY: {}}
    return binary_vdf.loads(path.read_bytes())


def write_shortcuts(path: Path, tree: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(binary_vdf.dumps(tree))


def find_shortcut(tree: dict, app_name: str) -> Optional[dict]:
    matches = [entry for entry in _entries(tree).values() if entry.get("AppName") == app_name]
    return matches[0] if matches else None


def add_shortcut(tree: dict, app_name: str, executable: Path) -> dict:
    return add_entry(tree, new_entry(app_name, executable))


def add_entry(tree: dict, entry: dict) -> dict:
    entries = _entries(tree)
    index = _next_index(entries)
    entries[index] = copy.deepcopy(entry)
    return entries[index]


def shortcut_app_id(entry: dict) -> int:
    return entry["appid"]


def generate_app_id(app_name: str, executable: Path) -> int:
    seed = (_quoted(executable) + app_name).encode("utf-8")
    return zlib.crc32(seed) | NON_STEAM_APP_FLAG


def _entries(tree: dict) -> dict:
    return tree.setdefault(SHORTCUTS_KEY, {})


def _next_index(entries: dict) -> str:
    used = [int(index) for index in entries if index.isdigit()]
    return str(max(used) + 1) if used else "0"


def new_entry(app_name: str, executable: Path) -> dict:
    return {
        "appid": generate_app_id(app_name, executable),
        "AppName": app_name,
        "Exe": _quoted(executable),
        "StartDir": _quoted_directory(executable.parent),
        "icon": "",
        "ShortcutPath": "",
        "LaunchOptions": "",
        "IsHidden": 0,
        "AllowDesktopConfig": 1,
        "AllowOverlay": 1,
        "OpenVR": 0,
        "Devkit": 0,
        "DevkitGameID": "",
        "DevkitOverrideAppID": 0,
        "LastPlayTime": 0,
        "FlatpakAppID": "",
        "tags": {},
    }


def _quoted(path: Path) -> str:
    return f'"{path}"'


def _quoted_directory(path: Path) -> str:
    return f'"{path}/"'
