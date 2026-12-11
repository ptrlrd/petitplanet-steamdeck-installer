from __future__ import annotations

from pathlib import Path

from . import text_vdf

MAPPING_PATH = ("InstallConfigStore", "Software", "Valve", "Steam", "CompatToolMapping")
OVERRIDE_PRIORITY = "250"


def read_config(path: Path) -> dict:
    if not path.exists():
        return {}
    return text_vdf.loads(path.read_text(encoding="utf-8"))


def write_config(path: Path, tree: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text_vdf.dumps(tree), encoding="utf-8")


def assign_compat_tool(config: dict, app_id: int, tool_name: str) -> None:
    mapping = _descend(config, MAPPING_PATH)
    mapping[str(app_id)] = {"name": tool_name, "config": "", "priority": OVERRIDE_PRIORITY}


def assigned_compat_tool(config: dict, app_id: int) -> str:
    mapping = _descend(config, MAPPING_PATH)
    return mapping.get(str(app_id), {}).get("name", "")


def _descend(tree: dict, path: tuple) -> dict:
    section = tree
    for name in path:
        section = _child_section(section, name)
    return section


def _child_section(section: dict, name: str) -> dict:
    for key, value in section.items():
        if key.lower() == name.lower() and isinstance(value, dict):
            return value
    return section.setdefault(name, {})
