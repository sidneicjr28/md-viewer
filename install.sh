#!/bin/sh
# Installs Md viewer for the current user from this checkout and makes it the default Markdown app.
# Arch deps: sudo pacman -S --needed python-pyqt6 python-pyqt6-webengine python-markdown python-pygments
set -e
repo=$(cd "$(dirname "$0")" && pwd)
bin="$HOME/.local/bin/md-viewer"
apps="$HOME/.local/share/applications"

mkdir -p "$(dirname "$bin")" "$apps"
cat > "$bin" <<SH
#!/bin/sh
PYTHONPATH="$repo/src\${PYTHONPATH:+:\$PYTHONPATH}" exec python3 -m md_viewer "\$@"
SH
chmod +x "$bin"
# Absolute Exec: desktop sessions often lack ~/.local/bin in PATH, so menus could not find a bare name.
sed "s|^Exec=md-viewer|Exec=$bin|" "$repo/data/md-viewer.desktop" > "$apps/md-viewer.desktop"
install -Dm644 "$repo/src/md_viewer/resources/md-viewer.svg" "$HOME/.local/share/icons/hicolor/scalable/apps/md-viewer.svg"
gtk-update-icon-cache -q "$HOME/.local/share/icons/hicolor" 2>/dev/null || true
update-desktop-database "$apps" 2>/dev/null || true
xdg-mime default md-viewer.desktop text/markdown text/x-markdown
echo "Installed: $bin"
