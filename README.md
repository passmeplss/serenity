# serenity

A calm, simple Linux desktop built on Qtile (Arch-based).

- `config/config.py` - the Qtile config (taskbar, keybinds, theme)
- `config/autostart.sh` - things that start with the desktop
- `wizard/setup.py` - first-run setup: Wi-Fi, Next, download with progress bar
- `assets/icons/` - logo and Wi-Fi icons (SVG + PNG)
- `install.sh` - installs packages and copies everything into place

## Install

```
git clone https://github.com/passmeplss/serenity.git
cd serenity
sh install.sh
```

Then press Ctrl+Alt+F3, log in, and run `startx`.

## Keys

Super = Windows key.

| Keys | Action |
| --- | --- |
| Super+Enter | Terminal |
| Super+D | App launcher |
| Super+B | Browser |
| Super+E | VS Code |
| Super+W | Close window |
| Super+1..5 | Workspaces |
| Super+Ctrl+R | Reload |
| Super+Ctrl+Q | Quit |

## Fonts and icons

Font: Inter (`ttf-inter`). Replace the PNGs in `assets/icons/` with your own AI-made icons any time (same file names).
