# GNOME on Ubuntu

[Desktop settings](desktop.dconf) contains selected GNOME keys for appearance, shortcuts, the right-side dock, Blur My Shell, Open Bar and other extensions. Wallpaper paths, connected device identities and GSConnect pairing data are excluded.

The [extension list](extensions.txt) includes the configured extensions available locally and Ubuntu's AppIndicator integration. [Other installed extensions](other-installed.txt) records optional extras. Colorblind Filters appeared in saved settings with no matching extension folder and is omitted from the restore list.

## Individual extensions

The interactive installer includes four extensions from the active Ubuntu setup. Choose each independently. Setup imports only missing preferences in the selected extension's own dconf subtree. Existing preferences take precedence. Newly installed extensions may require a new desktop session to load.

- [Blur My Shell](https://extensions.gnome.org/extension/3193/blur-my-shell/) adds blur to selected windows and shell surfaces.
- [Open Bar](https://extensions.gnome.org/extension/6580/open-bar/) styles the panel and menus.
- [Hide Top Bar](https://extensions.gnome.org/extension/545/hide-top-bar/) shows the panel when the pointer reaches it.
- [Clipboard Indicator](https://extensions.gnome.org/extension/779/clipboard-indicator/) makes clipboard history accessible from the panel.

## Applying the desktop snapshot

Install your preferred extensions and themes first. Review the file and remove any settings you do not want to import. This is a separate step because `dconf load` replaces the listed keys, including the custom keybinding list.

```bash
mkdir -p "$HOME/.local/state/dotfiles"
dconf dump /org/gnome/ > "$HOME/.local/state/dotfiles/gnome-before-import.dconf"
dconf load / < desktop/gnome/desktop.dconf
```

The backup contains local desktop state. Keep it private. To restore its saved values, run `dconf load /org/gnome/ < "$HOME/.local/state/dotfiles/gnome-before-import.dconf"`.

## Shortcuts and gestures

Super + V launches Diodon. The XBindKeys example also binds Super + V, so choose a single handler for that shortcut. The Touchégg file includes GNOME Shell actions and KDE-specific D-Bus commands. Review it for the target session before starting Touchégg. GTK color files are available through the separate `gtk` module.
