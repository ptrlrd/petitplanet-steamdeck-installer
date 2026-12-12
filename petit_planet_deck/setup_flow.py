from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable, List, Optional

from . import compat_mapping, shortcuts
from .accounts import find_account_ids
from .artwork import ICON_SUFFIX, Artwork, build_artwork, save_artwork, tile_path
from .backups import back_up_once
from .compat_tool_files import TOOL_DISPLAY_NAME, TOOL_NAME, install_compat_tool
from .exe_icon import largest_icon_png
from .installer import InstallerLocator
from .proton import STABLE_HINT, find_proton, is_experimental
from .steam_client import SteamClient
from .steam_install import SteamInstall

APP_NAME = "Petit Planet"


@dataclass(frozen=True)
class SetupOptions:
    steam_root: Path
    installer: Optional[Path]
    proton_dir: Optional[Path]


@dataclass(frozen=True)
class AccountLibrary:
    account_id: int
    path: Path
    tree: dict

    @property
    def game(self) -> Optional[dict]:
        return shortcuts.find_shortcut(self.tree, APP_NAME)


class DeckSetup:
    def __init__(
        self,
        options: SetupOptions,
        client: SteamClient,
        installers: InstallerLocator,
        say: Callable[[str], None],
    ):
        self._options = options
        self._steam = SteamInstall(options.steam_root)
        self._client = client
        self._installers = installers
        self._say = say

    def run(self) -> None:
        self._install_compat_tool()
        installer = self._installer_if_needed()
        self._close_steam()
        libraries = self._add_game_to_every_account(installer)
        artwork = self._game_artwork(libraries)
        for library in libraries:
            self._decorate(library, artwork)
        for app_id in _app_ids(libraries):
            self._map_shortcut_to_tool(app_id)
        self._say(NEXT_STEPS)

    def _install_compat_tool(self) -> None:
        proton_dir = find_proton(self._steam, self._options.proton_dir)
        install_compat_tool(self._steam, proton_dir)
        self._say(f"Installed the '{TOOL_DISPLAY_NAME}' compatibility tool, using {proton_dir.name}.")
        if self._options.proton_dir is None and is_experimental(proton_dir):
            self._say(
                "Proton Experimental can stop HoYoPlay's sign-in from working. In Steam, open Library, "
                f"search for '{STABLE_HINT}' or newer, install it, then run this again to switch."
            )

    def _close_steam(self) -> None:
        if self._client.is_running():
            self._say("Closing Steam so the game can be added...")
            self._client.shut_down()

    def _installer_if_needed(self) -> Optional[Path]:
        if _existing_game(self._load_libraries()) is not None:
            return None
        return self._installers.locate(self._options.installer)

    def _add_game_to_every_account(self, installer: Optional[Path]) -> List[AccountLibrary]:
        libraries = self._load_libraries()
        template = _existing_game(libraries) or shortcuts.new_entry(APP_NAME, installer)
        for library in libraries:
            if library.game is None:
                self._say(f"Adding '{APP_NAME}' to the Steam library of account {library.account_id}.")
                shortcuts.add_entry(library.tree, template)
                self._save_library(library)
        return libraries

    def _game_artwork(self, libraries: List[AccountLibrary]) -> Artwork:
        logo = largest_icon_png(_executable(libraries[0].game))
        if logo is None:
            self._say("Could not read the Petit Planet icon from the installer, so the library keeps Steam's plain artwork.")
            return {}
        return build_artwork(logo)

    def _decorate(self, library: AccountLibrary, artwork: Artwork) -> None:
        grid_dir = self._steam.grid_dir(library.account_id)
        app_id = shortcuts.shortcut_app_id(library.game)
        save_artwork(artwork, grid_dir, app_id)
        icon = tile_path(grid_dir, app_id, ICON_SUFFIX)
        if icon.exists() and _can_replace_icon(library.game, icon):
            library.game["icon"] = str(icon)
            self._save_library(library)

    def _save_library(self, library: AccountLibrary) -> None:
        back_up_once(library.path)
        shortcuts.write_shortcuts(library.path, library.tree)

    def _load_libraries(self) -> List[AccountLibrary]:
        return [self._load_library(account_id) for account_id in find_account_ids(self._steam)]

    def _load_library(self, account_id: int) -> AccountLibrary:
        path = self._steam.shortcuts_file(account_id)
        return AccountLibrary(account_id, path, shortcuts.read_shortcuts(path))

    def _map_shortcut_to_tool(self, app_id: int) -> None:
        path = self._steam.config_file
        config = compat_mapping.read_config(path)
        if compat_mapping.assigned_compat_tool(config, app_id) == TOOL_NAME:
            return
        compat_mapping.assign_compat_tool(config, app_id, TOOL_NAME)
        back_up_once(path)
        compat_mapping.write_config(path, config)


def _app_ids(libraries: List[AccountLibrary]) -> List[int]:
    return sorted({shortcuts.shortcut_app_id(library.game) for library in libraries})


def _executable(game: dict) -> Path:
    return Path(game["Exe"].strip('"'))


def _can_replace_icon(game: dict, icon: Path) -> bool:
    current = game.get("icon", "")
    return current != str(icon) and (current == "" or Path(current).name == icon.name)


def _existing_game(libraries: List[AccountLibrary]) -> Optional[dict]:
    games = [library.game for library in libraries if library.game is not None]
    return games[0] if games else None


NEXT_STEPS = "\n".join([
    "",
    "Done. Switch back to Gaming Mode and press Play on Petit Planet.",
    "The first time, the HoYoPlay installer opens: click Get Game, Start Installation,",
    "then Start Game, and sign in. After that, Play opens HoYoPlay directly.",
])
