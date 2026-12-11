import pytest

from petit_planet_deck import compat_mapping, shortcuts
from petit_planet_deck import png
from petit_planet_deck.compat_tool_files import TOOL_NAME
from petit_planet_deck.installer import InstallerLocator
from petit_planet_deck.setup_flow import APP_NAME, DeckSetup, SetupOptions
from petit_planet_deck.steam_install import SteamInstall
from tests.windows_exe import build_exe_with_icon

ACCOUNT_ID = 42


class FakeSteamClient:
    def __init__(self, running=False):
        self.running = running

    def is_running(self):
        return self.running

    def shut_down(self):
        self.running = False


@pytest.fixture
def deck(tmp_path):
    downloads = tmp_path / "Downloads"
    downloads.mkdir()
    (downloads / "PetitPlanet_install_ua_1.exe").write_bytes(b"MZ")
    steam = SteamInstall(tmp_path / "Steam")
    (steam.userdata / str(ACCOUNT_ID)).mkdir(parents=True)
    proton = steam.root / "steamapps" / "common" / "Proton - Experimental"
    proton.mkdir(parents=True)
    (proton / "proton").write_text("")
    return steam, downloads


def ignore(message):
    pass


LOGO = png.encode(png.Image(2, 2, bytearray([250, 210, 40, 255]) * 4))


def run_setup(steam, downloads, client=None):
    options = SetupOptions(steam.root, None, None)
    installers = InstallerLocator(downloads, open_page=ignore, say=ignore)
    DeckSetup(options, client or FakeSteamClient(), installers, ignore).run()


def give_the_installer_an_icon(downloads):
    (downloads / "PetitPlanet_install_ua_1.exe").write_bytes(build_exe_with_icon(LOGO))


def saved_shortcut(steam):
    return shortcuts.find_shortcut(shortcuts.read_shortcuts(steam.shortcuts_file(ACCOUNT_ID)), APP_NAME)


def test_adds_the_installer_and_runs_it_with_the_tool(deck):
    steam, downloads = deck
    client = FakeSteamClient(running=True)

    run_setup(steam, downloads, client)

    entry = saved_shortcut(steam)
    config = compat_mapping.read_config(steam.config_file)
    assert not client.running
    assert entry["Exe"] == f'"{downloads / "PetitPlanet_install_ua_1.exe"}"'
    assert compat_mapping.assigned_compat_tool(config, shortcuts.shortcut_app_id(entry)) == TOOL_NAME
    assert (steam.compat_tool_dir(TOOL_NAME) / TOOL_NAME).is_file()


def test_moves_an_existing_shortcut_onto_the_tool(deck):
    steam, downloads = deck
    path = steam.shortcuts_file(ACCOUNT_ID)
    tree = {"shortcuts": {}}
    entry = shortcuts.add_shortcut(tree, APP_NAME, downloads / "old.exe")
    shortcuts.write_shortcuts(path, tree)
    app_id = shortcuts.shortcut_app_id(entry)
    config = {}
    compat_mapping.assign_compat_tool(config, app_id, "proton_experimental")
    compat_mapping.write_config(steam.config_file, config)

    run_setup(steam, downloads)

    assert saved_shortcut(steam) == entry
    assert compat_mapping.assigned_compat_tool(compat_mapping.read_config(steam.config_file), app_id) == TOOL_NAME


def test_running_again_changes_nothing(deck):
    steam, downloads = deck
    run_setup(steam, downloads)
    shortcuts_before = steam.shortcuts_file(ACCOUNT_ID).read_bytes()
    config_before = steam.config_file.read_text()

    run_setup(steam, downloads)

    assert steam.shortcuts_file(ACCOUNT_ID).read_bytes() == shortcuts_before
    assert steam.config_file.read_text() == config_before


def test_keeps_other_shortcuts_and_backs_them_up(deck):
    steam, downloads = deck
    path = steam.shortcuts_file(ACCOUNT_ID)
    shortcuts.write_shortcuts(path, {"shortcuts": {"0": {"AppName": "Other Game"}}})
    original = path.read_bytes()

    run_setup(steam, downloads)

    assert shortcuts.read_shortcuts(path)["shortcuts"]["0"] == {"AppName": "Other Game"}
    assert path.with_name(path.name + ".petit-planet.bak").read_bytes() == original


def test_needs_no_installer_once_the_shortcut_exists(deck):
    steam, downloads = deck
    run_setup(steam, downloads)
    for installer in downloads.iterdir():
        installer.unlink()

    run_setup(steam, downloads)

    assert saved_shortcut(steam) is not None


def test_adds_the_game_to_every_account(deck):
    steam, downloads = deck
    (steam.userdata / "7").mkdir()

    run_setup(steam, downloads)

    first = saved_shortcut(steam)
    second = shortcuts.find_shortcut(shortcuts.read_shortcuts(steam.shortcuts_file(7)), APP_NAME)
    config = compat_mapping.read_config(steam.config_file)
    assert first == second
    assert compat_mapping.assigned_compat_tool(config, shortcuts.shortcut_app_id(first)) == TOOL_NAME


def test_copies_an_existing_shortcut_to_a_new_account(deck):
    steam, downloads = deck
    run_setup(steam, downloads)
    for installer in downloads.iterdir():
        installer.unlink()
    (steam.userdata / "7").mkdir()

    run_setup(steam, downloads)

    copied = shortcuts.find_shortcut(shortcuts.read_shortcuts(steam.shortcuts_file(7)), APP_NAME)
    assert copied == saved_shortcut(steam)


def test_builds_library_artwork_from_the_installer_icon(deck):
    steam, downloads = deck
    give_the_installer_an_icon(downloads)

    run_setup(steam, downloads)

    entry = saved_shortcut(steam)
    grid = steam.grid_dir(ACCOUNT_ID)
    app_id = shortcuts.shortcut_app_id(entry)
    assert (grid / f"{app_id}_logo.png").read_bytes() == LOGO
    assert sorted(path.name for path in grid.iterdir()) == sorted(
        f"{app_id}{suffix}" for suffix in ("p.png", ".png", "_hero.png", "_logo.png", "_icon.png")
    )
    assert entry["icon"] == str(grid / f"{app_id}_icon.png")


def test_keeps_artwork_chosen_in_steam(deck):
    steam, downloads = deck
    run_setup(steam, downloads)
    app_id = shortcuts.shortcut_app_id(saved_shortcut(steam))
    custom = steam.grid_dir(ACCOUNT_ID) / f"{app_id}_logo.png"
    custom.parent.mkdir(parents=True)
    custom.write_bytes(b"mine")
    give_the_installer_an_icon(downloads)

    run_setup(steam, downloads)

    assert custom.read_bytes() == b"mine"


def test_running_again_with_artwork_changes_nothing(deck):
    steam, downloads = deck
    give_the_installer_an_icon(downloads)
    run_setup(steam, downloads)
    shortcuts_before = steam.shortcuts_file(ACCOUNT_ID).read_bytes()

    run_setup(steam, downloads)

    assert steam.shortcuts_file(ACCOUNT_ID).read_bytes() == shortcuts_before
