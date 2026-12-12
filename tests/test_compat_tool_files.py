import os
import subprocess

import pytest

from petit_planet_deck import text_vdf
from petit_planet_deck.compat_tool_files import TOOL_NAME, install_compat_tool
from petit_planet_deck.steam_install import SteamInstall

APP_ID = 3000000000


@pytest.fixture
def tool(tmp_path):
    proton_dir = tmp_path / "Proton - Experimental"
    proton_dir.mkdir()
    fake_proton = proton_dir / "proton"
    fake_proton.write_text('#!/bin/sh\nprintf "%s\\n" "$PWD" "$@"\n')
    fake_proton.chmod(0o755)
    steam = SteamInstall(tmp_path / "Steam")
    return steam, install_compat_tool(steam, proton_dir)


def prefix(steam):
    return steam.root / "steamapps" / "compatdata" / str(APP_ID)


def install_hoyoplay(steam):
    launcher = prefix(steam) / "pfx" / "drive_c" / "Program Files" / "HoYoPlay" / "launcher.exe"
    launcher.parent.mkdir(parents=True)
    launcher.write_text("")
    return launcher


def run_tool(steam, directory, *arguments):
    environment = {**os.environ, "STEAM_COMPAT_DATA_PATH": str(prefix(steam))}
    result = subprocess.run(
        [str(directory / TOOL_NAME), *arguments], env=environment, capture_output=True, text=True, check=True
    )
    return result.stdout.splitlines()


def test_registers_the_tool_with_steam(tool):
    _, directory = tool

    registration = text_vdf.loads((directory / "compatibilitytool.vdf").read_text())
    manifest = text_vdf.loads((directory / "toolmanifest.vdf").read_text())

    assert TOOL_NAME in registration["compatibilitytools"]["compat_tools"]
    assert manifest["manifest"]["commandline"] == f"/{TOOL_NAME} %verb%"


def test_runs_the_installer_until_hoyoplay_exists(tool):
    steam, directory = tool

    output = run_tool(steam, directory, "waitforexitandrun", "/home/deck/Downloads/PetitPlanet_install.exe")

    assert output[1:] == ["waitforexitandrun", "/home/deck/Downloads/PetitPlanet_install.exe"]


def test_runs_hoyoplay_from_its_folder_once_installed(tool):
    steam, directory = tool
    launcher = install_hoyoplay(steam)

    output = run_tool(steam, directory, "waitforexitandrun", "/home/deck/Downloads/PetitPlanet_install.exe")

    assert output == [str(launcher.parent), "waitforexitandrun", str(launcher)]


def test_passes_other_verbs_straight_to_proton(tool):
    steam, directory = tool
    install_hoyoplay(steam)

    output = run_tool(steam, directory, "getcompatpath", "/some/path")

    assert output[1:] == ["getcompatpath", "/some/path"]


def test_the_tool_runs_in_the_same_runtime_as_its_proton(tmp_path):
    proton_dir = tmp_path / "Proton 11.0"
    proton_dir.mkdir()
    (proton_dir / "proton").write_text("")
    (proton_dir / "toolmanifest.vdf").write_text(
        '"manifest" { "version" "2" "commandline" "/proton %verb%" "require_tool_appid" "3810310" '
        '"use_sessions" "1" "compatmanager_layer_name" "proton" }'
    )
    directory = install_compat_tool(SteamInstall(tmp_path / "Steam"), proton_dir)
    manifest = text_vdf.loads((directory / "toolmanifest.vdf").read_text())["manifest"]
    assert manifest["require_tool_appid"] == "3810310"
    assert manifest["compatmanager_layer_name"] == "proton"
    assert manifest["commandline"] == f"/{TOOL_NAME} %verb%"


def test_the_tool_falls_back_to_the_sniper_runtime_without_a_proton_manifest(tool):
    _steam, directory = tool
    manifest = text_vdf.loads((directory / "toolmanifest.vdf").read_text())["manifest"]
    assert manifest["require_tool_appid"] == "1628350"
