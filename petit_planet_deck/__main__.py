from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from .desktop import open_in_browser
from .errors import SetupError
from .installer import InstallerLocator
from .setup_flow import DeckSetup, SetupOptions
from .steam_client import SteamClient

DEFAULT_STEAM_ROOT = Path.home() / ".local" / "share" / "Steam"
DEFAULT_DOWNLOADS = Path.home() / "Downloads"


def parse_arguments(arguments: list) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="petitplanet-steamdeck-installer",
        description="Add Petit Planet to Steam on a Steam Deck, running HoYoPlay through Proton.",
    )
    parser.add_argument("--installer", type=Path, help="path to the Petit Planet Windows installer")
    parser.add_argument("--downloads", type=Path, default=DEFAULT_DOWNLOADS, help="where to look for the installer")
    parser.add_argument("--steam-root", type=Path, default=DEFAULT_STEAM_ROOT, help="Steam's data folder")
    parser.add_argument("--proton-dir", type=Path, help="a specific Proton folder to run the game with")
    return parser.parse_args(arguments)


def build_setup(parsed: argparse.Namespace) -> DeckSetup:
    options = SetupOptions(
        steam_root=parsed.steam_root.expanduser(),
        installer=parsed.installer,
        proton_dir=parsed.proton_dir,
    )
    installers = InstallerLocator(parsed.downloads.expanduser(), open_in_browser, print)
    return DeckSetup(options, SteamClient(), installers, print)


def refuse_root() -> None:
    if os.geteuid() == 0:
        raise SetupError("Run this as your normal user, not with sudo.")


def main(arguments: list) -> int:
    try:
        refuse_root()
        build_setup(parse_arguments(arguments)).run()
    except SetupError as error:
        print(f"Setup stopped: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
