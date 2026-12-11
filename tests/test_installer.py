import os

import pytest

from petit_planet_deck.errors import SetupError
from petit_planet_deck.installer import OFFICIAL_SITE, InstallerLocator


class FakeBrowser:
    def __init__(self):
        self.opened = []

    def __call__(self, url):
        self.opened.append(url)


class FakeTime:
    def __init__(self, on_sleep=None):
        self.now = 0.0
        self.on_sleep = on_sleep

    def sleep(self, seconds):
        self.now += seconds
        if self.on_sleep:
            self.on_sleep()

    def clock(self):
        return self.now


def locator(downloads, browser=None, fake_time=None):
    fake_time = fake_time or FakeTime()
    return InstallerLocator(
        downloads, browser or FakeBrowser(), lambda message: None, fake_time.sleep, fake_time.clock
    )


def save_installer(directory, name="PetitPlanet_install_ua_1.exe"):
    path = directory / name
    path.write_bytes(b"MZ")
    return path


def test_picks_the_newest_installer(tmp_path):
    older = save_installer(tmp_path, "PetitPlanet_install_ua_old.exe")
    newer = save_installer(tmp_path, "PetitPlanet_install_ua_new.exe")
    os.utime(older, (1, 1))
    save_installer(tmp_path, "unrelated.exe")

    assert locator(tmp_path).locate() == newer


def test_prefers_the_installer_given(tmp_path):
    chosen = save_installer(tmp_path, "custom.exe")

    assert locator(tmp_path / "elsewhere").locate(chosen) == chosen.resolve()


def test_opens_the_official_site_and_waits_for_the_download(tmp_path):
    browser = FakeBrowser()
    fake_time = FakeTime(on_sleep=lambda: save_installer(tmp_path))

    found = locator(tmp_path, browser, fake_time).locate()

    assert browser.opened == [OFFICIAL_SITE]
    assert found.name == "PetitPlanet_install_ua_1.exe"


def test_ignores_downloads_still_in_progress(tmp_path):
    save_installer(tmp_path)
    (tmp_path / "PetitPlanet_install_ua_1.exe.part").write_bytes(b"")

    with pytest.raises(SetupError):
        locator(tmp_path).locate()


def test_ignores_empty_placeholder_files(tmp_path):
    (tmp_path / "PetitPlanet_install_ua_1.exe").write_bytes(b"")

    with pytest.raises(SetupError):
        locator(tmp_path).locate()


def test_gives_up_with_the_official_site_named(tmp_path):
    with pytest.raises(SetupError, match=OFFICIAL_SITE):
        locator(tmp_path).locate()
