import pytest

from petit_planet_deck.errors import SetupError
from petit_planet_deck.proton import find_proton
from petit_planet_deck.steam_install import SteamInstall


def install_proton(library, name):
    folder = library / "steamapps" / "common" / name
    folder.mkdir(parents=True)
    (folder / "proton").write_text("")
    return folder


def test_prefers_the_newest_numbered_proton_over_experimental(tmp_path):
    steam = SteamInstall(tmp_path)
    install_proton(tmp_path, "Proton 9.0")
    install_proton(tmp_path, "Proton - Experimental")
    eleven = install_proton(tmp_path, "Proton 11.0")
    install_proton(tmp_path, "Proton 10.0")

    assert find_proton(steam) == eleven.resolve()


def test_uses_experimental_when_nothing_else_is_installed(tmp_path):
    steam = SteamInstall(tmp_path)
    experimental = install_proton(tmp_path, "Proton - Experimental")

    assert find_proton(steam) == experimental.resolve()


def test_falls_back_to_the_newest_numbered_proton(tmp_path):
    steam = SteamInstall(tmp_path)
    install_proton(tmp_path, "Proton 8.0")
    newest = install_proton(tmp_path, "Proton 10.0")
    install_proton(tmp_path, "Proton 9.0")

    assert find_proton(steam) == newest.resolve()


def test_looks_in_other_steam_libraries(tmp_path):
    steam = SteamInstall(tmp_path / "Steam")
    sd_card = tmp_path / "sdcard"
    proton = install_proton(sd_card, "Proton - Experimental")
    steam.library_folders_file.parent.mkdir(parents=True)
    steam.library_folders_file.write_text(f'"libraryfolders" {{ "1" {{ "path" "{sd_card}" }} }}')

    assert find_proton(steam) == proton.resolve()


def test_ignores_folders_without_a_proton_script(tmp_path):
    (tmp_path / "steamapps" / "common" / "Proton - Experimental").mkdir(parents=True)

    with pytest.raises(SetupError, match="Proton 10"):
        find_proton(SteamInstall(tmp_path))


def test_uses_the_proton_given(tmp_path):
    chosen = install_proton(tmp_path, "GE-Proton9-20")

    assert find_proton(SteamInstall(tmp_path / "Steam"), chosen) == chosen.resolve()
