#!/bin/sh
# Runs once when Serenity starts.

# Wallpaper (put your own image at ~/.local/share/serenity/wallpaper.png)
WALL="$HOME/.local/share/serenity/wallpaper.png"
[ -f "$WALL" ] && feh --bg-fill "$WALL"

# Notifications
dunst &

# Wifi tray applet
nm-applet &

# First-run setup wizard (only runs once)
if [ ! -f "$HOME/.config/serenity/.setup-done" ]; then
    python3 "$HOME/.local/share/serenity/wizard/setup.py" &
fi
