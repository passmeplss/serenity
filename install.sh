#!/bin/sh
# Serenity installer (Arch-based systems: Arch, EndeavourOS, CachyOS)
# Run from inside this folder:  sh install.sh
set -e

echo "==> Installing packages"
sudo pacman -S --needed --noconfirm \
    qtile xorg-server xorg-xinit alacritty rofi feh dunst \
    networkmanager network-manager-applet nm-connection-editor \
    tk ttf-inter librsvg firefox

sudo systemctl enable --now NetworkManager || true

HERE="$(cd "$(dirname "$0")" && pwd)"

echo "==> Installing Serenity files"
mkdir -p "$HOME/.config/qtile" "$HOME/.config/serenity" \
         "$HOME/.local/share/serenity/icons" "$HOME/.local/share/serenity/wizard"

[ -f "$HOME/.config/qtile/config.py" ] && cp "$HOME/.config/qtile/config.py" "$HOME/.config/qtile/config.py.bak"
cp "$HERE/config/config.py" "$HOME/.config/qtile/config.py"
cp "$HERE/config/autostart.sh" "$HOME/.config/serenity/autostart.sh"
chmod +x "$HOME/.config/serenity/autostart.sh"
cp "$HERE"/assets/icons/* "$HOME/.local/share/serenity/icons/"
cp "$HERE"/wizard/setup.py "$HOME/.local/share/serenity/wizard/setup.py"

echo "==> Setting up session"
echo "exec qtile start" > "$HOME/.xinitrc"

echo
echo "Done. Switch to a text console with Ctrl+Alt+F3, log in, and run:  startx"
echo "(startx does not work from inside a desktop session or terminal app.)"
