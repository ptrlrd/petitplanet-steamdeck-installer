from __future__ import annotations

import time
from pathlib import Path
from typing import Callable, List, Optional

from .errors import SetupError

OFFICIAL_SITE = "https://planet.hoyoverse.com/"
INSTALLER_PREFIX = "petitplanet"
INSTALLER_SUFFIX = ".exe"
PARTIAL_DOWNLOAD_SUFFIX = ".part"
DOWNLOAD_TIMEOUT_SECONDS = 15 * 60
POLL_INTERVAL_SECONDS = 2


class InstallerLocator:
    def __init__(
        self,
        downloads: Path,
        open_page: Callable[[str], None],
        say: Callable[[str], None],
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ):
        self._downloads = downloads
        self._open_page = open_page
        self._say = say
        self._sleep = sleep
        self._clock = clock

    def locate(self, chosen: Optional[Path] = None) -> Path:
        if chosen is not None:
            return _existing(chosen)
        return newest_installer(self._downloads) or self._wait_for_download()

    def _wait_for_download(self) -> Path:
        self._open_page(OFFICIAL_SITE)
        self._say(
            f"No installer in {self._downloads} yet. Download the PC version from {OFFICIAL_SITE}, "
            "which should now be open in your browser. Waiting for the download to finish..."
        )
        deadline = self._clock() + DOWNLOAD_TIMEOUT_SECONDS
        while self._clock() < deadline:
            self._sleep(POLL_INTERVAL_SECONDS)
            found = newest_installer(self._downloads)
            if found is not None:
                return found
        raise SetupError(
            f"No installer arrived in {self._downloads}. Download it from {OFFICIAL_SITE}, "
            "or pass its location with --installer."
        )


def newest_installer(directory: Path) -> Optional[Path]:
    candidates = _finished_installers(directory)
    return max(candidates, key=lambda path: path.stat().st_mtime) if candidates else None


def _finished_installers(directory: Path) -> List[Path]:
    if not directory.is_dir():
        return []
    return [path for path in directory.iterdir() if _looks_like_installer(path) and _is_finished(path)]


def _looks_like_installer(path: Path) -> bool:
    name = path.name.lower()
    return path.is_file() and name.startswith(INSTALLER_PREFIX) and name.endswith(INSTALLER_SUFFIX)


def _is_finished(path: Path) -> bool:
    still_downloading = path.with_name(path.name + PARTIAL_DOWNLOAD_SUFFIX).exists()
    return path.stat().st_size > 0 and not still_downloading


def _existing(path: Path) -> Path:
    resolved = path.expanduser().resolve()
    if not resolved.is_file():
        raise SetupError(f"Installer not found: {resolved}")
    return resolved
