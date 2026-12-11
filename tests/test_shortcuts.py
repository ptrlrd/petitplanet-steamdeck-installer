from pathlib import Path

from petit_planet_deck import shortcuts

INSTALLER = Path("/home/deck/Downloads/PetitPlanet_install_ua_1.exe")


def test_adds_a_shortcut_with_quoted_paths():
    tree = {"shortcuts": {}}

    entry = shortcuts.add_shortcut(tree, "Petit Planet", INSTALLER)

    assert tree["shortcuts"]["0"] is entry
    assert entry["Exe"] == f'"{INSTALLER}"'
    assert entry["StartDir"] == '"/home/deck/Downloads/"'


def test_adds_after_the_highest_existing_index():
    tree = {"shortcuts": {"0": {"AppName": "A"}, "4": {"AppName": "B"}}}

    shortcuts.add_shortcut(tree, "Petit Planet", INSTALLER)

    assert tree["shortcuts"]["5"]["AppName"] == "Petit Planet"


def test_generated_app_ids_are_marked_as_non_steam():
    app_id = shortcuts.generate_app_id("Petit Planet", INSTALLER)

    assert app_id & shortcuts.NON_STEAM_APP_FLAG
    assert app_id <= 0xFFFFFFFF


def test_finds_a_shortcut_by_name():
    tree = {"shortcuts": {"0": {"AppName": "Other"}, "1": {"AppName": "Petit Planet"}}}

    assert shortcuts.find_shortcut(tree, "Petit Planet") is tree["shortcuts"]["1"]
    assert shortcuts.find_shortcut(tree, "Missing") is None


def test_missing_file_reads_as_empty(tmp_path):
    assert shortcuts.read_shortcuts(tmp_path / "shortcuts.vdf") == {"shortcuts": {}}
