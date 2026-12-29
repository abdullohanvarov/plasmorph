# Plasmorph

Change your whole KDE Plasma 6 desktop, or only the parts you like. Pick a theme, choose the full desktop or single parts, and review the changes before they are applied.

![Plasmorph showing the Stillwater theme](docs/plasmorph.png)

## What it does

- **Full desktop:** applies a theme's panel, widgets, wallpaper, colors and icons together.
- **Choose parts:** takes only what you select. You can keep your panel and change the wallpaper, for example.
- **Backups:** saves your KDE settings before every change.
- **Your own themes:** import a theme package and it appears in the library.

![Choosing only the wallpaper and panel](docs/choose-parts.png)

Plasmorph comes with two themes:

- **Stillwater:** an alpine lake, five desktop widgets and a floating panel.
- **Lunar Ink:** twilight mountains, a slim top bar, a floating dock and nine widgets.

## Requirements

- KDE Plasma 6. Tested on Debian 13 with Plasma 6.3.6 at 1920 × 1080.
- Python 3.11 or later, PyGObject, GTK 3 and librsvg.

On Debian:

```bash
sudo apt install python3-gi gir1.2-gtk-3.0 librsvg2-common
```

## Install

Download `Plasmorph-0.2.0-linux.tar.gz` from the [latest release](https://github.com/abdullohanvarov/plasmorph/releases/latest), then:

```bash
tar -xzf Plasmorph-0.2.0-linux.tar.gz
cd Plasmorph
./run.sh
```

To add it to your application menu, run `./install.sh`. Keep the folder where it is afterwards, or run the script again after moving it.

## Before you apply a theme

- A new panel replaces **all** your current panels. New widgets replace the ones on your first screen.
- The full Stillwater desktop also changes Konsole and the lock screen wallpaper.
- Lunar Ink uses extra dock styling, cursors and window borders if they are already installed. Its [README](https://github.com/abdullohanvarov/Lunar-Ink) lists them. Plasmorph does not download them.
- Backups are in `~/.local/state/plasmorph`, and **Backups** in the app opens the folder. Restoring is manual: there is no undo button yet.
- If old widgets still show, sign out and back in.

## Make your own theme

Create a folder with a 16:9 `preview.png`, an `install.sh`, your files and this `plasmorph.json`:

```json
{
  "id": "my-theme",
  "name": "My Theme",
  "version": "1.0.0",
  "palette": ["#213043", "#496990", "#45c6bf", "#dad7ad", "#fcf6ed"],
  "parts": ["Wallpaper", "Colors", "Icons", "Panel", "Widgets"]
}
```

List only the parts your theme supports. Use `[]` if it can only be applied as a full desktop.

Plasmorph runs `bash install.sh layout` for the full desktop, or for example `bash install.sh parts wallpaper icons` for parts. The script should not ask questions, should copy its files out of the temporary folder, and should exit with an error code if something fails.

Pack it and import it in the app:

```bash
tar -czf MyTheme.tar.gz MyTheme
```

**A theme package can run any code as your user.** Only import themes from people you trust.

## Test and build

The tests apply each theme in a separate virtual Plasma session with its own home folder, so your desktop is not touched. It needs Debian's KWin and Plasma packages.

```bash
THEME=stillwater bash tests/session.sh apply.sh
THEME=lunar-ink bash tests/session.sh apply.sh
./build.sh
```

## License

GPL-3.0-or-later. See [LICENSE](LICENSE).

Stillwater's dock is adapted from KDE's plasma-desktop, and its icons come from [McMojave-circle](https://github.com/vinceliuice/McMojave-circle) by Vince Liuice. Lunar Ink is packaged from [its own repository](https://github.com/abdullohanvarov/Lunar-Ink) with `themes/lunar-ink/pack.sh`. License texts and credits are inside each theme package. Weather data is from Open-Meteo.

Made by [Abdulloh Anvarov](https://anvarov.me).
