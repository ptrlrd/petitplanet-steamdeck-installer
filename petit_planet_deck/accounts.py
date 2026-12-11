from __future__ import annotations

from typing import List

from .errors import SetupError
from .steam_install import SteamInstall

ANONYMOUS_ACCOUNT = "0"


def find_account_ids(steam: SteamInstall) -> List[int]:
    accounts = _userdata_accounts(steam)
    if not accounts:
        raise SetupError(
            f"No Steam account found in {steam.userdata}. Sign in to Steam once, then run this again."
        )
    return accounts


def _userdata_accounts(steam: SteamInstall) -> List[int]:
    if not steam.userdata.is_dir():
        return []
    return sorted(
        int(entry.name)
        for entry in steam.userdata.iterdir()
        if entry.is_dir() and entry.name.isdigit() and entry.name != ANONYMOUS_ACCOUNT
    )
