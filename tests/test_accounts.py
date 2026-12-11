import pytest

from petit_planet_deck.accounts import find_account_ids
from petit_planet_deck.errors import SetupError
from petit_planet_deck.steam_install import SteamInstall


def test_lists_every_signed_in_account(tmp_path):
    steam = SteamInstall(tmp_path)
    for name in ("0", "42", "7", "anonymous"):
        (steam.userdata / name).mkdir(parents=True)

    assert find_account_ids(steam) == [7, 42]


def test_asks_for_a_sign_in_when_no_account_exists(tmp_path):
    steam = SteamInstall(tmp_path)
    (steam.userdata / "0").mkdir(parents=True)

    with pytest.raises(SetupError):
        find_account_ids(steam)
