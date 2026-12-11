# Type and appearance

| Component | Font or theme |
| --- | --- |
| Ghostty | GeistMono Nerd Font, 13 pt, Abyssal Trench |
| Starship | Nerd Font icons and the Chroma Divider palette |
| Vicinae | Geist Mono, Catppuccin Mocha, Ubuntu-Mono-Light icons |
| Cursor | Maple Mono NF, 14 px, ligatures, GitHub Dark and Material Icons |
| VS Code | IBM Plex Mono, Copilot Theme – Higher Contrast |
| VS Code terminal | FiraCode Nerd Font Mono |
| GNOME | Noto Sans Brahmi 10, Ubuntu Sans Mono 13, text scale 125% |
| GTK and pointers | Yaru-purple-dark, Yaru-prussiangreen icons, Sweet-cursors at size 32 |

The **Fonts** group installs individual families as needed. Ghostty, Starship, Vicinae, Cursor and VS Code also include their linked fonts automatically. Exact family detection distinguishes Geist Mono from GeistMono Nerd Font and regular Fira Code from FiraCode Nerd Font Mono.

The installer checks downloaded archives, copies font files into `~/.local/share/fonts/dotfiles/` and refreshes Fontconfig. IBM Plex Mono, Ubuntu Sans Mono, Noto Sans Brahmi and Hack use APT. Check a resolved font with `fc-match "GeistMono Nerd Font"`. The VS Code UI has a sans-serif fallback for optional Bear Sans UI fonts. Install any private fonts, icon themes, wallpaper or cursor packs separately.
