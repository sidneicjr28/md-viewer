# Md viewer

<img src="src/md_viewer/resources/md-viewer.svg" alt="" width="128">

A light Markdown viewer and editor for Linux, built with PyQt6 and QtWebEngine.

**Latest release: [1.0.0](https://github.com/sidneicjr28/md-viewer/releases/tag/v1.0.0)**

![Md viewer: Markdown source next to its live preview, over a translucent window](docs/screenshots/preview.png)

![Settings dialog: background tint, opacity, font size and default layout](docs/screenshots/settings.png)

- GitHub-style preview: tables, task lists, syntax-highlighted code, table of contents anchors
- Three layouts: preview, editor + preview, editor (`Ctrl+1` / `Ctrl+2` / `Ctrl+3`, `Ctrl+E` toggles the editor)
- Live preview while typing, with the preview following the editor's scroll position
- Translucent window: pick a background color (system, black, white, grays, navy, green, purple, sepia or any
  custom color) and its opacity, or no background at all
- Export to HTML or PDF; PDFs print black text on white whatever the window looks like (configurable)
- Reloads the file when another program changes it, unless you have unsaved edits
- Native menu bar: it shows in the KDE Plasma global menu when there is one, otherwise in the window (GNOME and
  others), where it can be hidden and brought back with `Ctrl+M`
- Relative images and links resolve against the file's folder; other `.md` links open in a new window

## Install

Md viewer needs Python 3.11 or newer. It runs on any desktop (KDE Plasma, GNOME, …), on Wayland or X11.

From this folder:

```sh
./install.sh
```

The script installs the dependencies with your distribution's package manager (it asks for your password), puts a
`md-viewer` launcher in `~/.local/bin`, adds a desktop entry and makes Md viewer the default app for Markdown files.

| Distribution | Packages it installs |
|---|---|
| Arch Linux, Manjaro, other Arch derivatives | `python-pyqt6 python-pyqt6-webengine python-markdown python-pygments` |
| Debian 13+, Ubuntu 24.04+, Linux Mint, Pop!_OS | `python3-pyqt6 python3-pyqt6.qtwebengine python3-markdown python3-pygments` |
| Fedora and derivatives | `python3-pyqt6 python3-pyqt6-webengine python3-markdown python3-pygments` |

On any other distribution, or when those packages are missing or too old (Ubuntu 22.04 ships Python 3.10), it falls
back to [pipx](https://pipx.pypa.io), which fetches the Python dependencies from PyPI; install pipx first. Options:

- `./install.sh --pipx`: use pipx even where the distribution's packages would do
- `./install.sh --no-deps`: install nothing system-wide, for when the dependencies are already there

Without cloning, `pipx install md_viewer-1.0.0-py3-none-any.whl` installs the wheel attached to the
[1.0.0 release](https://github.com/sidneicjr28/md-viewer/releases/tag/v1.0.0), without a desktop entry.

## Use

```sh
md-viewer README.md notes.md   # one window per file
```

Settings live under **Settings → Configure Md viewer…** (`Ctrl+,`). Changes apply live; Cancel reverts them.
Blur behind the window comes from your compositor, if it provides one.

Without a global menu, the menu bar sits in the window. Untick **Show menu bar** in the settings, or press `Ctrl+M`, to
hide it; `Ctrl+M` brings it back, and every shortcut keeps working while it is hidden.

## Develop

```sh
python -m pytest
PYTHONPATH=src python -m md_viewer FILE.md
```

| Module | Responsibility |
|---|---|
| `renderer.py` | Markdown to HTML, no Qt |
| `settings.py` | Settings values, persistence and change notification |
| `theme.py` | Settings + system palette to colors and CSS |
| `document.py` | File path, saved state, external changes |
| `ui/editor.py` | Plain-text editor with Markdown highlighting |
| `ui/preview.py` | Web view that updates in place and routes links |
| `ui/settings_dialog.py` | Live settings editor |
| `ui/main_window.py` | Menus and wiring between the pieces |
| `app.py` | Entry point; owns settings and windows |

## License

MIT
