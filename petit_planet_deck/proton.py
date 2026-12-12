from __future__ import annotations

import re
from pathlib import Path
from typing import List, Optional

from . import text_vdf
from .errors import SetupError
from .steam_install import SteamInstall

PROTON_EXPERIMENTAL = "Proton - Experimental"
VERSIONED_PROTON = re.compile(r"Proton (\d+(?:\.\d+)*)$")
PROTON_SCRIPT = "proton"
STABLE_HINT = "Proton 10"


def find_proton(steam: SteamInstall, chosen: Optional[Path] = None) -> Path:
    if chosen is not None:
        return _usable(chosen.expanduser().resolve())
    installed = _installed_protons(steam)
    if not installed:
        raise SetupError(
            f"Proton is not installed. In Steam, open Library, search for '{STABLE_HINT}', "
            "install it, then run this again."
        )
    return max(installed, key=_preference)


def _usable(directory: Path) -> Path:
    if not (directory / PROTON_SCRIPT).is_file():
        raise SetupError(f"No Proton found in {directory}")
    return directory


def _installed_protons(steam: SteamInstall) -> List[Path]:
    return [
        candidate
        for library in _library_paths(steam)
        for candidate in _proton_folders(library / "steamapps" / "common")
    ]


def _library_paths(steam: SteamInstall) -> List[Path]:
    paths = [steam.root]
    if steam.library_folders_file.exists():
        folders = text_vdf.loads(steam.library_folders_file.read_text(encoding="utf-8"))
        paths += [Path(folder["path"]) for folder in folders.get("libraryfolders", {}).values() if "path" in folder]
    return list(dict.fromkeys(path.resolve() for path in paths))


def _proton_folders(common: Path) -> List[Path]:
    if not common.is_dir():
        return []
    return [folder for folder in common.iterdir() if _is_proton(folder)]


def _is_proton(folder: Path) -> bool:
    named_like_proton = folder.name == PROTON_EXPERIMENTAL or VERSIONED_PROTON.match(folder.name)
    return bool(named_like_proton) and (folder / PROTON_SCRIPT).is_file()


def is_experimental(folder: Path) -> bool:
    return folder.name == PROTON_EXPERIMENTAL


def _preference(folder: Path) -> tuple:
    if is_experimental(folder):
        return (0, ())
    return (1, tuple(int(part) for part in VERSIONED_PROTON.match(folder.name).group(1).split(".")))
