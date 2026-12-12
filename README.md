# Petit Planet on Steam Deck

Brought to you by [Miracle Parade](https://miracleparade.com), the Petit Planet wiki and community database.

One command adds Petit Planet to your Steam library on a Steam Deck. Press Play in Gaming Mode: the first time it opens the HoYoPlay installer, and after that it opens HoYoPlay. It automates the [Steam Deck install guide](https://miracleparade.com/guides/steam-deck) on Miracle Parade.

## Install

1. Switch to Desktop Mode, open Konsole and paste this. Don't run it with `sudo`.

   ```bash
   sh -c "$(curl -fsSL https://raw.githubusercontent.com/ptrlrd/petitplanet-steamdeck-installer/main/install.sh)"
   ```

2. If the Petit Planet installer isn't in `Downloads` yet, the [official site](https://planet.hoyoverse.com/) opens in your browser. Click **Download** for PC there, and the script carries on once the download finishes.
3. Switch back to Gaming Mode, find **Petit Planet** under Non-Steam in your library, and press **Play**.
4. The first time, HoYoPlay's installer opens. Click **Get Game**, **Start Installation**, then **Start Game**, and sign in. From then on, Play opens HoYoPlay directly.

Already set it up by hand with the guide? Run the same command. It moves your existing **Petit Planet** shortcut onto the new tool and keeps your install.

## How it works

- It installs a Steam compatibility tool called **Petit Planet (HoYoPlay)** in `~/.steam/root/compatibilitytools.d/petitplanet`. The tool runs the game through the newest numbered Proton you have, such as Proton 11 or 10, and uses Proton Experimental only when nothing else is installed: Experimental's December 2026 builds stopped HoYoPlay's sign-in from working. It opens HoYoPlay once it's installed in the game's Proton prefix, and the installer until then.
- It adds the **Petit Planet** shortcut to every Steam account on the Deck and sets it to use that tool.
- It takes the Petit Planet icon out of the installer and builds the library artwork from it: the cover, banner and background, plus the logo and icon, in each account's `config/grid` folder. Artwork you already picked in Steam stays as it is, and no game art is kept in this repository.

Steam closes while the shortcut is added. The first time it changes `shortcuts.vdf` or `config.vdf`, it saves a copy next to it ending in `.petit-planet.bak`.

## Tips

- **Google sign in:** the browser can open behind Steam. Switch to Desktop Mode and find it in the taskbar.
- **Controls:** in Controller Settings, pick a Petit Planet community layout or the **Keyboard (WASD) and Mouse** template. Set the right trackpad to **As Mouse** and the left stick click to **Left Alt**.
- **Updates:** HoYoPlay updates the game, not Steam. The first launch may download about 1 GB more.
- **Keep the prefix:** the shortcut's folder in `steamapps/compatdata` holds HoYoPlay and the game.

## Options

Pass these after the command, or to `./install.sh` in a checkout.

| Option | Default | Use |
| --- | --- | --- |
| `--installer PATH` | newest `PetitPlanet*.exe` in Downloads | a specific installer |
| `--downloads PATH` | `~/Downloads` | where to look for, and wait for, the installer |
| `--steam-root PATH` | `~/.local/share/Steam` | Steam's data folder |
| `--proton-dir PATH` | the newest numbered Proton | a specific Proton folder, such as a GE-Proton build |

## Uninstall

Remove **Petit Planet** from your Steam library, then delete `~/.steam/root/compatibilitytools.d/petitplanet`. Deleting the shortcut's `compatdata` folder removes the game too.

## Development

Python 3 standard library only, which SteamOS already has.

```bash
python3 -m pip install pytest
python3 -m pytest
```

This is an unofficial fan project, not affiliated with HoYoverse.
