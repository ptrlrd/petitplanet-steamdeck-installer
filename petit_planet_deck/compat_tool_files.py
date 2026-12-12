from __future__ import annotations

import shutil
from pathlib import Path

from . import text_vdf
from .steam_install import SteamInstall

TOOL_NAME = "petitplanet"
TOOL_DISPLAY_NAME = "Petit Planet (HoYoPlay)"
TOOL_SCRIPT = Path(__file__).parent / "tool" / TOOL_NAME
STEAM_LINUX_RUNTIME_SNIPER = "1628350"
PROTON_MANIFEST = "toolmanifest.vdf"
COPIED_KEYS = ("require_tool_appid", "use_sessions", "compatmanager_layer_name")
EXECUTABLE_MODE = 0o755


def install_compat_tool(steam: SteamInstall, proton_dir: Path) -> Path:
    directory = steam.compat_tool_dir(TOOL_NAME)
    directory.mkdir(parents=True, exist_ok=True)
    _install_script(directory)
    (directory / "proton-dir").write_text(f"{proton_dir}\n", encoding="utf-8")
    (directory / "compatibilitytool.vdf").write_text(text_vdf.dumps(_compatibility_tool()), encoding="utf-8")
    (directory / "toolmanifest.vdf").write_text(text_vdf.dumps(_tool_manifest(proton_dir)), encoding="utf-8")
    return directory


def _install_script(directory: Path) -> None:
    target = directory / TOOL_NAME
    shutil.copyfile(TOOL_SCRIPT, target)
    target.chmod(EXECUTABLE_MODE)


def _compatibility_tool() -> dict:
    return {
        "compatibilitytools": {
            "compat_tools": {
                TOOL_NAME: {
                    "install_path": ".",
                    "display_name": TOOL_DISPLAY_NAME,
                    "from_oslist": "windows",
                    "to_oslist": "linux",
                }
            }
        }
    }


def _proton_manifest(proton_dir: Path) -> dict:
    found = proton_dir / PROTON_MANIFEST
    if not found.is_file():
        return {}
    manifest = text_vdf.loads(found.read_text(encoding="utf-8")).get("manifest", {})
    return manifest if isinstance(manifest, dict) else {}


def _tool_manifest(proton_dir: Path) -> dict:
    proton = _proton_manifest(proton_dir)
    copied = {key: proton[key] for key in COPIED_KEYS if isinstance(proton.get(key), str)}
    return {
        "manifest": {
            "version": "2",
            "commandline": f"/{TOOL_NAME} %verb%",
            "require_tool_appid": STEAM_LINUX_RUNTIME_SNIPER,
            "use_sessions": "1",
            **copied,
        }
    }
