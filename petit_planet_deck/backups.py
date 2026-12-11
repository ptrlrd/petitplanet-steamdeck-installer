from __future__ import annotations

import shutil
from pathlib import Path

BACKUP_SUFFIX = ".petit-planet.bak"


def back_up_once(path: Path) -> None:
    backup = path.with_name(path.name + BACKUP_SUFFIX)
    if path.exists() and not backup.exists():
        shutil.copy2(path, backup)
