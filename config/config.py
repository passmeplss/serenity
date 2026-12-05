# Serenity desktop - Qtile config
# Edit in VS Code, then press Super+Ctrl+R to reload.

import os
import subprocess

from libqtile import bar, layout, widget, hook
from libqtile.config import Click, Drag, Group, Key, Match, Screen
from libqtile.lazy import lazy

mod = "mod4"  # Super / Windows key
terminal = "alacritty"
launcher = "rofi -show drun"

HOME = os.path.expanduser("~")
ICONS = os.path.join(HOME, ".local", "share", "serenity", "icons")
FONT = "Inter"  # install with: sudo pacman -S ttf-inter  (falls back to sans if missing)

# ---------- colours ----------
BG = "#0f172a"
BG_ALT = "#1e293b"
FG = "#e2e8f0"
MUTED = "#64748b"
ACCENT = "#7dd3fc"
ACCENT2 = "#a78bfa"

# ---------- keys ----------
keys = [
    Key([mod], "Return", lazy.spawn(terminal), desc="Open terminal"),
    Key([mod], "d", lazy.spawn(launcher), desc="App launcher"),
    Key([mod], "b", lazy.spawn("firefox"), desc="Browser"),
    Key([mod], "e", lazy.spawn("code"), desc="VS Code"),
    Key([mod], "w", lazy.window.kill(), desc="Close window"),
    Key([mod], "f", lazy.window.toggle_fullscreen(), desc="Fullscreen"),
    Key([mod], "t", lazy.window.toggle_floating(), desc="Toggle floating"),
    Key([mod], "Tab", lazy.next_layout(), desc="Next layout"),
    Key([mod], "h", lazy.layout.left()),
    Key([mod], "l", lazy.layout.right()),
    Key([mod], "j", lazy.layout.down()),
    Key([mod], "k", lazy.layout.up()),
    Key([mod, "shift"], "h", lazy.layout.shuffle_left()),
    Key([mod, "shift"], "l", lazy.layout.shuffle_right()),
    Key([mod, "shift"], "j", lazy.layout.shuffle_down()),
    Key([mod, "shift"], "k", lazy.layout.shuffle_up()),
    Key([mod, "control"], "r", lazy.reload_config(), desc="Reload config"),
    Key([mod, "control"], "q", lazy.shutdown(), desc="Quit Serenity"),
]

# ---------- workspaces ----------
groups = [Group(str(i)) for i in range(1, 6)]
for g in groups:
    keys.extend(
        [
            Key([mod], g.name, lazy.group[g.name].toscreen()),
            Key([mod, "shift"], g.name, lazy.window.togroup(g.name, switch_group=True)),
        ]
    )

# ---------- layouts ----------
layouts = [
    layout.Columns(
        border_focus=ACCENT,
        border_normal=BG_ALT,
        border_width=2,
        margin=8,
    ),
    layout.Max(),
]

widget_defaults = dict(font=FONT, fontsize=13, padding=6, foreground=FG)
extension_defaults = widget_defaults.copy()


def open_wifi():
    # nm-connection-editor comes with the "nm-connection-editor" package
    subprocess.Popen(["nm-connection-editor"])


screens = [
    Screen(
        bottom=bar.Bar(
            [
                # --- start button (opens the launcher) ---
                widget.Image(
                    filename=os.path.join(ICONS, "serenity-logo.png"),
                    margin=4,
                    mouse_callbacks={"Button1": lambda: subprocess.Popen(launcher.split())},
                ),
                widget.Sep(linewidth=0, padding=6),
                # --- workspaces ---
                widget.GroupBox(
                    highlight_method="block",
                    this_current_screen_border=ACCENT2,
                    active=FG,
                    inactive=MUTED,
                    rounded=True,
                    borderwidth=2,
                    padding=6,
                ),
                widget.Sep(linewidth=0, padding=6),
                # --- running apps ---
                widget.TaskList(
                    highlight_method="block",
                    border=BG_ALT,
                    unfocused_border=BG,
                    rounded=True,
                    max_title_width=180,
                    icon_size=18,
                ),
                # --- wifi ---
                widget.Image(
                    filename=os.path.join(ICONS, "wifi.png"),
                    margin=5,
                    mouse_callbacks={"Button1": open_wifi},
                ),
                widget.GenPollText(
                    func=lambda: (
                        subprocess.run(
                            "nmcli -t -f active,ssid dev wifi | grep '^yes' | cut -d: -f2",
                            shell=True,
                            capture_output=True,
                            text=True,
                        ).stdout.strip()
                        or "Offline"
                    ),
                    update_interval=10,
                ),
                widget.Systray(),
                widget.Clock(format="%a %d %b  %H:%M"),
            ],
            40,
            background=BG,
            margin=[0, 8, 8, 8],  # floating bar with a gap around it
            opacity=0.95,
        ),
    ),
]

# ---------- mouse ----------
mouse = [
    Drag([mod], "Button1", lazy.window.set_position_floating(), start=lazy.window.get_position()),
    Drag([mod], "Button3", lazy.window.set_size_floating(), start=lazy.window.get_size()),
    Click([mod], "Button2", lazy.window.bring_to_front()),
]

floating_layout = layout.Floating(
    border_focus=ACCENT,
    float_rules=[
        *layout.Floating.default_float_rules,
        Match(wm_class="nm-connection-editor"),
        Match(wm_class="serenity-setup"),
    ],
)

follow_mouse_focus = True
bring_front_click = False
cursor_warp = False
auto_fullscreen = True
focus_on_window_activation = "smart"
wmname = "Serenity"


# ---------- autostart ----------
@hook.subscribe.startup_once
def autostart():
    script = os.path.join(HOME, ".config", "serenity", "autostart.sh")
    if os.path.exists(script):
        subprocess.Popen([script])
