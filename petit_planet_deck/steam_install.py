from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

@dataclass(frozen=True)
class SteamInstall:
    root: Path

    @property
    def config_file(self) -> Path:
        return self.root / "config" / "config.vdf"

    @property
    def library_folders_file(self) -> Path:
        return self.root / "steamapps" / "libraryfolders.vdf"

    @property
    def userdata(self) -> Path:
        return self.root / "userdata"

    def shortcuts_file(self, account_id: int) -> Path:
        return self.userdata / str(account_id) / "config" / "shortcuts.vdf"

    def grid_dir(self, account_id: int) -> Path:
        return self.userdata / str(account_id) / "config" / "grid"

    def compat_tool_dir(self, name: str) -> Path:
        return self.root / "compatibilitytools.d" / name
