#!/bin/sh
# Installs Md viewer for the current user from this checkout and makes it the default Markdown app.
# Dependencies come from the distribution's packages (Arch, Debian/Ubuntu, Fedora and their derivatives);
# anywhere else, or if those packages are missing or too old, the app is installed with pipx instead.
#
# Usage: ./install.sh [--pipx | --no-deps]
#   --pipx     skip the distribution's packages and install with pipx
#   --no-deps  install nothing system-wide; the dependencies are already there
set -e
repo=$(cd "$(dirname "$0")" && pwd)
apps="$HOME/.local/share/applications"

case "${1:-}" in
    "") mode=auto ;;
    --pipx) mode=pipx ;;
    --no-deps) mode=none ;;
    *) echo "Usage: $0 [--pipx | --no-deps]" >&2; exit 2 ;;
esac

as_root() { if [ "$(id -u)" -eq 0 ]; then "$@"; else sudo "$@"; fi; }

python_ok() { python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; }

deps_ok() { python3 -c 'import PyQt6.QtWebEngineWidgets, markdown, pygments' 2>/dev/null; }

# Returns non-zero when the distribution is not one we know packages for, or its install fails.
install_packages() {
    [ -r /etc/os-release ] || return 1
    ids=$(. /etc/os-release && echo "$ID $ID_LIKE")
    for id in $ids; do
        case "$id" in
            arch)
                as_root pacman -S --needed python-pyqt6 python-pyqt6-webengine python-markdown python-pygments
                return ;;
            debian | ubuntu)
                as_root apt-get update &&
                    as_root apt-get install python3-pyqt6 python3-pyqt6.qtwebengine python3-markdown python3-pygments
                return ;;
            fedora)
                as_root dnf install python3-pyqt6 python3-pyqt6-webengine python3-markdown python3-pygments
                return ;;
        esac
    done
    echo "No package list for this distribution ($ids)." >&2
    return 1
}

install_launcher() {
    bin="$HOME/.local/bin/md-viewer"
    mkdir -p "$(dirname "$bin")"
    cat > "$bin" <<SH
#!/bin/sh
PYTHONPATH="$repo/src\${PYTHONPATH:+:\$PYTHONPATH}" exec python3 -m md_viewer "\$@"
SH
    chmod +x "$bin"
}

install_with_pipx() {
    if ! command -v pipx >/dev/null; then
        echo "pipx is needed: install it from your distribution (usually the 'pipx' package), then run this again." >&2
        exit 1
    fi
    if python_ok; then pipx install --force "$repo"; else pipx install --force --python python3.11 "$repo"; fi
    bin="$(pipx environment --value PIPX_BIN_DIR 2>/dev/null || echo "$HOME/.local/bin")/md-viewer"
}

if [ "$mode" = auto ] && python_ok && { deps_ok || install_packages; } && deps_ok; then
    install_launcher
elif [ "$mode" = none ]; then
    deps_ok || echo "Warning: PyQt6, PyQt6-WebEngine, Markdown or Pygments is missing for python3." >&2
    install_launcher
else
    [ "$mode" = auto ] && echo "Falling back to pipx." >&2
    install_with_pipx
fi

mkdir -p "$apps"
# Absolute Exec: desktop sessions often lack ~/.local/bin in PATH, so menus could not find a bare name.
sed "s|^Exec=md-viewer|Exec=$bin|" "$repo/data/md-viewer.desktop" > "$apps/md-viewer.desktop"
install -Dm644 "$repo/src/md_viewer/resources/md-viewer.svg" "$HOME/.local/share/icons/hicolor/scalable/apps/md-viewer.svg"
gtk-update-icon-cache -q "$HOME/.local/share/icons/hicolor" 2>/dev/null || true
update-desktop-database "$apps" 2>/dev/null || true
xdg-mime default md-viewer.desktop text/markdown text/x-markdown
echo "Installed: $bin"
