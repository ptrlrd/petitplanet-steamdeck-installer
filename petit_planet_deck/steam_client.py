from __future__ import annotations

import subprocess
import time

from .errors import SetupError

SHUTDOWN_TIMEOUT_SECONDS = 60
POLL_INTERVAL_SECONDS = 1


class SteamClient:
    def is_running(self) -> bool:
        return subprocess.run(["pgrep", "-x", "steam"], stdout=subprocess.DEVNULL).returncode == 0

    def shut_down(self) -> None:
        subprocess.run(["steam", "-shutdown"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self._wait_until_closed()

    def _wait_until_closed(self) -> None:
        deadline = time.monotonic() + SHUTDOWN_TIMEOUT_SECONDS
        while self.is_running():
            if time.monotonic() > deadline:
                raise SetupError("Steam did not close. Exit Steam, then run this again.")
            time.sleep(POLL_INTERVAL_SECONDS)
